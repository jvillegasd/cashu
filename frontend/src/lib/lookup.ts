import type { ApiAccount } from "@/types/api";

export type LookupMap = Record<number, string>;

/**
 * Structural subset of an ApiCategoryGroup that `buildCategoryLookup`
 * actually needs. Keeping this local (instead of taking the full
 * ApiCategoryGroup) lets callers pass trimmed-down shapes without
 * having to fill in unrelated fields like rollover metadata.
 */
export interface CategoryLookupGroup {
  id: number;
  name: string;
  categories: { id: number; name: string }[];
}

export function buildCategoryLookup(groups: CategoryLookupGroup[]) {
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
