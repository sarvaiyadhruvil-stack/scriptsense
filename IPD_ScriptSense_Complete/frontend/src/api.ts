const configuredBase = import.meta.env.VITE_API_BASE_URL?.trim();
const BASE = (configuredBase || (import.meta.env.PROD ? window.location.origin : "http://localhost:8000")).replace(/\/$/, "");

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

export async function request<T>(path: string, token?: string | null, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (options.body && !(options.body instanceof FormData)) headers.set("Content-Type", "application/json");
  const response = await fetch(`${BASE}${path}`, { ...options, headers });
  if (!response.ok) {
    let message = `Request failed (${response.status}).`;
    try { const data = await response.json() as { detail?: string }; if (data.detail) message = data.detail; } catch { /* ignore */ }
    throw new ApiError(response.status, message);
  }
  return response.json() as Promise<T>;
}

export const percent = (value: number | null | undefined) => value == null ? "—" : `${Math.round(value * 100)}%`;
export const dateText = (value: string | null | undefined) => value ? new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(new Date(value)) : "No due date";
