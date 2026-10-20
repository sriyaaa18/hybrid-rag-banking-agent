import { useCallback, useEffect, useState } from "react";
import { api } from "../api.js";
import { when } from "../format.js";

export default function Approvals({ onResolved }) {
  const [status, setStatus] = useState("pending");
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");
  const [notes, setNotes] = useState({});
  const [working, setWorking] = useState(null);

  const load = useCallback(() => {
    api
      .approvals(status)
      .then((r) => {
        setItems(r.approvals ?? []);
        setError("");
      })
      .catch((e) => setError(e.message));
  }, [status]);

  useEffect(() => {
    load();
    const t = setInterval(load, 5000); // refresh every 5 s so new requests show up
    return () => clearInterval(t);
  }, [load]);

  async function decide(item, approved) {
    setWorking(item.approval_id);
    try {
      const note = notes[item.approval_id] ?? "";
      const r = await api.decide(item.approval_id, approved, note);
      onResolved(item.approval_id, { approved, note, answer: r.answer });
      load();
    } catch (e) {
      setError(e.message);
    } finally {
      setWorking(null);
    }
  }

  return (
    <div className="panel">
      <div className="panel-head">
        <div>
          <h2>Approval queue</h2>
          <p className="muted">Risky actions paused by the agent wait here for a human decision.</p>
        </div>
        <div className="segmented">
          {["pending", "approved", "rejected"].map((s) => (
            <button key={s} className={status === s ? "active" : ""} onClick={() => setStatus(s)}>{s}</button>
          ))}
        </div>
      </div>

      {error && <div className="error-panel">⚠ {error}</div>}
      {!error && items.length === 0 && <p className="muted">Nothing {status}.</p>}

      <div className="approvals">
        {items.map((a) => (
          <div key={a.approval_id} className={`approval ${a.status}`}>
            <div className="approval-top">
              <span className="action">{a.action.replaceAll("_", " ")}</span>
              <span className="muted small">{a.customer_id} · {when(a.requested_at)}</span>
            </div>
            <div className="reason">Why it needs approval: {a.reason}</div>
            <pre className="params">{JSON.stringify(a.params, null, 2)}</pre>

            {a.status === "pending" ? (
              <div className="decide">
                <input
                  placeholder="Note (optional)"
                  value={notes[a.approval_id] ?? ""}
                  onChange={(e) => setNotes((n) => ({ ...n, [a.approval_id]: e.target.value }))}
                />
                <button className="approve" disabled={working === a.approval_id} onClick={() => decide(a, true)}>Approve</button>
                <button className="reject" disabled={working === a.approval_id} onClick={() => decide(a, false)}>Reject</button>
              </div>
            ) : (
              <div className="muted small">
                {a.status} by {a.decided_by ?? "?"} · {when(a.decided_at)}
                {a.note ? ` · “${a.note}”` : ""}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
