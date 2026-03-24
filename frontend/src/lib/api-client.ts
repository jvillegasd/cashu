export class ApiError extends Error {
  constructor(
    public status: number,
    public statusText: string,
    public body?: unknown
  ) {
    super(`${status} ${statusText}`);
    this.name = "ApiError";
  }
}

export class ApiClient {
  constructor(private baseURL: string) {}

  async get<T>(path: string, init?: RequestInit): Promise<T> {
    return this.request<T>(path, { ...init, method: "GET" });
  }

  async post<T>(path: string, body?: unknown, init?: RequestInit): Promise<T> {
    return this.request<T>(path, {
      ...init,
      method: "POST",
      ...(body !== undefined && { body: JSON.stringify(body) }),
    });
  }

  async put<T>(path: string, body?: unknown, init?: RequestInit): Promise<T> {
    return this.request<T>(path, {
      ...init,
      method: "PUT",
      ...(body !== undefined && { body: JSON.stringify(body) }),
    });
  }

  async patch<T>(path: string, body?: unknown, init?: RequestInit): Promise<T> {
    return this.request<T>(path, {
      ...init,
      method: "PATCH",
      ...(body !== undefined && { body: JSON.stringify(body) }),
    });
  }

  async delete<T = void>(path: string, init?: RequestInit): Promise<T> {
    return this.request<T>(path, { ...init, method: "DELETE" });
  }

  async request<T>(path: string, init?: RequestInit): Promise<T> {
    const response = await fetch(`${this.baseURL}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...init?.headers,
      },
    });

    if (!response.ok) {
      let body: unknown;
      try {
        body = await response.json();
      } catch {
        body = await response.text().catch(() => undefined);
      }
      throw new ApiError(response.status, response.statusText, body);
    }

    if (response.status === 204) return undefined as T;

    return response.json();
  }

  /**
   * Raw fetch — returns the Response object directly.
   * Use when you need access to headers (e.g., Set-Cookie) or status codes.
   */
  async raw(path: string, init?: RequestInit): Promise<Response> {
    return fetch(`${this.baseURL}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...init?.headers,
      },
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
