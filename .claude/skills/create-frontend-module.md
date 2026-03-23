---
name: create-frontend-module
description: Scaffold a new frontend domain module with page, components, hooks, types, and tests
---

# Create Frontend Domain Module

Scaffolds a complete frontend domain module following the established patterns in the Cashu project. Generates the page, form/sheet components, delete dialog, hook file, types, and tests.

## Input

Ask the user for:

1. **Domain name** (singular, lowercase) — e.g., `goal`, `tag`, `payment`
2. **Domain plural** (for routes/URLs) — e.g., `goals`, `tags`, `payments`
3. **Display fields** — fields shown in the table/list (name:type pairs). Types: `string`, `number`, `date`, `boolean`, `currency`
4. **Form fields** — fields in the create/edit form (may differ from display fields). Include select sources like `category_id:select:categories`, `account_id:select:accounts`
5. **Backend router prefix** — e.g., `/goals` (must match the backend router)
6. **Has grouping** (yes/no) — whether items are grouped in the table (like accounts by type, categories by group)

## File Structure Generated

```
frontend/src/
├── app/(dashboard)/{domain_plural}/
│   └── page.tsx                              # Main page with table + sidebar
├── components/{domain_plural}/
│   ├── {domain}-sheet.tsx                    # Create/edit form (shadcn Sheet)
│   └── delete-{domain}-dialog.tsx            # Delete confirmation (shadcn Dialog)
├── hooks/
│   └── use-{domain_plural}.ts                # TanStack Query hooks (queries + mutations)
├── types/
│   └── api.ts                                # Add Api{Domain} interface (UPDATE existing file)
│   └── index.ts                              # Add {Domain} UI interface (UPDATE existing file)
cypress/
├── component/
│   ├── {domain}-sheet.cy.tsx                 # Component test for form sheet
│   └── delete-{domain}-dialog.cy.tsx         # Component test for delete dialog
└── e2e/
    └── {domain_plural}.cy.ts                 # E2E test for the page
```

## Step 1: Add Types

### Add API type to `frontend/src/types/api.ts`

Add an interface that mirrors the backend `*Out` schema exactly (snake_case):

```typescript
export interface Api{DomainPascal} {
  id: number;
  // ... fields from backend schema, snake_case
  created_at: string;
  updated_at: string | null;
}
```

### Add UI type to `frontend/src/types/index.ts`

Add a camelCase interface for component consumption:

```typescript
export interface {DomainPascal} {
  id: number;
  // ... fields in camelCase
}
```

## Step 2: Create Hook File

Create `frontend/src/hooks/use-{domain_plural}.ts` following the pattern in `frontend/src/hooks/use-accounts.ts`:

```typescript
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import apiClient from "@/lib/api-client";
import type { PaginatedResponse, Api{DomainPascal} } from "@/types/api";
import type { {DomainPascal} } from "@/types";

interface {DomainPascal}Filters {
  page?: number;
  page_size?: number;
  sort_by?: string;
  sort_order?: string;
  [key: string]: string | number | boolean | undefined;
}

function to{DomainPascal}(a: Api{DomainPascal}): {DomainPascal} {
  return {
    id: a.id,
    // ... map snake_case → camelCase
  };
}
```

Include these hooks:
- `useAll{DomainPascal}s()` — fetch all with `page: -1`, transform to UI type
- `use{DomainPascal}s(filters)` — paginated, raw API response
- `useCreate{DomainPascal}()` — POST mutation, invalidates query key
- `useUpdate{DomainPascal}()` — PUT mutation with `{ id, ...data }`
- `useDelete{DomainPascal}()` — DELETE mutation

If the domain has FK fields (category_id, account_id) that need name resolution, add a composite `use{DomainPascal}sForDisplay(filters)` hook following the pattern in `frontend/src/hooks/use-transactions.ts`.

## Step 3: Create the Page

Create `frontend/src/app/(dashboard)/{domain_plural}/page.tsx` following the pattern in `frontend/src/app/(dashboard)/accounts/page.tsx`:

