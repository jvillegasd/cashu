import { describe, it, expect } from "vitest";
import { buildCategoryLookup, buildAccountLookup } from "./lookup";
import type { ApiCategoryGroup, ApiAccount } from "@/types/api";

describe("buildCategoryLookup", () => {
  const groups: ApiCategoryGroup[] = [
    {
      id: 1,
      name: "Housing",
      description: "",
      treat_as_income: false,
      hidden: false,
      categories: [
        { id: 10, name: "Rent", description: "", treat_as_income: false, hidden: false, category_group_id: 1, created_at: "", updated_at: null },
        { id: 11, name: "Utilities", description: "", treat_as_income: false, hidden: false, category_group_id: 1, created_at: "", updated_at: null },
      ],
      created_at: "",
      updated_at: null,
    },
    {
      id: 2,
      name: "Income",
      description: "",
      treat_as_income: true,
      hidden: false,
      categories: [
        { id: 20, name: "Salary", description: "", treat_as_income: true, hidden: false, category_group_id: 2, created_at: "", updated_at: null },
      ],
      created_at: "",
      updated_at: null,
    },
  ];

  it("maps category IDs to names", () => {
    const { categoryName } = buildCategoryLookup(groups);
    expect(categoryName[10]).toBe("Rent");
    expect(categoryName[11]).toBe("Utilities");
    expect(categoryName[20]).toBe("Salary");
  });

  it("maps category group IDs to names", () => {
    const { categoryGroupName } = buildCategoryLookup(groups);
    expect(categoryGroupName[1]).toBe("Housing");
    expect(categoryGroupName[2]).toBe("Income");
  });

  it("maps categories to their group IDs", () => {
    const { categoryToGroup } = buildCategoryLookup(groups);
    expect(categoryToGroup[10]).toBe(1);
    expect(categoryToGroup[11]).toBe(1);
    expect(categoryToGroup[20]).toBe(2);
  });

  it("returns empty maps for empty input", () => {
    const result = buildCategoryLookup([]);
    expect(result.categoryName).toEqual({});
    expect(result.categoryGroupName).toEqual({});
    expect(result.categoryToGroup).toEqual({});
  });

  it("handles groups with no categories", () => {
    const emptyGroup: ApiCategoryGroup[] = [
      { id: 99, name: "Empty", description: "", treat_as_income: false, hidden: false, categories: [], created_at: "", updated_at: null },
    ];
    const { categoryGroupName, categoryName } = buildCategoryLookup(emptyGroup);
    expect(categoryGroupName[99]).toBe("Empty");
    expect(Object.keys(categoryName)).toHaveLength(0);
  });
});

describe("buildAccountLookup", () => {
  const accounts: ApiAccount[] = [
    { id: 1, name: "Main Checking", type: "cash", balance: 5000, currency: "USD", status: "active", is_default: false, converted_balance: null, closed_at: null, created_at: "", updated_at: null },
    { id: 2, name: "Visa ****4242", type: "credit", balance: -1500, currency: "USD", status: "active", is_default: false, converted_balance: null, closed_at: null, created_at: "", updated_at: null },
  ];

  it("maps account IDs to names", () => {
    const lookup = buildAccountLookup(accounts);
    expect(lookup[1]).toBe("Main Checking");
    expect(lookup[2]).toBe("Visa ****4242");
  });

  it("returns empty map for empty input", () => {
    expect(buildAccountLookup([])).toEqual({});
  });
});
