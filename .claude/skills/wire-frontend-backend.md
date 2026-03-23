---
name: wire-frontend-backend
description: Wire a frontend page/component to its backend API by creating types, hooks, and replacing mock data with real API calls
---

# Wire Frontend to Backend API

Connects a frontend page or component to its corresponding backend API endpoints. Replaces mock data imports with TanStack Query hooks, adds API response types, handles snake_case↔camelCase transformation, and wires form mutations.

## Input

Ask the user for:

1. **Domain name** — e.g., `account`, `transaction`, `category`
2. **Backend router file** — e.g., `backend/src/account/router.py` (to read endpoint URLs and response schemas)
3. **Frontend page or component** — e.g., `frontend/src/app/(dashboard)/accounts/page.tsx`
4. **What to wire** — page data display, form submissions, or both

## Step 1: Read the Backend Contract

Read the backend files to understand the API shape:

1. **Router** (`backend/src/{domain}/router.py`) — endpoint URLs, HTTP methods, status codes
2. **Schemas** (`backend/src/{domain}/schemas.py`) — `*Out` schema fields (this is the API response shape)
3. **Pagination** — all list endpoints return `PaginatedResponse[T]` with structure:
   ```
   { items: T[], total, page, page_size, total_pages, has_next, has_prev }
   ```
4. Note the **router prefix** (e.g., `/accounts`, `/category-groups`)

## Step 2: Add API Response Type

Add a snake_case interface to `frontend/src/types/api.ts` that exactly mirrors the backend `*Out` schema:

```typescript
export interface Api{DomainPascal} {
  id: number;
  // ... all fields from the backend *Out schema, keeping snake_case
  created_at: string;
  updated_at: string | null;
}
```

The `PaginatedResponse<T>` generic is already defined in `frontend/src/types/api.ts`.

## Step 3: Add/Verify UI Type

Check `frontend/src/types/index.ts` for the camelCase UI type. If it doesn't exist, create it. UI types use camelCase and omit `created_at`/`updated_at`.

## Step 4: Create or Update the Hook File

Create or update `frontend/src/hooks/use-{domain_plural}.ts` following this pattern:

### Transform function (snake_case → camelCase)

```typescript
function to{DomainPascal}(a: Api{DomainPascal}): {DomainPascal} {
  return {
    id: a.id,
    fieldName: a.field_name,  // snake_case → camelCase
    // ... map all fields
  };
}
```

### "Fetch all" hook (for dropdowns, lookups)

```typescript
export function useAll{DomainPascal}s() {
  return useQuery({
    queryKey: ["{domain_plural}", { page: -1 }],
    queryFn: () =>
      apiClient
        .get<PaginatedResponse<Api{DomainPascal}>>("/{router_prefix}", { params: { page: -1 } })
        .then((r) => r.data.items.map(to{DomainPascal})),
  });
}
```

Use `page: -1` to fetch all items (backend convention for "no pagination").

### Paginated hook (for tables)

```typescript
export function use{DomainPascal}s(filters: Filters = {}) {
  return useQuery({
    queryKey: ["{domain_plural}", filters],
    queryFn: () =>
      apiClient
        .get<PaginatedResponse<Api{DomainPascal}>>("/{router_prefix}", { params: filters })
        .then((r) => r.data),
  });
}
```

### Composite "for display" hook (when IDs need name resolution)

If the domain has FK fields like `category_id` or `account_id` that the UI displays as names, create a composite hook:

```typescript
export function use{DomainPascal}sForDisplay(filters: Filters = {}) {
  const { data: rawPage, isLoading, isError, refetch } = use{DomainPascal}s(filters);
  const { data: groups = [] } = useAllCategoryGroups();
  const { data: accounts = [] } = useAllAccounts();

  // Build lookup maps with useMemo
  const lookup = useMemo(() => { /* ... */ }, [groups]);
  const accountMap = useMemo(() => { /* ... */ }, [accounts]);

  // Transform items with useMemo
  const items = useMemo(() => {
    if (!rawPage?.items || !lookup) return [];
    return rawPage.items.map((item) => ({
      // ... map fields, resolve IDs to names via lookup
      category: lookup.categoryName[item.category_id] ?? "Uncategorized",
      account: accountMap[item.account_id] ?? "Unknown",
    }));
  }, [rawPage, lookup, accountMap]);

  return { items, pagination: rawPage ? { /* extract pagination */ } : null, isLoading, isError, refetch };
}
```

Use `buildCategoryLookup()` from `frontend/src/lib/lookup.ts` for category/group name resolution.
Use `buildAccountLookup()` from `frontend/src/lib/lookup.ts` for account name resolution.

### CRUD mutation hooks

```typescript
export function useCreate{DomainPascal}() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: Record<string, unknown>) =>
      apiClient.post("/{router_prefix}", data).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["{domain_plural}"] }),
  });
}

export function useUpdate{DomainPascal}() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...data }: { id: number } & Record<string, unknown>) =>
      apiClient.put(`/{router_prefix}/${id}`, data).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["{domain_plural}"] }),
  });
}

export function useDelete{DomainPascal}() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => apiClient.delete(`/{router_prefix}/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["{domain_plural}"] }),
  });
}
```

If mutations affect other domains (e.g., transactions affect dashboard), invalidate those query keys too.

## Step 5: Wire the Page

Replace mock data imports in the page file:

### Replace data source

```diff
- import { myData } from "@/lib/mock-data";
+ import { useMyHook } from "@/hooks/use-{domain}";
+ import { TableSkeleton, QueryError } from "@/components/shared/page-skeleton";
```

### Add hook call and loading/error states

```typescript
const { data = [], isLoading, isError, refetch } = useMyHook();

