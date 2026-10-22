"""
LESSON 5 - Fake data generator

Purpose: Fills the database with 25 synthetic customers, normal transactions, and planted fraud cases for C1001-C1004 plus disputes for C1005.
You will learn: Faker, random, INSERT statements, transactions/commit
"""
import random
from datetime import datetime, timedelta, timezone

import psycopg
from faker import Faker

from app.config import settings

random.seed(42)
Faker.seed(42)
fake = Faker("en_IN")

CITIES = ["Chennai", "Mumbai", "Bengaluru", "Delhi", "Hyderabad", "Coimbatore", "Pune"]
MERCHANTS = ["Swiggy", "Zomato", "Amazon", "Flipkart", "BigBasket", "IRCTC", "Uber",
             "Airtel", "Reliance Fresh", "PharmEasy"]
N_CUSTOMERS = 25


def make_pan() -> str:
    """A random string in PAN format: 5 letters, 4 digits, 1 letter."""
    letters = "ABCDEFGHJKLMNPQRSTUVWXYZ"
    return "".join(random.choices(letters, k=5)) + str(random.randint(1000, 9999)) + random.choice(letters)


def main() -> None:
    now = datetime.now(timezone.utc)
    txn_counter = 0

    with psycopg.connect(settings.database_url) as conn, conn.cursor() as cur:

        def add_txn(account_id, card_id, amount, merchant, channel, city, ts, country="IN"):
            nonlocal txn_counter
            txn_counter += 1
            txn_id = f"T{txn_counter:06d}"
            cur.execute(
                """INSERT INTO transactions
                   (txn_id, account_id, card_id, amount, merchant, channel, city, country, txn_ts)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (txn_id, account_id, card_id if channel == "CARD" else None,
                 amount, merchant, channel, city, country, ts))
            return txn_id

        # 1. Start clean: empty every table (CASCADE follows the foreign keys)
        cur.execute("TRUNCATE audit_log, approvals, disputes, transactions, cards, accounts, customers CASCADE")

        # 2. Customers, each with one account and one card
        customers = {}
        for i in range(N_CUSTOMERS):
            cid, aid, kid = f"C{1001 + i}", f"A{2001 + i}", f"K{3001 + i}"
            home = random.choice(CITIES)
            kyc = "pending" if i in (7, 15) else "verified"
            cur.execute(
                """INSERT INTO customers (customer_id, name, email, phone, pan, home_city, kyc_status)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                (cid, fake.name(), f"user{i + 1}@example.test",
                 f"9{random.randint(100000000, 999999999)}", make_pan(), home, kyc))
            cur.execute("INSERT INTO accounts (account_id, customer_id, balance) VALUES (%s, %s, %s)",
                        (aid, cid, round(random.uniform(5_000, 300_000), 2)))
            cur.execute("INSERT INTO cards (card_id, customer_id, account_id, last4) VALUES (%s, %s, %s, %s)",
                        (kid, cid, aid, f"{random.randint(0, 9999):04d}"))
            customers[cid] = (aid, kid, home)

        # 3. Normal spending: 30-50 transactions per customer over the last 30 days
        for cid, (aid, kid, home) in customers.items():
            for _ in range(random.randint(30, 50)):
                ts = now - timedelta(days=random.uniform(2, 30), hours=random.uniform(0, 12))
                amount = round(min(random.lognormvariate(6.3, 0.6), 4000), 2)
                add_txn(aid, kid, amount, random.choice(MERCHANTS), random.choice(["UPI", "CARD", "UPI"]), home, ts)

        # 4. Planted fraud, one pattern per customer (matches Lesson 1's rules)
        aid, kid, home = customers["C1001"]          # velocity: 6 card payments in 75 seconds
        start = now - timedelta(hours=1)
        for s in range(6):
            add_txn(aid, kid, 499, "QuickMart Online", "CARD", home, start + timedelta(seconds=15 * s))

        aid, kid, _ = customers["C1002"]             # impossible travel: Chennai -> Dubai in 20 min
        t0 = now - timedelta(hours=3)
        add_txn(aid, kid, 1200, "Chennai Electronics", "CARD", "Chennai", t0)
        add_txn(aid, kid, 45000, "Dubai Mall Store", "CARD", "Dubai", t0 + timedelta(minutes=20), country="AE")

        aid, kid, home = customers["C1003"]          # test then large: Rs 5, then Rs 48,000
        t0 = now - timedelta(hours=2)
        add_txn(aid, kid, 5, "XyzGateway", "CARD", home, t0)
        add_txn(aid, kid, 48000, "XyzGateway", "CARD", home, t0 + timedelta(minutes=3))

        aid, kid, home = customers["C1004"]          # amount anomaly: Rs 95,000 vs ~Rs 700 average
        add_txn(aid, kid, 95000, "Gold Jewellers", "CARD", home, now - timedelta(minutes=30))

        # 5. Two open disputes for C1005 (used by the refund demo)
        aid, kid, home = customers["C1005"]
        for n, (amount, reason) in enumerate([(4500, "Merchant never delivered the item"),
                                              (899, "Duplicate debit for the same order")], start=1):
            txn_id = add_txn(aid, kid, amount, "ShopEasy", "UPI", home, now - timedelta(days=3))
            cur.execute(
                """INSERT INTO disputes (dispute_id, txn_id, customer_id, reason, sla_deadline)
                   VALUES (%s, %s, %s, %s, %s)""",
                (f"D{5000 + n}", txn_id, "C1005", reason, now + timedelta(days=7)))

        conn.commit()

    print(f"Seeded {N_CUSTOMERS} customers and {txn_counter} transactions (synthetic).")
    print("Planted fraud: C1001-C1004. Open disputes: C1005. KYC pending: C1008, C1016.")


if __name__ == "__main__":
    main()