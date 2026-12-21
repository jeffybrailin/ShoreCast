const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export function apiBase() {
  return API_BASE;
}

export function forgetSession() {
  localStorage.removeItem("shorecast_session");
  localStorage.removeItem("shorecast_session_token");
}

export async function endSession(): Promise<void> {
  const sessionId = localStorage.getItem("shorecast_session") || "";
  const token = localStorage.getItem("shorecast_session_token") || "";
  if (sessionId && token) {
    await fetch(`${API_BASE}/api/sessions`, {
      method: "DELETE",
      headers: sessionHeaders(sessionId, token),
    }).catch(() => undefined);
  }
  forgetSession();
}

export async function ensureSession(): Promise<{ sessionId: string; token: string }> {
  const existingId = localStorage.getItem("shorecast_session") || "";
  const existingToken = localStorage.getItem("shorecast_session_token") || "";
  if (existingId && existingToken) {
    return { sessionId: existingId, token: existingToken };
  }
  const response = await fetch(`${API_BASE}/api/sessions`, { method: "POST" });
  if (!response.ok) throw new Error("Could not open a session");
  const data = await response.json();
  localStorage.setItem("shorecast_session", data.session_id);
  localStorage.setItem("shorecast_session_token", data.token);
  return { sessionId: data.session_id, token: data.token };
}

export async function authorizedSession(): Promise<{ sessionId: string; token: string }> {
  const session = await ensureSession();
  const probe = await fetch(`${API_BASE}/api/sessions/history`, {
    headers: sessionHeaders(session.sessionId, session.token),
  });
  if (probe.status !== 401) return session;
  forgetSession();
  return ensureSession();
}

export function sessionHeaders(sessionId: string, token: string): Record<string, string> {
  return {
    "Content-Type": "application/json",
    "X-Session-Id": sessionId,
    "X-Session-Token": token,
  };
}
