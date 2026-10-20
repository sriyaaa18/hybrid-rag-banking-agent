// Every call to the backend goes through this file.
// The frontend never touches the database or the LLM directly: security lives in the backend.

const STAFF_ID = "manager1"; // demo identity for the approval / audit screens

async function request(path, { method = "GET", body, customerId, staff = false } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (customerId) headers["X-Customer-Id"] = customerId;
  if (staff) headers["X-Staff-Id"] = STAFF_ID;

  let res;
  try {
    res = await fetch(path, { method, headers, body: body ? JSON.stringify(body) : undefined });
  } catch {
    throw new Error("Cannot reach the backend. Is it running on port 8000?");
  }

  const text = await res.text();
  let data;
  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    data = { detail: text };
  }
  if (!res.ok) {
    const detail = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail ?? data);
    const err = new Error(res.status === 404 ? `Endpoint not built yet (${path})` : `${res.status}: ${detail}`);
    err.status = res.status;
    throw err;
  }
  return data;
}

export const api = {
  health: () => request("/health"),
  accounts: (cid) => request("/api/v1/accounts", { customerId: cid }),
  transactions: (cid, limit = 25) => request(`/api/v1/transactions?limit=${limit}`, { customerId: cid }),
  fraudCheck: (cid) => request("/api/v1/fraud-check", { customerId: cid }),
  chat: (cid, sessionId, message) =>
    request("/api/v1/agent/chat", { method: "POST", customerId: cid, body: { session_id: sessionId, message } }),
  approvals: (status = "pending") => request(`/api/v1/agent/approvals?status=${status}`, { staff: true }),
  decide: (approvalId, approved, note) =>
    request(`/api/v1/agent/approvals/${approvalId}`, { method: "POST", staff: true, body: { approved, note } }),
  audit: (limit = 100, customerId) =>
    request(`/api/v1/audit?limit=${limit}${customerId ? `&customer_id=${customerId}` : ""}`, { staff: true }),
};

export function newSessionId() {
  return (crypto.randomUUID?.() ?? Math.random().toString(36).slice(2)).slice(0, 18);
}
