import type { ApiErrorShape } from "./types";

export class ApiError extends Error {
  status: number;
  fields: Record<string, string>;
  details: string[];

  constructor(status: number, message: string, fields: Record<string, string> = {}, details: string[] = []) {
    super(message);
    this.status = status;
    this.fields = fields;
    this.details = details;
  }
}

const SAFE_METHODS = new Set(["GET", "HEAD", "OPTIONS"]);
let csrfToken: string | null = null;

function readCookie(name: string): string | null {
  const match = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`));
  return match ? decodeURIComponent(match[1]) : null;
}

async function ensureCsrf(): Promise<string> {
  const cookie = readCookie("csrftoken");
  if (cookie) {
    csrfToken = cookie;
    return cookie;
  }
  if (!csrfToken) {
    const response = await fetch("/api/auth/csrf/", { credentials: "same-origin" });
    if (!response.ok) throw new ApiError(response.status, "Could not start a secure session.");
    const data = (await response.json()) as { csrfToken: string };
    csrfToken = data.csrfToken;
  }
  return csrfToken;
}

export async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const method = (options.method || "GET").toUpperCase();
  const headers: Record<string, string> = {
    Accept: "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };
  if (options.body) headers["Content-Type"] = "application/json";
  if (!SAFE_METHODS.has(method)) headers["X-CSRFToken"] = await ensureCsrf();

  const response = await fetch(path, {
    ...options,
    method,
    headers,
    credentials: "same-origin",
  });

  if (response.status === 204) return undefined as T;
  const text = await response.text();
  let data: unknown = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      if (!response.ok) throw new ApiError(response.status, "The server returned an unreadable answer.");
    }
  }
  if (!response.ok) {
    const shaped = data as ApiErrorShape | null;
    const error = shaped?.error;
    throw new ApiError(
      response.status,
      error?.message || "Something went wrong. Please try again.",
      error?.fields || {},
      error?.details || [],
    );
  }
  return data as T;
}

export const api = {
  get: <T>(path: string) => request<T>(path),
  post: <T>(path: string, body?: unknown) =>
    request<T>(path, { method: "POST", body: body === undefined ? undefined : JSON.stringify(body) }),
  patch: <T>(path: string, body: unknown) =>
    request<T>(path, { method: "PATCH", body: JSON.stringify(body) }),
  put: <T>(path: string, body: unknown) =>
    request<T>(path, { method: "PUT", body: JSON.stringify(body) }),
  delete: <T>(path: string) => request<T>(path, { method: "DELETE" }),
};
