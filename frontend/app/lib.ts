export const API_URL = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "");

export const AGENT_LABEL: Record<string, string> = {
  rag: "Notes",
  sql: "Grades",
  deadline: "Deadlines",
  chat: "General",
};

export class Unauthorized extends Error {}

/** fetch with the password header; throws a readable Error on failure. */
export async function api(path: string, init: RequestInit = {}) {
  const headers = new Headers(init.headers);
  headers.set("X-App-Password", sessionStorage.getItem("password") ?? "");
  if (typeof init.body === "string") headers.set("Content-Type", "application/json");

  const res = await fetch(API_URL + path, { ...init, headers }).catch(() => {
    throw new Error(`Can't reach the backend at ${API_URL}. Is uvicorn running?`);
  });
  if (res.status === 401) throw new Unauthorized("Enter the app password.");
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new Error(typeof body?.detail === "string" ? body.detail : `Request failed (${res.status})`);
  }
  return res;
}
