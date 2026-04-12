import { describe, it, expect, vi, beforeEach } from "vitest";
import { renderHook, waitFor } from "@testing-library/react";
import { createWrapper } from "@/test/wrapper";

vi.mock("@/lib/api-client", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    patch: vi.fn(),
    delete: vi.fn(),
    request: vi.fn(),
    raw: vi.fn(),
  },
}));

import apiClient from "@/lib/api-client";
import { useTransactionsForDisplay } from "./use-transactions";
import type { PaginatedResponse, ApiTransaction } from "@/types/api";

const mockTransactions: PaginatedResponse<ApiTransaction> = {
  items: [
    { id: 1, date: "2024-03-15", payee: "Landlord", amount: -1500, currency: "USD", notes: "March rent", account_id: 100, category_id: 10, recurrent_id: null, account: { id: 100, name: "Main Checking" }, category: { id: 10, name: "Rent", treat_as_income: false, hidden: false, category_group: { id: 1, name: "Housing", treat_as_income: false, hidden: false } }, recurrent: null, exchange_rate_id: null, exchange_rate_value: null, created_at: "", updated_at: null },
    { id: 2, date: "2024-03-01", payee: "ACME Corp", amount: 5000, currency: "USD", notes: "", account_id: 100, category_id: 20, recurrent_id: 5, account: { id: 100, name: "Main Checking" }, category: { id: 20, name: "Salary", treat_as_income: true, hidden: false, category_group: { id: 2, name: "Income", treat_as_income: true, hidden: false } }, recurrent: { id: 5, merchant: "ACME Corp", cadence: "monthly", expected_amount: 5000 }, exchange_rate_id: null, exchange_rate_value: null, created_at: "", updated_at: null },
    { id: 3, date: "2024-03-10", payee: "Unknown Shop", amount: -50, currency: "USD", notes: "", account_id: 100, category_id: null, recurrent_id: null, account: { id: 100, name: "Main Checking" }, category: null, recurrent: null, exchange_rate_id: null, exchange_rate_value: null, created_at: "", updated_at: null },
  ],
  total: 3, page: 1, page_size: 10, total_pages: 1, has_next: false, has_prev: false,
};

beforeEach(() => {
  vi.mocked(apiClient.get).mockImplementation((url: string) => {
    if (url === "/transactions") return Promise.resolve(mockTransactions);
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });
});

describe("useTransactionsForDisplay", () => {
  it("maps category_name to category", async () => {
    const { result } = renderHook(() => useTransactionsForDisplay(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.transactions.length).toBeGreaterThan(0));

    expect(result.current.transactions[0].category).toBe("Rent");
    expect(result.current.transactions[1].category).toBe("Salary");
  });

  it("maps account_name to account", async () => {
    const { result } = renderHook(() => useTransactionsForDisplay(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.transactions.length).toBeGreaterThan(0));

    expect(result.current.transactions[0].account).toBe("Main Checking");
  });

  it("maps category_group_name to categoryGroup", async () => {
    const { result } = renderHook(() => useTransactionsForDisplay(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.transactions.length).toBeGreaterThan(0));

    expect(result.current.transactions[0].categoryGroup).toBe("Housing");
    expect(result.current.transactions[1].categoryGroup).toBe("Income");
  });

  it("handles null category_name as Uncategorized", async () => {
    const { result } = renderHook(() => useTransactionsForDisplay(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.transactions.length).toBe(3));

    expect(result.current.transactions[2].category).toBe("Uncategorized");
    expect(result.current.transactions[2].categoryGroup).toBe("");
  });

  it("maps recurrent_id to recurrentId", async () => {
    const { result } = renderHook(() => useTransactionsForDisplay(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.transactions.length).toBeGreaterThan(0));

    expect(result.current.transactions[0].recurrentId).toBeNull();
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

  it("derives isIncome from category treat_as_income", async () => {
    const { result } = renderHook(() => useTransactionsForDisplay(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.transactions.length).toBeGreaterThan(0));

    expect(result.current.transactions[0].isIncome).toBe(false); // Rent — not income
    expect(result.current.transactions[1].isIncome).toBe(true);  // Salary — income category
    expect(result.current.transactions[2].isIncome).toBe(false); // No category — defaults to false
  });

  it("derives isTrackable from category hidden flags", async () => {
    const { result } = renderHook(() => useTransactionsForDisplay(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.transactions.length).toBeGreaterThan(0));

    expect(result.current.transactions[0].isTrackable).toBe(true);  // Rent — not hidden
    expect(result.current.transactions[1].isTrackable).toBe(true);  // Salary — not hidden
    expect(result.current.transactions[2].isTrackable).toBe(true);  // No category — trackable by default
  });
});
