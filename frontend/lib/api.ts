/**
 * Thin fetch wrapper for the FastAPI backend.
 *
 * By default requests are relative and handled by the Next.js rewrites in
 * next.config.ts. Set NEXT_PUBLIC_API_BASE_URL to call the backend directly
 * (make sure its CORS_ORIGINS includes this frontend's origin).
 */
const baseUrl = (process.env.NEXT_PUBLIC_API_BASE_URL ?? "").replace(/\/$/, "");

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${baseUrl}${path}`, {
    ...init,
    headers: {
      Accept: "application/json",
      ...(init?.body ? { "Content-Type": "application/json" } : {}),
      ...init?.headers,
    },
    cache: "no-store",
  });

  if (!response.ok) {
    let detail = "";
    try {
      const body: { detail?: string } = await response.json();
      detail = body.detail ?? "";
    } catch {
      // Non-JSON error; fall back to the status line.
    }
    throw new Error(detail || `${response.status} ${response.statusText} (${path})`);
  }

  return (await response.json()) as T;
}

export const get = <T>(path: string): Promise<T> => request<T>(path);

export const post = <T>(path: string, body: object = {}): Promise<T> =>
  request<T>(path, { method: "POST", body: JSON.stringify(body) });
