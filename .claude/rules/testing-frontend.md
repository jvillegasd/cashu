# Frontend Testing

## Framework & Tools

- **Vitest** — unit tests and hook tests
- **React Testing Library** — hook rendering with `renderHook`
- **Cypress** — component tests and e2e tests
- **jsdom** — DOM environment for Vitest

## Running Tests

```bash
# Unit + hook tests (Vitest)
cd frontend && pnpm test

# Watch mode
cd frontend && pnpm test:watch

# Cypress component tests (headless)
cd frontend && pnpm cy:component

# Cypress e2e tests (requires dev server on :3000)
cd frontend && pnpm cy:e2e

# Cypress interactive mode
cd frontend && pnpm cy:open
```

## Test Structure

```
frontend/
├── src/
│   ├── lib/
│   │   ├── lookup.test.ts           # Pure utility tests
│   │   └── currency.test.ts         # Formatting tests
│   ├── hooks/
│   │   ├── use-accounts.test.tsx    # Hook transform/grouping tests
│   │   ├── use-categories.test.tsx  # Hook transform tests
│   │   └── use-transactions.test.tsx # Composite hook tests
│   └── test/
│       ├── setup.ts                 # Vitest setup (jest-dom matchers)
│       └── wrapper.tsx              # QueryClientProvider wrapper for renderHook
├── cypress/
│   ├── component/                   # Cypress component tests (.cy.tsx)
│   ├── e2e/                         # Cypress e2e tests (.cy.ts)
│   ├── fixtures/                    # API response stubs (JSON)
│   └── support/
│       ├── commands.ts              # Custom commands (login, stubApi)
│       ├── component.ts             # Component test setup (mount)
│       ├── component-index.html     # HTML shell for component tests
│       └── e2e.ts                   # E2E test setup
├── vitest.config.ts                 # Vitest configuration
└── cypress.config.ts                # Cypress configuration
```

## Vitest — Unit & Hook Tests

### Pure utility tests

Test functions in `frontend/src/lib/` directly — no providers needed.

```typescript
import { describe, it, expect } from "vitest";
import { buildCategoryLookup } from "./lookup";

describe("buildCategoryLookup", () => {
  it("maps category IDs to names", () => {
    const { categoryName } = buildCategoryLookup(groups);
    expect(categoryName[10]).toBe("Rent");
  });
});
```

### Hook tests

Use `renderHook` from React Testing Library with a `QueryClientProvider` wrapper. Mock `apiClient` with `vi.mock`.

```typescript
import { renderHook, waitFor } from "@testing-library/react";
import { createWrapper } from "@/test/wrapper";

vi.mock("@/lib/api-client", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
    interceptors: { request: { use: vi.fn() }, response: { use: vi.fn() } },
  },
}));

import apiClient from "@/lib/api-client";
import { useAllAccounts } from "./use-accounts";

beforeEach(() => {
  vi.mocked(apiClient.get).mockImplementation((url: string) => {
    if (url === "/accounts") return Promise.resolve({ data: mockResponse });
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });
});

it("transforms API response", async () => {
  const { result } = renderHook(() => useAllAccounts(), { wrapper: createWrapper() });
  await waitFor(() => expect(result.current.data!.length).toBeGreaterThan(0));
  expect(result.current.data![0].lastUpdated).toBeDefined();
});
```

### Key patterns

- Mock `apiClient` at the module level with `vi.mock` — must be before imports
- Use URL-aware mock implementations for hooks that call multiple endpoints
- For derived hooks (e.g., `useAccountGroups` depends on `useAllAccounts`), wait for the derived data: `expect(result.current.data!.length).toBeGreaterThan(0)`
- Use `createWrapper()` from `frontend/src/test/wrapper.tsx` — creates a fresh `QueryClient` with `retry: false`

## Cypress — Component Tests

### Setup

Components are mounted with `cy.mount()` (configured in `cypress/support/component.ts`). The HTML shell at `cypress/support/component-index.html` must have `<div data-cy-root>`.

### Writing component tests

```tsx
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AccountSheet } from "@/components/accounts/account-sheet";

const F = { force: true } as const; // Required for Sheet/Dialog overlays

const Wrapper = ({ children }: { children: React.ReactNode }) => {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return <QueryClientProvider client={qc}>{children}</QueryClientProvider>;
};

describe("AccountSheet", () => {
  beforeEach(() => {
    cy.intercept("POST", "**/accounts", { statusCode: 201, body: { id: 1 } }).as("create");
  });

  it("submits form", () => {
    cy.mount(<Wrapper><AccountSheet open={true} onOpenChange={cy.stub()} /></Wrapper>);
    cy.get("input[placeholder='e.g. Main Checking']").type("Savings", F);
    cy.contains("Save Account").click(F);
    cy.wait("@create");
  });
});
```

### Key patterns

- **Wrap with QueryClientProvider** for any component that uses TanStack Query hooks
- **Use `{ force: true }`** for all interactions inside Sheet/Dialog components — Radix/Base UI adds an inert overlay that blocks clicks
- **Use `cy.intercept()`** to stub API calls at the network level — this works with axios
- **Use `cy.stub().as("name")`** for callback props — must be created inside `beforeEach` or `it`, not at describe level
- **Use `cy.wait("@alias")`** to assert API calls were made
- **Fixtures** in `cypress/fixtures/` provide reusable API response stubs

## Cypress — E2E Tests

### Setup

E2E tests run against the dev server at `http://localhost:3000`. Start it before running:

```bash
cd frontend && pnpm dev &
pnpm cy:e2e
```

### Authentication bypass

Set the `refreshToken` cookie directly to bypass the auth middleware:

```typescript
beforeEach(() => {
  cy.stubApi();  // Intercept all API calls with fixtures
  cy.setCookie("refreshToken", "test-refresh-token");
});
```

### `cy.stubApi()` command

Defined in `cypress/support/commands.ts` — intercepts all domain API endpoints with fixture data. Use this for pages that need data to render.

### Writing e2e tests

```typescript
describe("Accounts Page", () => {
  beforeEach(() => {
    cy.stubApi();
    cy.setCookie("refreshToken", "test-refresh-token");
  });

  it("displays account groups", () => {
    cy.visit("/accounts");
    cy.wait("@getAccounts");
    cy.contains("Main Checking").should("be.visible");
  });
});
```

## Conventions

- Pure utility functions get Vitest unit tests in the same directory (`*.test.ts`)
- Hook transform logic gets Vitest tests with mocked API (`*.test.tsx`)
- Interactive components get Cypress component tests (`cypress/component/*.cy.tsx`)
- Page-level flows get Cypress e2e tests (`cypress/e2e/*.cy.ts`)
- Always test validation errors, loading states, and empty states
- Test names should describe the user-visible behavior, not implementation details
- Never use `cy.stub()` at describe level — only inside `beforeEach` or `it`
