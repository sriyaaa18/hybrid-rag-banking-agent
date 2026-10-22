-- LESSON 4 - Database tables
-- Purpose: Creates the 7 tables: customers, accounts, cards, transactions, disputes, approvals, audit_log.
-- You will learn: SQL CREATE TABLE, primary/foreign keys, CHECK constraints, indexes, JSONB
-- TODO: fill this in during Lesson 4.
-- SYNTHETIC DATA ONLY. Never load real customer data into this project.

-- 1. Customers: who the people are
CREATE TABLE customers (
  customer_id  VARCHAR(16)  PRIMARY KEY,
  name         VARCHAR(128) NOT NULL,
  email        VARCHAR(256) NOT NULL UNIQUE,
  phone        VARCHAR(20)  NOT NULL,
  pan          VARCHAR(10)  NOT NULL,
  home_city    VARCHAR(64)  NOT NULL,
  kyc_status   VARCHAR(16)  NOT NULL DEFAULT 'verified'
               CHECK (kyc_status IN ('verified', 'pending', 'expired')),
  risk_tier    VARCHAR(16)  NOT NULL DEFAULT 'low'
               CHECK (risk_tier IN ('low', 'medium', 'high')),
  created_at   TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- 2. Accounts: each customer has one or more bank accounts
CREATE TABLE accounts (
  account_id   VARCHAR(16)   PRIMARY KEY,
  customer_id  VARCHAR(16)   NOT NULL REFERENCES customers(customer_id),
  type         VARCHAR(16)   NOT NULL DEFAULT 'savings',
  balance      NUMERIC(14,2) NOT NULL CHECK (balance >= 0),
  status       VARCHAR(16)   NOT NULL DEFAULT 'active'
               CHECK (status IN ('active', 'frozen', 'closed')),
  daily_limit  NUMERIC(12,2) NOT NULL DEFAULT 100000,
  created_at   TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_accounts_customer ON accounts(customer_id);

-- 3. Cards: we store ONLY the last 4 digits, never the full number
CREATE TABLE cards (
  card_id      VARCHAR(16)   PRIMARY KEY,
  customer_id  VARCHAR(16)   NOT NULL REFERENCES customers(customer_id),
  account_id   VARCHAR(16)   NOT NULL REFERENCES accounts(account_id),
  last4        CHAR(4)       NOT NULL,
  status       VARCHAR(16)   NOT NULL DEFAULT 'active'
               CHECK (status IN ('active', 'blocked')),
  daily_limit  NUMERIC(12,2) NOT NULL DEFAULT 50000,
  created_at   TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_cards_customer ON cards(customer_id);

-- 4. Transactions: every payment
CREATE TABLE transactions (
  txn_id      VARCHAR(16)   PRIMARY KEY,
  account_id  VARCHAR(16)   NOT NULL REFERENCES accounts(account_id),
  card_id     VARCHAR(16)   REFERENCES cards(card_id),
  amount      NUMERIC(12,2) NOT NULL CHECK (amount > 0),
  merchant    VARCHAR(128)  NOT NULL,
  channel     VARCHAR(16)   NOT NULL CHECK (channel IN ('UPI', 'CARD', 'NEFT', 'ATM')),
  status      VARCHAR(16)   NOT NULL DEFAULT 'success',
  city        VARCHAR(64),
  country     VARCHAR(2)    DEFAULT 'IN',
  txn_ts      TIMESTAMPTZ   NOT NULL
);
CREATE INDEX idx_txn_account_ts ON transactions(account_id, txn_ts DESC);

-- 5. Disputes: "this payment was wrong, please investigate"
CREATE TABLE disputes (
  dispute_id   VARCHAR(16)  PRIMARY KEY,
  txn_id       VARCHAR(16)  NOT NULL REFERENCES transactions(txn_id),
  customer_id  VARCHAR(16)  NOT NULL REFERENCES customers(customer_id),
  reason       TEXT         NOT NULL,
  status       VARCHAR(16)  NOT NULL DEFAULT 'open'
               CHECK (status IN ('open', 'resolved', 'rejected')),
  sla_deadline TIMESTAMPTZ  NOT NULL,
  created_at   TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- 6. Approvals: risky actions waiting for a human (Lesson 3's "approval" tier)
CREATE TABLE approvals (
  approval_id  UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
  thread_id    VARCHAR(64)  NOT NULL,
  customer_id  VARCHAR(16)  NOT NULL REFERENCES customers(customer_id),
  action       VARCHAR(32)  NOT NULL,
  params       JSONB        NOT NULL,
  reason       TEXT         NOT NULL,
  status       VARCHAR(16)  NOT NULL DEFAULT 'pending'
               CHECK (status IN ('pending', 'approved', 'rejected')),
  requested_at TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
  decided_at   TIMESTAMPTZ,
  decided_by   VARCHAR(64),
  note         TEXT
);
CREATE INDEX idx_approvals_status ON approvals(status, requested_at DESC);

-- 7. Audit log: append-only record of everything. Store MASKED values only.
CREATE TABLE audit_log (
  id          BIGSERIAL    PRIMARY KEY,
  ts          TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
  session_id  VARCHAR(64),
  customer_id VARCHAR(16),
  actor       VARCHAR(32)  NOT NULL,   -- user | supervisor | worker:<name> | human:<id>
  event       VARCHAR(48)  NOT NULL,   -- tool_call | approval_requested | access_denied | ...
  details     JSONB        NOT NULL DEFAULT '{}'
);
CREATE INDEX idx_audit_customer_ts ON audit_log(customer_id, ts DESC);