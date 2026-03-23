import type { ApiCategoryGroup, ApiAccount } from "@/types/api";

export type LookupMap = Record<number, string>;

export function buildCategoryLookup(groups: ApiCategoryGroup[]) {
  const categoryName: LookupMap = {};
  const categoryGroupName: LookupMap = {};
  const categoryToGroup: Record<number, number> = {};

  for (const g of groups) {
    categoryGroupName[g.id] = g.name;
    for (const c of g.categories) {
      categoryName[c.id] = c.name;
      categoryToGroup[c.id] = g.id;
    }
  }

  return { categoryName, categoryGroupName, categoryToGroup };
}

export function buildAccountLookup(accounts: ApiAccount[]): LookupMap {
  const map: LookupMap = {};
  for (const a of accounts) map[a.id] = a.name;
  return map;
}
