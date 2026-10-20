import { useEffect, useState } from "react";
import { api, newSessionId } from "./api.js";
import Chat from "./components/Chat.jsx";
import Account from "./components/Account.jsx";
import Approvals from "./components/Approvals.jsx";
import Audit from "./components/Audit.jsx";

// Seeded customers. The notes tell you which demo scenario each one triggers.
const CUSTOMERS = Array.from({ length: 25 }, (_, i) => `C${1001 + i}`);
const NOTES = {
  C1001: "fraud: velocity burst",
  C1002: "fraud: impossible travel",
  C1003: "fraud: test-then-large",
  C1004: "fraud: amount anomaly",
  C1005: "has open disputes",
  C1008: "KYC pending",
  C1016: "KYC pending",
};

const TABS = [
  { id: "chat", label: "Chat", who: "customer" },
  { id: "account", label: "My account", who: "customer" },
  { id: "approvals", label: "Approvals", who: "staff" },
  { id: "audit", label: "Audit log", who: "staff" },
];

export default function App() {
  const [customerId, setCustomerId] = useState("C1005");
  const [tab, setTab] = useState("chat");
  const [online, setOnline] = useState(null);
  // One chat per customer: { C1005: { sessionId, messages: [...] } }
  const [chats, setChats] = useState({});
  // Manager decisions, so the chat can show the outcome: { approval_id: {...} }
  const [resolved, setResolved] = useState({});

  useEffect(() => {
    const ping = () => api.health().then(() => setOnline(true)).catch(() => setOnline(false));
    ping();
    const t = setInterval(ping, 10000);
    return () => clearInterval(t);
  }, []);

  const chat = chats[customerId] ?? { sessionId: newSessionId(), messages: [] };
  const setChat = (updater) =>
    setChats((all) => {
      const current = all[customerId] ?? chat;
      return { ...all, [customerId]: typeof updater === "function" ? updater(current) : updater };
    });

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <span className="logo">◆</span>
          <div>
            <div className="brand-name">Bank Support Agent</div>
            <div className="brand-sub">Synthetic data only · demo</div>
          </div>
        </div>

        <label className="picker">
          <span>Logged in as</span>
          <select value={customerId} onChange={(e) => setCustomerId(e.target.value)}>
            {CUSTOMERS.map((c) => (
              <option key={c} value={c}>
                {c}
                {NOTES[c] ? ` · ${NOTES[c]}` : ""}
              </option>
            ))}
          </select>
        </label>

        <div className={`status ${online ? "ok" : online === false ? "bad" : ""}`}>
          <span className="dot" />
          {online ? "Backend online" : online === false ? "Backend offline" : "Checking…"}
        </div>
      </header>

      <nav className="tabs">
        {TABS.map((t) => (
          <button key={t.id} className={tab === t.id ? "active" : ""} onClick={() => setTab(t.id)}>
            {t.label}
            {t.who === "staff" && <span className="staff-tag">staff</span>}
          </button>
        ))}
      </nav>

      <main className="content">
        {tab === "chat" && (
          <Chat
            customerId={customerId}
            chat={chat}
            setChat={setChat}
            resolved={resolved}
            onNewChat={() => setChat({ sessionId: newSessionId(), messages: [] })}
            goToApprovals={() => setTab("approvals")}
          />
        )}
        {tab === "account" && <Account customerId={customerId} />}
        {tab === "approvals" && (
          <Approvals onResolved={(id, result) => setResolved((r) => ({ ...r, [id]: result }))} />
        )}
        {tab === "audit" && <Audit customerId={customerId} />}
      </main>
    </div>
  );
}
