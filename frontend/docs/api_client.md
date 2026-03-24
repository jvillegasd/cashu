# API Client

Class-based HTTP client in `src/lib/api-client.ts` using native `fetch`. No external HTTP libraries (axios removed).

## Instances

| Instance | Base URL | Used By |
|----------|----------|---------|
| `serverApi` | `BACKEND_URL` env var (default: `http://localhost:8000`) | Server Actions, session DAL, API proxy route |
| `clientApi` | `/api` | TanStack Query hooks, client components |

Both are instances of `ApiClient` — same interface, different targets. `serverApi` talks to the backend directly (server-to-server). `clientApi` talks to the Next.js API proxy which forwards requests to the backend with auth cookies.

## Methods

All methods are generic and return typed responses:

| Method | Signature | Description |
|--------|-----------|-------------|
| `get<T>()` | `get<T>(path, init?)` | GET request, returns parsed JSON |
| `post<T>()` | `post<T>(path, body?, init?)` | POST with JSON body |
| `put<T>()` | `put<T>(path, body?, init?)` | PUT with JSON body |
| `patch<T>()` | `patch<T>(path, body?, init?)` | PATCH with JSON body |
| `delete<T>()` | `delete<T>(path, init?)` | DELETE request |
| `raw()` | `raw(path, init?)` | Returns raw `Response` object |

All methods except `raw()` automatically parse JSON responses and throw `ApiError` on non-2xx status codes. `raw()` returns the `Response` directly — use it when you need access to headers (e.g., `Set-Cookie`) or custom status handling.

## Error Handling

Non-2xx responses throw `ApiError`:

```typescript
import { ApiError } from "@/lib/api-client";

try {
  const user = await serverApi.get<User>("/auth/me");
} catch (error) {
  if (error instanceof ApiError) {
    console.log(error.status);     // 401
    console.log(error.statusText); // "Unauthorized"
    console.log(error.body);       // parsed JSON error body from backend
  }
}
```

204 No Content responses return `undefined` (no JSON parsing attempted).

## Usage Examples

### Server-side (Server Actions, session DAL, API proxy)

```typescript
import { serverApi } from "@/lib/api-client";

// Typed GET
const user = await serverApi.get<User>("/auth/me", {
  headers: { Authorization: `Bearer ${accessToken}` },
});

// POST with body
const tokens = await serverApi.post<TokenResponse>("/auth/tokens", {
  email: "test@test.com",
  password: "Test123!",
});

// Raw response (when you need Set-Cookie headers)
const response = await serverApi.raw("/auth/tokens", {
  method: "PUT",
  headers: { Cookie: `refreshToken=${token}` },
});
const setCookie = response.headers.get("set-cookie");
```

### Client-side (TanStack Query hooks, components)

```typescript
import { clientApi } from "@/lib/api-client";

// In a TanStack Query hook
export function useAccounts() {
  return useQuery({
    queryKey: ["accounts"],
    queryFn: () => clientApi.get<Account[]>("/accounts"),
  });
}

// Mutation
export function useCreateAccount() {
  return useMutation({
    mutationFn: (data: AccountCreateIn) =>
      clientApi.post<Account>("/accounts", data),
  });
}
```

## Rules

- **Server-side code** → use `serverApi` (calls backend directly, can pass auth headers)
- **Client-side code** → use `clientApi` (calls `/api/*` proxy which handles auth via cookies)
- Use `raw()` when you need the `Response` object (headers, status codes)
- Never use raw `fetch()` — always use `serverApi` or `clientApi`
- Never import `serverApi` in client components — it contains the backend URL

## API Proxy

The proxy at `src/app/api/[...path]/route.ts` bridges client components to the backend:

1. Client component calls `clientApi.get("/accounts")` → hits `GET /api/accounts`
2. Proxy reads `access_token` cookie → forwards as `Authorization: Bearer` header
3. Backend processes the request → returns response
4. If 401: proxy refreshes token using `refreshToken` cookie, sets new cookies, retries
5. Proxy forwards the response to the client

This means client components never handle tokens — the proxy does it transparently.
