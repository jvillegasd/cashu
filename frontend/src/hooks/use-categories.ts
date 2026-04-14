import { useMemo } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import apiClient from "@/lib/api-client";
import type { PaginatedResponse, ApiCategoryGroup, ApiCategory } from "@/types/api";
import type { Category, CategoryGroup } from "@/types";

interface Filters {
  page?: number;
  page_size?: number;
  sort_by?: string;
  sort_order?: string;
  [key: string]: string | number | boolean | undefined;
}

function toCategory(c: ApiCategory): Category {
  return {
    id: c.id,
    name: c.name,
    description: c.description,
    treatAsIncome: c.treat_as_income,
    hidden: c.hidden,
    rolloverType: c.rollover_type ?? "none",
    rolloverStartMonth: c.rollover_start_month ?? null,
  };
}

function toCategoryGroup(g: ApiCategoryGroup): CategoryGroup {
  return {
    id: g.id,
    name: g.name,
    description: g.description,
    treatAsIncome: g.treat_as_income,
    hidden: g.hidden,
    categories: g.categories.map(toCategory),
  };
}

/** Fetch all category groups (page=-1) with nested categories, transformed to UI types. */
export function useAllCategoryGroups() {
  return useQuery({
    queryKey: ["category-groups", { page: -1 }],
    queryFn: () =>
      apiClient
        .get<PaginatedResponse<ApiCategoryGroup>>("/category-groups", { params: { page: -1 } })
        .then((r) => r.items.map(toCategoryGroup)),
  });
}

/** Fetch standalone categories (not in any group). */
export function useStandaloneCategories() {
  return useQuery({
    queryKey: ["categories", { standalone: true }],
    queryFn: () =>
      apiClient
        .get<PaginatedResponse<ApiCategory>>("/categories", {
          params: { page: -1, "category_group_id[is_null]": true },
        })
        .then((r) => r.items.map(toCategory)),
  });
}

/** Raw paginated category groups (for advanced use). */
export function useCategoryGroups(filters: Filters = {}) {
  return useQuery({
    queryKey: ["category-groups", filters],
    queryFn: () => apiClient.get<PaginatedResponse<ApiCategoryGroup>>("/category-groups", { params: filters as Record<string, string | number | boolean | undefined> }),
  });
}

/** Raw paginated categories (for advanced use). */
export function useCategories(filters: Filters = {}) {
  return useQuery({
    queryKey: ["categories", filters],
    queryFn: () => apiClient.get<PaginatedResponse<ApiCategory>>("/categories", { params: filters as Record<string, string | number | boolean | undefined> }),
  });
}

/** Flat lookup of all categories from groups (for dropdowns, ID resolution). */
export function useAllCategories() {
  const { data: groups, ...rest } = useAllCategoryGroups();
  const categories = useMemo(
    () => groups?.flatMap((g) => g.categories) ?? [],
    [groups],
  );
  return { data: categories, ...rest };
}

export function useCreateCategory() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: Record<string, unknown>) =>
      apiClient.post<ApiCategory>("/categories", data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["categories"] });
      qc.invalidateQueries({ queryKey: ["category-groups"] });
    },
  });
}

export function useUpdateCategory() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...data }: { id: number } & Record<string, unknown>) =>
      apiClient.put<ApiCategory>(`/categories/${id}`, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["categories"] });
      qc.invalidateQueries({ queryKey: ["category-groups"] });
      qc.invalidateQueries({ queryKey: ["budgets"] });
    },
  });
}

export function useDeleteCategory() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => apiClient.delete(`/categories/${id}`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["categories"] });
      qc.invalidateQueries({ queryKey: ["category-groups"] });
    },
  });
}

export function useCreateCategoryGroup() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: Record<string, unknown>) =>
      apiClient.post<ApiCategoryGroup>("/category-groups", data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["category-groups"] }),
  });
}

export function useUpdateCategoryGroup() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...data }: { id: number } & Record<string, unknown>) =>
      apiClient.put<ApiCategoryGroup>(`/category-groups/${id}`, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["category-groups"] }),
  });
}

export function useDeleteCategoryGroup() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => apiClient.delete(`/category-groups/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["category-groups"] }),
  });
}