Structure:
```typescript
"use client";

import { useState, useEffect } from "react";
import { PageHeader } from "@/components/layout/page-header";
import { {DomainPascal}Sheet } from "@/components/{domain_plural}/{domain}-sheet";
import { Delete{DomainPascal}Dialog } from "@/components/{domain_plural}/delete-{domain}-dialog";
import { useAll{DomainPascal}s } from "@/hooks/use-{domain_plural}";
import { TableSkeleton, QueryError } from "@/components/shared/page-skeleton";
import { formatCurrency } from "@/lib/currency";
import type { {DomainPascal} } from "@/types";

export default function {DomainPascal}sPage() {
  const { data = [], isLoading, isError, refetch } = useAll{DomainPascal}s();

  const [addOpen, setAddOpen] = useState(false);
  const [editItem, setEditItem] = useState<{DomainPascal} | null>(null);
  const [deleteItem, setDeleteItem] = useState<{DomainPascal} | null>(null);

  // ... render
}
```

Page must include:
- **PageHeader** with title and "Add" button
- **Loading state**: `<TableSkeleton />` when `isLoading`
- **Error state**: `<QueryError />` when `isError`
- **Data table** with columns matching display fields
- **Table styling**: Follow the design system — `bg-surface-container-lowest rounded-xl shadow-ambient`, no borders (use background shifts), `hover:bg-surface-container-high` on rows
- **Row click** → open edit sheet
- **Delete button** → visible on row hover with `opacity-0 group-hover:opacity-100`
- **Pagination** if data is paginated (page size toggle: 10, 20, 50)
- **Modals**: `{DomainPascal}Sheet` for add/edit, `Delete{DomainPascal}Dialog` for delete

## Step 4: Create the Form Sheet

Create `frontend/src/components/{domain_plural}/{domain}-sheet.tsx` following the pattern in `frontend/src/components/accounts/account-sheet.tsx`:

Structure:
```typescript
"use client";

import { useState, useEffect } from "react";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import { useCreate{DomainPascal}, useUpdate{DomainPascal} } from "@/hooks/use-{domain_plural}";
import type { {DomainPascal} } from "@/types";

interface {DomainPascal}SheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  {domain}?: {DomainPascal} | null;  // null = create mode, object = edit mode
}
```

Must include:
- **`showSuccessToast()`** and **`showErrorToast()`** local functions (green/red left border, icon, sonner toast at bottom-left)
- **`useEffect`** to populate form from prop in edit mode, clear in create mode (deps: `[{domain}, open]`)
- **`validate()`** function with inline error messages + error toast for first error
- **`handleSave()`** that calls create or update mutation with snake_case payload
- **`isSaving`** = `createMutation.isPending || updateMutation.isPending`
- **Save button** with `disabled={isSaving}` and `{isSaving ? "Saving..." : label}` text
- **Input styling**: `bg-surface-container-low border-none rounded-lg p-4 text-sm focus:ring-2 focus:ring-primary-container/10`
- **Select dropdowns** for FK fields — use ID-based values, load data from hooks (e.g., `useAllCategoryGroups()`)
- **Sheet config**: `side="right"`, `showCloseButton={false}`, custom close button in header

## Step 5: Create the Delete Dialog

Create `frontend/src/components/{domain_plural}/delete-{domain}-dialog.tsx` following the pattern in `frontend/src/components/accounts/delete-account-dialog.tsx`:

Structure:
```typescript
"use client";

import { Dialog, DialogContent } from "@/components/ui/dialog";
import { toast } from "sonner";
import { useDelete{DomainPascal} } from "@/hooks/use-{domain_plural}";
import type { {DomainPascal} } from "@/types";

interface Delete{DomainPascal}DialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  {domain}: {DomainPascal} | null;
}
```

Must include:
- **Warning icon** in error-container background
- **Confirmation text** with item identifier displayed
- **Cancel + Delete buttons** in a 2-column grid
- **Context detail footer** showing item info (name, key metric)
- **Delete mutation** with `onSuccess` callback showing success toast
- Return `null` when `{domain}` prop is null

## Step 6: Add Nav Link

Update `frontend/src/components/layout/top-nav.tsx`:
- Add a nav link for the new page in the navigation items array
- Use the appropriate Material Symbols icon
- Link to `/{domain_plural}`

## Step 7: Create Tests

### Vitest hook test: `frontend/src/hooks/use-{domain_plural}.test.tsx`

Follow the pattern in `frontend/src/hooks/use-accounts.test.tsx`:

- Mock `@/lib/api-client` with `vi.mock`
- Test `useAll{DomainPascal}s()` transform (snake_case → camelCase)
- Test derived/grouped hooks if applicable
- Use `renderHook` with `createWrapper()` from `@/test/wrapper`
- Use `waitFor` with `expect(result.current.data!.length).toBeGreaterThan(0)` for async hooks

