import { useCallback, useEffect, useState } from "react";
import { api } from "../api.js";
import { when } from "../format.js";

export default function Audit({ customerId }) {
  const [onlyMe, setOnlyMe] = useState(false);
  const [events, setEvents] = useState([]);
  const [error, setError] = useState("");
  const [open, setOpen] = useState(null);

  const load = useCallback(() => {
    api
      .audit(200, onlyMe ? customerId : undefined)
      .then((r) => {
        setEvents(r.events ?? []);
        setError("");
      })
      .catch((e) => setError(e.message));
  }, [onlyMe, customerId]);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div className="panel">
      <div className="panel-head">
        <div>
          <h2>Audit log</h2>
          <p className="muted">Append-only. Values are PII-masked before they are stored.</p>
        </div>
        <div className="row-gap">
          <label className="check">
            <input type="checkbox" checked={onlyMe} onChange={(e) => setOnlyMe(e.target.checked)} /> Only {customerId}
          </label>
          <button className="ghost" onClick={load}>Refresh</button>
        </div>
      </div>

      {error && <div className="error-panel">⚠ {error}</div>}

      <div className="table-wrap">
        <table>
          <thead>
            <tr><th>Time</th><th>Customer</th><th>Actor</th><th>Event</th><th>Details</th></tr>
          </thead>
          <tbody>
            {events.map((e) => (
              <tr key={e.id} className={e.event === "access_denied" ? "flagged" : ""}>
                <td>{when(e.ts)}</td>
                <td>{e.customer_id}</td>
                <td><code>{e.actor}</code></td>
                <td><span className={`evt evt-${e.event}`}>{e.event}</span></td>
                <td className="details" onClick={() => setOpen(open === e.id ? null : e.id)}>
                  {open === e.id ? <pre>{JSON.stringify(e.details, null, 2)}</pre> : <code>{JSON.stringify(e.details).slice(0, 80)}</code>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!error && events.length === 0 && <p className="muted">No events yet.</p>}
    </div>
  );
}
