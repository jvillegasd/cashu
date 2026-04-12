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
import { useAllCategoryGroups, useStandaloneCategories, useAllCategories } from "./use-categories";
import type { PaginatedResponse, ApiCategoryGroup, ApiCategory } from "@/types/api";

const mockGroups: ApiCategoryGroup[] = [
  {
    id: 1,
    name: "Housing",
    description: "Housing expenses",
    treat_as_income: false,
    hidden: false,
    categories: [
      { id: 10, name: "Rent", description: "", treat_as_income: false, hidden: false, category_group_id: 1, rollover_type: "none", rollover_start_month: null, created_at: "", updated_at: null },
      { id: 11, name: "Utilities", description: "", treat_as_income: false, hidden: false, category_group_id: 1, rollover_type: "none", rollover_start_month: null, created_at: "", updated_at: null },
    ],
    created_at: "",
    updated_at: null,
  },
  {
    id: 2,
    name: "Income",
    description: "Income sources",
    treat_as_income: true,
    hidden: false,
    categories: [
      { id: 20, name: "Salary", description: "", treat_as_income: true, hidden: false, category_group_id: 2, rollover_type: "none", rollover_start_month: null, created_at: "", updated_at: null },
    ],
    created_at: "",
    updated_at: null,
  },
];

const groupsResponse: PaginatedResponse<ApiCategoryGroup> = {
  items: mockGroups,
  total: 2,
  page: -1,
  page_size: 20,
  total_pages: 1,
  has_next: false,
  has_prev: false,
};

const standaloneResponse: PaginatedResponse<ApiCategory> = {
  items: [
    { id: 99, name: "Miscellaneous", description: "", treat_as_income: false, hidden: false, category_group_id: null, rollover_type: "none", rollover_start_month: null, created_at: "", updated_at: null },
  ],
  total: 1,
  page: -1,
  page_size: 20,
  total_pages: 1,
  has_next: false,
  has_prev: false,
};

beforeEach(() => {
  vi.mocked(apiClient.get).mockImplementation((url: string) => {
    if (url === "/category-groups") return Promise.resolve(groupsResponse);
    if (url === "/categories") return Promise.resolve(standaloneResponse);
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });
});

describe("useAllCategoryGroups", () => {
  it("transforms snake_case to camelCase", async () => {
    const { result } = renderHook(() => useAllCategoryGroups(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.data).toBeDefined());

    const groups = result.current.data!;
    expect(groups).toHaveLength(2);
    expect(groups[0]).toMatchObject({
      id: 1,
      name: "Housing",
      treatAsIncome: false,
      hidden: false,
    });
    expect(groups[1].treatAsIncome).toBe(true);
  });

  it("transforms nested categories", async () => {
    const { result } = renderHook(() => useAllCategoryGroups(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.data).toBeDefined());

    const cats = result.current.data![0].categories;
    expect(cats).toHaveLength(2);
    expect(cats[0]).toMatchObject({ id: 10, name: "Rent", treatAsIncome: false });
  });
});

describe("useStandaloneCategories", () => {
  it("returns ungrouped categories transformed to UI type", async () => {
    const { result } = renderHook(() => useStandaloneCategories(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.data).toBeDefined());

    const cats = result.current.data!;
    expect(cats).toHaveLength(1);
    expect(cats[0]).toMatchObject({ id: 99, name: "Miscellaneous", treatAsIncome: false });
  });
});

describe("useAllCategories", () => {
  it("flattens all categories from groups", async () => {
    const { result } = renderHook(() => useAllCategories(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.data!.length).toBeGreaterThan(0));

    const cats = result.current.data!;
    expect(cats).toHaveLength(3); // Rent, Utilities, Salary
    expect(cats.map((c) => c.name)).toEqual(["Rent", "Utilities", "Salary"]);
  });
});
