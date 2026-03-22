import { describe, it, expect, vi, beforeEach } from "vitest";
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
import { useTransactionsForDisplay } from "./use-transactions";
import type { PaginatedResponse, ApiTransaction, ApiCategoryGroup, ApiAccount } from "@/types/api";

const mockGroups: PaginatedResponse<ApiCategoryGroup> = {
  items: [
    {
      id: 1, name: "Housing", description: "", treat_as_income: false, hidden: false,
      categories: [
        { id: 10, name: "Rent", description: "", treat_as_income: false, hidden: false, category_group_id: 1, created_at: "", updated_at: null },
      ],
      created_at: "", updated_at: null,
    },
    {
      id: 2, name: "Income", description: "", treat_as_income: true, hidden: false,
      categories: [
        { id: 20, name: "Salary", description: "", treat_as_income: true, hidden: false, category_group_id: 2, created_at: "", updated_at: null },
      ],
      created_at: "", updated_at: null,
    },
  ],
  total: 2, page: -1, page_size: 20, total_pages: 1, has_next: false, has_prev: false,
};

const mockAccounts: PaginatedResponse<ApiAccount> = {
  items: [
    { id: 100, name: "Main Checking", type: "cash", balance: 5000, currency: "USD", status: "active", created_at: "", updated_at: null },
  ],
  total: 1, page: -1, page_size: 20, total_pages: 1, has_next: false, has_prev: false,
};

const mockTransactions: PaginatedResponse<ApiTransaction> = {
  items: [
    { id: 1, date: "2024-03-15", payee: "Landlord", amount: -1500, currency: "USD", notes: "March rent", is_income: false, account_id: 100, category_id: 10, recurrent_id: null, created_at: "", updated_at: null },
    { id: 2, date: "2024-03-01", payee: "ACME Corp", amount: 5000, currency: "USD", notes: "", is_income: true, account_id: 100, category_id: 20, recurrent_id: 5, created_at: "", updated_at: null },
    { id: 3, date: "2024-03-10", payee: "Unknown Shop", amount: -50, currency: "USD", notes: "", is_income: false, account_id: 100, category_id: null, recurrent_id: null, created_at: "", updated_at: null },
  ],
  total: 3, page: 1, page_size: 10, total_pages: 1, has_next: false, has_prev: false,
};

beforeEach(() => {
  vi.mocked(apiClient.get).mockImplementation((url: string) => {
    if (url === "/transactions") return Promise.resolve({ data: mockTransactions });
    if (url === "/category-groups") return Promise.resolve({ data: mockGroups });
    if (url === "/accounts") return Promise.resolve({ data: mockAccounts });
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });
});

describe("useTransactionsForDisplay", () => {
  it("resolves category names from IDs", async () => {
    const { result } = renderHook(() => useTransactionsForDisplay(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.transactions.length).toBeGreaterThan(0));

    expect(result.current.transactions[0].category).toBe("Rent");
    expect(result.current.transactions[1].category).toBe("Salary");
  });

  it("resolves account names from IDs", async () => {
    const { result } = renderHook(() => useTransactionsForDisplay(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.transactions.length).toBeGreaterThan(0));

    expect(result.current.transactions[0].account).toBe("Main Checking");
  });

  it("resolves category group names", async () => {
    const { result } = renderHook(() => useTransactionsForDisplay(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.transactions.length).toBeGreaterThan(0));

    expect(result.current.transactions[0].categoryGroup).toBe("Housing");
    expect(result.current.transactions[1].categoryGroup).toBe("Income");
  });

  it("handles null category_id as Uncategorized", async () => {
    const { result } = renderHook(() => useTransactionsForDisplay(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.transactions.length).toBe(3));

    expect(result.current.transactions[2].category).toBe("Uncategorized");
    expect(result.current.transactions[2].categoryGroup).toBe("");
  });

  it("maps recurrent_id to recurrentId", async () => {
    const { result } = renderHook(() => useTransactionsForDisplay(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.transactions.length).toBeGreaterThan(0));

    expect(result.current.transactions[0].recurrentId).toBeUndefined();
    expect(result.current.transactions[1].recurrentId).toBe(5);
  });

  it("extracts pagination metadata", async () => {
    const { result } = renderHook(() => useTransactionsForDisplay(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.pagination).not.toBeNull());

    expect(result.current.pagination).toEqual({
      total: 3,
      page: 1,
      pageSize: 10,
      totalPages: 1,
      hasNext: false,
      hasPrev: false,
    });
  });

  it("transforms is_income to isIncome", async () => {
    const { result } = renderHook(() => useTransactionsForDisplay(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.transactions.length).toBeGreaterThan(0));

    expect(result.current.transactions[0].isIncome).toBe(false);
    expect(result.current.transactions[1].isIncome).toBe(true);
  });
});