### Cypress component test: `frontend/cypress/component/{domain}-sheet.cy.tsx`

Follow the pattern in `frontend/cypress/component/account-sheet.cy.tsx`:

- Wrap component in `QueryClientProvider`
- Use `cy.intercept()` to stub API calls
- Use `{ force: true }` for all interactions inside Sheet (Radix overlay)
- Test create mode: empty form, validation errors, successful submission
- Test edit mode: pre-filled fields, update submission

### Cypress component test: `frontend/cypress/component/delete-{domain}-dialog.cy.tsx`

Follow the pattern in `frontend/cypress/component/delete-account-dialog.cy.tsx`:

- Test item info display
- Test null guard (renders nothing)
- Test cancel and delete button interactions (use `{ force: true }`)

### Cypress e2e test: `frontend/cypress/e2e/{domain_plural}.cy.ts`

Follow the pattern in `frontend/cypress/e2e/accounts.cy.ts`:

- Add fixture file `frontend/cypress/fixtures/{domain_plural}.json` with sample API response
- Update `cy.stubApi()` in `frontend/cypress/support/commands.ts` to intercept the new endpoint
- Use `cy.stubApi()` + `cy.setCookie("refreshToken", "...")` in `beforeEach`
- Test: page loads with data, items display correctly, add sheet opens, row click opens edit sheet

## Step 8: Verify

1. **TypeScript**: `cd frontend && pnpm build` — must pass
2. **Vitest**: `cd frontend && pnpm test` — must pass
3. **Cypress component**: `cd frontend && pnpm cy:component` — must pass
4. **Lint**: `cd frontend && pnpm lint` — must pass

## Naming Conventions

| Concept | Convention | Example (domain=`goal`) |
|---|---|---|
| Route | `frontend/src/app/(dashboard)/{domain_plural}/page.tsx` | `goals/page.tsx` |
| Component dir | `frontend/src/components/{domain_plural}/` | `components/goals/` |
| Form sheet | `{domain}-sheet.tsx` | `goal-sheet.tsx` |
| Delete dialog | `delete-{domain}-dialog.tsx` | `delete-goal-dialog.tsx` |
| Hook file | `frontend/src/hooks/use-{domain_plural}.ts` | `hooks/use-goals.ts` |
| API type | `Api{DomainPascal}` | `ApiGoal` |
| UI type | `{DomainPascal}` | `Goal` |
| Query key | `["{domain_plural}"]` | `["goals"]` |
| Router prefix | `/{domain_plural}` | `/goals` |

## Design System Reminders

- **Cards**: `bg-surface-container-lowest rounded-xl shadow-ambient`
- **No borders**: Use background shifts for separation, not 1px borders
- **Tables**: `border-separate border-spacing-y-0 table-fixed`, header: `text-xs font-semibold uppercase tracking-widest bg-surface-container-low/30`
- **Hover**: `hover:bg-surface-container-high transition-all cursor-pointer`
- **Buttons (primary)**: `bg-primary-container text-on-primary rounded-lg shadow-ambient hover:opacity-95 active:scale-[0.98]`
- **Buttons (secondary)**: `bg-secondary-container text-on-secondary-container rounded-lg hover:opacity-80`
- **Inputs**: `bg-surface-container-low border-none rounded-lg focus:ring-2 focus:ring-primary-container/10`
- **Text colors**: `text-on-surface` (primary), `text-on-surface-variant` (secondary), never `text-black`
- **Income amounts**: `text-on-tertiary-fixed-variant`
- **Error/negative**: `text-error`
- **Icons**: `<span className="material-symbols-outlined">icon_name</span>`
- **Toasts**: Sonner, positioned `bottom-left`, green left border for success, red for error

## Checklist

- [ ] API type added to `frontend/src/types/api.ts`
- [ ] UI type added to `frontend/src/types/index.ts`
- [ ] Hook file created with transform, queries, mutations
- [ ] Page created with PageHeader, table, loading/error states, pagination
- [ ] Form sheet created with validation, create/edit modes, mutation wiring
- [ ] Delete dialog created with mutation wiring
- [ ] Nav link added to top-nav
- [ ] Vitest hook test created
- [ ] Cypress component tests created (sheet + dialog)
- [ ] Cypress e2e test created with fixture
- [ ] `cy.stubApi()` updated in commands.ts
- [ ] `pnpm build` passes
- [ ] `pnpm test` passes
- [ ] `pnpm cy:component` passes
