---
name: api-client-frontend
description: Use the project's ApiClient class when writing frontend code that makes HTTP requests. Ensures correct instance (serverApi vs clientApi), typed responses, and proper error handling.
---

# API Client — Frontend

When writing frontend code that makes HTTP requests, always use the `ApiClient` class from `frontend/src/lib/api-client.ts`. Never use raw `fetch()` or axios.

## Two Instances

| Instance | Import | Base URL | Context |
|----------|--------|----------|---------|
| `serverApi` | `import { serverApi } from "@/lib/api-client"` | `BACKEND_URL` env var | Server Actions, `session.ts`, API proxy route |
| `clientApi` | `import { clientApi } from "@/lib/api-client"` | `/api` | TanStack Query hooks, client components |

**`serverApi`** calls the FastAPI backend directly (server-to-server). Use in any server-only code.

**`clientApi`** calls the Next.js API proxy at `/api/*` which handles auth via httpOnly cookies. Use in any client-side code.

## Methods

```typescript
// All methods are generic — pass the response type
await api.get<T>(path, init?)           // GET, returns parsed JSON
await api.post<T>(path, body?, init?)   // POST with JSON body
await api.put<T>(path, body?, init?)    // PUT with JSON body
await api.patch<T>(path, body?, init?)  // PATCH with JSON body
await api.delete<T>(path, init?)        // DELETE
await api.raw(path, init?)              // Returns raw Response object
```

## Error Handling

Non-2xx responses throw `ApiError` with `status`, `statusText`, and parsed `body`:

```typescript
import { ApiError } from "@/lib/api-client";

try {
  await serverApi.get<User>("/auth/me");
} catch (error) {
  if (error instanceof ApiError) {
    // error.status, error.statusText, error.body
  }
}
```

## When to Use `raw()`

Use `raw()` when you need access to response headers or custom status handling. Common cases:
- Reading `Set-Cookie` headers (token refresh)
- Checking status codes without throwing
- Streaming responses

```typescript
const response = await serverApi.raw("/auth/tokens", {
  method: "PUT",
  headers: { Cookie: `refreshToken=${token}` },
});
const setCookie = response.headers.get("set-cookie");
```

## Patterns

### TanStack Query hook (client-side)

```typescript
import { clientApi } from "@/lib/api-client";

export function useAccounts() {
  return useQuery({
    queryKey: ["accounts"],
    queryFn: () => clientApi.get<Account[]>("/accounts"),
  });
}

export function useCreateAccount() {
  return useMutation({
    mutationFn: (data: AccountCreateIn) =>
      clientApi.post<Account>("/accounts", data),
  });
}
```

### Server Action (server-side)

```typescript
"use server";
import { serverApi } from "@/lib/api-client";

export async function createAccount(data: AccountCreateIn) {
  return serverApi.post<Account>("/auth/tokens", data);
}
```

### Server Component data fetch (server-side)

```typescript
import { serverApi } from "@/lib/api-client";
import { getAccessToken } from "@/lib/session";

export default async function AccountsPage() {
  const token = await getAccessToken();
  const accounts = await serverApi.get<Account[]>("/accounts", {
    headers: { Authorization: `Bearer ${token}` },
  });
  return <AccountsList accounts={accounts} />;
}
```

## Rules

- **Never use raw `fetch()`** — always use `serverApi` or `clientApi`
- **Never import `serverApi` in client components** — it exposes the backend URL
- **Never import `clientApi` in server-only files** — use `serverApi` instead
- **Always type your responses** — `get<User>()` not `get()`
- **Handle `ApiError`** — catch and check `error.status` for specific error handling
