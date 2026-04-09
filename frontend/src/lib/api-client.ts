export class ApiError extends Error {
  retryAfter?: number;

  constructor(
    public status: number,
    public statusText: string,
    public body?: unknown,
    retryAfter?: number,
  ) {
    super(`${status} ${statusText}`);
    this.name = "ApiError";
    this.retryAfter = retryAfter;
  }
}

export interface ApiRequestInit extends RequestInit {
  params?: Record<string, string | number | boolean | null | undefined>;
}

export class ApiClient {
  constructor(private baseURL: string) {}

  async get<T>(path: string, init?: ApiRequestInit): Promise<T> {
    return this.request<T>(path, { ...init, method: "GET" });
  }

  async post<T>(path: string, body?: unknown, init?: ApiRequestInit): Promise<T> {
    return this.request<T>(path, {
      ...init,
      method: "POST",
      ...(body !== undefined && { body: JSON.stringify(body) }),
    });
  }

  async put<T>(path: string, body?: unknown, init?: ApiRequestInit): Promise<T> {
    return this.request<T>(path, {
      ...init,
      method: "PUT",
      ...(body !== undefined && { body: JSON.stringify(body) }),
    });
  }

  async patch<T>(path: string, body?: unknown, init?: ApiRequestInit): Promise<T> {
    return this.request<T>(path, {
      ...init,
      method: "PATCH",
      ...(body !== undefined && { body: JSON.stringify(body) }),
    });
  }

  async delete<T = void>(path: string, init?: ApiRequestInit): Promise<T> {
    return this.request<T>(path, { ...init, method: "DELETE" });
  }

  private buildUrl(path: string, params?: Record<string, string | number | boolean | null | undefined>): string {
    const url = `${this.baseURL}${path}`;
    if (!params) return url;
    const searchParams = new URLSearchParams();
    for (const [key, value] of Object.entries(params)) {
      if (value != null) searchParams.append(key, String(value));
    }
    const qs = searchParams.toString();
    return qs ? `${url}?${qs}` : url;
  }

  async request<T>(path: string, init?: ApiRequestInit): Promise<T> {
    const { params, ...fetchInit } = init ?? {};
    const response = await fetch(this.buildUrl(path, params), {
      ...fetchInit,
      headers: {
        "Content-Type": "application/json",
        ...fetchInit?.headers,
      },
    });

    if (!response.ok) {
      let body: unknown;
      try {
        body = await response.json();
      } catch {
        body = await response.text().catch(() => undefined);
      }
      const retryAfter = response.status === 429
        ? parseInt(response.headers.get("retry-after") || "60", 10)
        : undefined;
      throw new ApiError(response.status, response.statusText, body, retryAfter);
    }

    if (response.status === 204) return undefined as T;

    return response.json();
  }

  /**
   * Raw fetch — returns the Response object directly.
   * Use when you need access to headers (e.g., Set-Cookie) or status codes.
   */
  async raw(path: string, init?: RequestInit): Promise<Response> {
    const headers = new Headers(init?.headers);
    if (!headers.has("content-type")) {
      headers.set("Content-Type", "application/json");
    }
    return fetch(`${this.baseURL}${path}`, {
      ...init,
      headers,
    });
  }
}

/** Server-side client — calls the backend directly */
export const serverApi = new ApiClient(
  process.env.BACKEND_URL || "http://localhost:8000"
);

/** Client-side client — calls the Next.js API proxy */
export const clientApi = new ApiClient("/api");

/** @deprecated Use clientApi instead */
export default clientApi;
