import { useEffect, useState } from "react";
import { api } from "../api.js";
import { inr, when } from "../format.js";
import FraudBadge from "./FraudBadge.jsx";

export default function Account({ customerId }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let alive = true;
    setData(null);
    setError("");
    Promise.all([api.accounts(customerId), api.transactions(customerId, 25), api.fraudCheck(customerId)])
      .then(([acc, tx, fraud]) => alive && setData({ acc, tx: tx.transactions ?? [], fraud }))
      .catch((e) => alive && setError(e.message));
    return () => {
      alive = false;
    };
  }, [customerId]);

  if (error) return <div className="panel error-panel">⚠ {error}</div>;
  if (!data) return <div className="panel muted">Loading {customerId}…</div>;

  const flagged = new Set((data.fraud.signals ?? []).flatMap((s) => s.txn_ids ?? []));

  return (
    <div className="grid">
      <section className="panel">
        <h3>Accounts</h3>
        {(data.acc.accounts ?? []).map((a) => (
          <div key={a.account_id} className="stat">
            <div className="muted small">{a.type} · {a.account_id} · {a.status}</div>
            <div className="big">{inr(a.balance)}</div>
            <div className="muted small">Daily limit {inr(a.daily_limit)}</div>
          </div>
        ))}
        <h3>Cards</h3>
        {(data.acc.cards ?? []).map((c) => (
          <div key={c.card_id} className="card-row">
            <code>{c.display ?? `XXXX-${c.last4}`}</code>
            <span className={`badge ${c.status === "blocked" ? "blocked" : "fraud-low"}`}>{c.status}</span>
          </div>
        ))}
      </section>

      <section className="panel">
        <div className="panel-head">
          <h3>Fraud check (last 30 days)</h3>
          <FraudBadge level={data.fraud.level} score={data.fraud.score} />
        </div>
        {(data.fraud.signals ?? []).length === 0 ? (
          <p className="muted">No fraud signals.</p>
        ) : (
          <ul className="signals">
            {data.fraud.signals.map((s, i) => (
              <li key={i}>
                <strong>{s.rule.replaceAll("_", " ")}</strong>
                <span>{s.detail}</span>
              </li>
            ))}
          </ul>
        )}
        <p className="muted small">Scored by deterministic rules. The AI only explains, never decides.</p>
      </section>

      <section className="panel wide">
        <h3>Recent transactions</h3>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>When</th><th>Merchant</th><th>Channel</th><th>City</th><th className="num">Amount</th><th>Status</th>
              </tr>
            </thead>
            <tbody>
              {data.tx.map((t) => (
                <tr key={t.txn_id} className={flagged.has(t.txn_id) ? "flagged" : ""}>
                  <td>{when(t.txn_ts)}</td>
                  <td>{t.merchant}</td>
                  <td>{t.channel}</td>
                  <td>{t.city}</td>
                  <td className="num">{inr(t.amount)}</td>
                  <td>{flagged.has(t.txn_id) ? "⚑ flagged" : t.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
