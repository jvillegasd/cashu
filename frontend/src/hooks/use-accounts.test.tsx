import { describe, it, expect, vi, beforeEach } from "vitest";
import { renderHook, waitFor } from "@testing-library/react";
import { createWrapper } from "@/test/wrapper";

// Mock apiClient before importing the hook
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
import { useAllAccounts, useAccountGroups } from "./use-accounts";
import type { PaginatedResponse, ApiAccount } from "@/types/api";

const mockAccounts: ApiAccount[] = [
  { id: 1, name: "Main Checking", type: "cash", balance: 5000, currency: "USD", status: "active", is_default: false, converted_balance: null, closed_at: null, created_at: "2024-01-01T00:00:00Z", updated_at: null },
  { id: 2, name: "Savings", type: "cash", balance: 15000, currency: "USD", status: "active", is_default: false, converted_balance: null, closed_at: null, created_at: "2024-01-01T00:00:00Z", updated_at: "2024-06-01T00:00:00Z" },
  { id: 3, name: "Visa ****4242", type: "credit", balance: -1500, currency: "USD", status: "active", is_default: false, converted_balance: null, closed_at: null, created_at: "2024-01-01T00:00:00Z", updated_at: null },
  { id: 4, name: "Brokerage", type: "investment", balance: 25000, currency: "USD", status: "active", is_default: false, converted_balance: null, closed_at: null, created_at: "2024-01-01T00:00:00Z", updated_at: null },
];

const mockResponse: PaginatedResponse<ApiAccount> = {
  items: mockAccounts,
  total: 4,
  page: -1,
  page_size: 20,
  total_pages: 1,
  has_next: false,
  has_prev: false,
};

beforeEach(() => {
  vi.mocked(apiClient.get).mockImplementation((url: string) => {
    if (url === "/accounts") return Promise.resolve(mockResponse);
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });
});

describe("useAllAccounts", () => {
  it("transforms API accounts to UI shape", async () => {
    const { result } = renderHook(() => useAllAccounts(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.data).toBeDefined());

    const accounts = result.current.data!;
    expect(accounts).toHaveLength(4);
    expect(accounts[0]).toEqual({
      id: 1,
      name: "Main Checking",
      type: "cash",
      balance: 5000,
      currency: "USD",
      status: "active",
      isDefault: false,
      convertedBalance: null,
      closedAt: null,
      lastUpdated: "2024-01-01T00:00:00Z", // falls back to created_at
    });
  });

  it("uses updated_at when available", async () => {
    const { result } = renderHook(() => useAllAccounts(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.data).toBeDefined());

    expect(result.current.data![1].lastUpdated).toBe("2024-06-01T00:00:00Z");
  });
});

describe("useAccountGroups", () => {
  it("groups accounts by type with correct labels", async () => {
    const { result } = renderHook(() => useAccountGroups(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.data!.length).toBeGreaterThan(0));

    const groups = result.current.data!;
    expect(groups).toHaveLength(3); // cash, credit, investment (no loan)

    expect(groups[0].label).toBe("Cash & Banking");
    expect(groups[0].type).toBe("cash");
    expect(groups[0].accounts).toHaveLength(2);

    expect(groups[1].label).toBe("Credit Cards");
    expect(groups[1].type).toBe("credit");
    expect(groups[1].accounts).toHaveLength(1);

    expect(groups[2].label).toBe("Investments");
    expect(groups[2].type).toBe("investment");
    expect(groups[2].accounts).toHaveLength(1);
  });

  it("preserves TYPE_ORDER (cash before credit before investment)", async () => {
    const { result } = renderHook(() => useAccountGroups(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.data!.length).toBeGreaterThan(0));

    const types = result.current.data!.map((g) => g.type);
    expect(types).toEqual(["cash", "credit", "investment"]);
  });

  it("returns empty array when no accounts", async () => {
    vi.mocked(apiClient.get).mockResolvedValue({ ...mockResponse, items: [] });

    const { result } = renderHook(() => useAccountGroups(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.isLoading).toBe(false));
    expect(result.current.data).toEqual([]);
  });
});