if (isLoading) return <TableSkeleton rows={8} />;
if (isError) return <QueryError message="Failed to load data." onRetry={() => refetch()} />;
```

### Handle data grouping client-side

If the page displays grouped data but the API returns flat items, add grouping logic (see `useAccountGroups()` in `frontend/src/hooks/use-accounts.ts` for the pattern).

### Handle pagination

For pages with server-side pagination:
- Add `page` and `pageSize` state to the page component
- Pass them as filters to the hook: `useMyHook({ page, page_size: pageSize })`
- Use `pagination.total`, `pagination.totalPages`, `pagination.hasNext`, `pagination.hasPrev` from the hook return value
- Remove client-side slicing (`items.slice(start, end)`)

### Handle expandedGroups initialization

When data loads asynchronously, initialize `expandedGroups` via `useEffect`:

```typescript
const [expandedGroups, setExpandedGroups] = useState<Set<string>>(new Set());

useEffect(() => {
  if (data.length > 0 && expandedGroups.size === 0) {
    setExpandedGroups(new Set(data.map((g) => g.label)));
  }
}, [data]);
```

## Step 6: Wire Form Components (Sheets/Dialogs)

For form components that create/update/delete records:

### Replace mock data with hooks

```diff
- import { categoryGroups, accountGroups } from "@/lib/mock-data";
+ import { useAllCategoryGroups } from "@/hooks/use-categories";
+ import { useAllAccounts } from "@/hooks/use-accounts";
+ import { useCreateMyDomain, useUpdateMyDomain } from "@/hooks/use-{domain}";
```

### Add hooks inside the component

```typescript
const { data: categoryGroups = [] } = useAllCategoryGroups();
const { data: accounts = [] } = useAllAccounts();
const createMutation = useCreateMyDomain();
const updateMutation = useUpdateMyDomain();
const isSaving = createMutation.isPending || updateMutation.isPending;
```

### Change form selects from name-based to ID-based

```diff
- <option key={c.id} value={c.name}>{c.name}</option>
+ <option key={c.id} value={c.id}>{c.name}</option>
```

### Wire handleSave to mutations

```typescript
function handleSave() {
  if (!validate()) return;
  const payload = {
    field_name: value,           // Use snake_case for API
    category_id: category ? Number(category) : null,
    account_id: account ? Number(account) : null,
  };
  const callbacks = {
    onSuccess: () => {
      onOpenChange(false);
      showSuccessToast("Created", name);
    },
    onError: () => showErrorToast("Failed to save"),
  };
  if (isEditing) {
    updateMutation.mutate({ id: item!.id, ...payload }, callbacks);
  } else {
    createMutation.mutate(payload, callbacks);
  }
}
```

### Wire delete dialogs

```typescript
const deleteMutation = useDeleteMyDomain();

function handleDelete() {
  if (!item) return;
  deleteMutation.mutate(item.id, {
    onSuccess: () => {
      onOpenChange(false);
      showSuccessToast("Deleted", item.name);
    },
  });
}
```

### Add loading state to save button

```diff
- <button onClick={handleSave}>Save</button>
+ <button onClick={handleSave} disabled={isSaving} className="... disabled:opacity-60">
+   {isSaving ? "Saving..." : "Save"}
+ </button>
```

## Step 7: Verify

1. **TypeScript**: `cd frontend && pnpm build` — must pass with no type errors
2. **Unit tests**: `cd frontend && pnpm test` — existing tests must still pass
3. **Mock data check**: `grep -r "mock-data" frontend/src/` — the wired page/component should no longer import from mock-data (dashboard components are excepted — no backend endpoints exist for them)

## Key Conventions

| Convention | Detail |
|---|---|
| API types | `frontend/src/types/api.ts` — snake_case, mirrors backend `*Out` schemas exactly |
| UI types | `frontend/src/types/index.ts` — camelCase, used by components |
| Transform | Done in hooks via `to{DomainPascal}()` functions, never in components |
| Hooks location | `frontend/src/hooks/use-{domain_plural}.ts` |
| API client | `frontend/src/lib/api-client.ts` — axios with JWT interceptors, base URL from `NEXT_PUBLIC_API_URL` |
| Pagination | Backend uses `page=-1` for "fetch all". `PaginatedResponse<T>` wraps all list endpoints |
| Query keys | Use domain plural as first element: `["{domain_plural}", filters]` |
| Mutation payloads | Send snake_case field names to match backend schemas |
| ID resolution | Use `buildCategoryLookup()` and `buildAccountLookup()` from `frontend/src/lib/lookup.ts` |
| Loading state | Use `TableSkeleton` from `frontend/src/components/shared/page-skeleton.tsx` |
| Error state | Use `QueryError` from `frontend/src/components/shared/page-skeleton.tsx` |
| Toast pattern | `showSuccessToast()` / `showErrorToast()` defined locally in each component |
| Sheet/Dialog overlays | Radix/Base UI adds inert overlays — use `{ force: true }` in Cypress tests |

## Checklist

Before marking the wiring as complete, verify:

- [ ] API response type added to `frontend/src/types/api.ts`
- [ ] UI type exists in `frontend/src/types/index.ts`
- [ ] Hook file created/updated with transform, queries, and mutations
- [ ] Page imports hook instead of mock data
- [ ] Page handles loading state (TableSkeleton)
- [ ] Page handles error state (QueryError)
- [ ] Form selects use IDs instead of names
- [ ] Form save calls mutation with snake_case payload
- [ ] Delete dialog calls delete mutation
- [ ] Save button shows loading state when `isPending`
- [ ] `pnpm build` passes
- [ ] `pnpm test` passes
