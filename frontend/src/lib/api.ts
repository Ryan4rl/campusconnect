/**
 * Minimal typed HTTP client for the CampusConnect API.
 *
 * - Base URL comes from `NEXT_PUBLIC_API_URL` (see `.env.example`).
 * - Errors are normalised into `ApiError` so callers never parse responses.
 */

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  readonly status: number;
  readonly detail: unknown;

  constructor(message: string, status: number, detail?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

export type ApiRequestOptions = Omit<RequestInit, "body"> & {
  /** JSON body; serialised automatically. */
  body?: unknown;
  /** Access token for authenticated endpoints. */
  token?: string;
};

export async function apiFetch<T>(
  path: string,
  { body, token, headers, ...init }: ApiRequestOptions = {},
): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, {
    ...init,
    cache: "no-store",
    headers: {
      ...(body !== undefined ? { "Content-Type": "application/json" } : {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...headers,
    },
      ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
    });
  } catch {
    throw new ApiError(
      `Cannot reach the API at ${API_URL}. Is the backend running? (cd backend && .venv/bin/uvicorn app.main:app --port 8000)`,
      0,
    );
  }

  if (response.status === 204) {
    return undefined as T;
  }

  const payload: unknown = await response.json().catch(() => null);

  if (!response.ok) {
    const detail = (payload as { detail?: unknown } | null)?.detail;
    throw new ApiError(
      typeof detail === "string"
        ? detail
        : response.status >= 500
          ? "The API hit a server error. Check the backend terminal (database up?)."
          : "Request failed.",
      response.status,
      detail,
    );
  }

  return payload as T;
}
