import { useMemo } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import apiClient from "@/lib/api-client";
import type { PaginatedResponse, ApiBudget } from "@/types/api";
import type { BudgetGroup } from "@/types";
import { useAllCategoryGroups } from "./use-categories";

interface BudgetFilters {
  page?: number;
  page_size?: number;
  "month[eq]"?: string;
  [key: string]: string | number | undefined;
}

/** Raw paginated budgets from API. */
export function useBudgets(filters: BudgetFilters = {}) {
  return useQuery({
    queryKey: ["budgets", filters],
    queryFn: () =>
      apiClient
        .get<PaginatedResponse<ApiBudget>>("/budgets", { params: filters })
        .then((r) => r.data),
  });
}

/** Budgets split into inflow/outflow groups with category names resolved. */
export function useBudgetsForDisplay(month: string) {
  const { data: rawPage, isLoading: budgetLoading, isError, refetch } = useBudgets({
    "month[eq]": month,
    page: -1,
  });
  const { data: groups = [] } = useAllCategoryGroups();

  const result = useMemo(() => {
    if (!rawPage?.items || !groups.length) {
      return { budgetInflow: [] as BudgetGroup[], budgetOutflow: [] as BudgetGroup[] };
    }

    // Build lookups
    const catName: Record<number, string> = {};
    const catGroupName: Record<number, string> = {};
    const catIsIncome: Record<number, boolean> = {};

    for (const g of groups) {
      for (const c of g.categories) {
        catName[c.id] = c.name;
        catGroupName[c.id] = g.name;
        catIsIncome[c.id] = g.treatAsIncome;
      }
    }

    // Group budgets by category group, split by income
    const inflowMap: Record<string, { id: number; category: string; budgeted: number; activity: number; available: number }[]> = {};
    const outflowMap: Record<string, { id: number; category: string; budgeted: number; activity: number; available: number }[]> = {};

    for (const b of rawPage.items) {
      const name = catName[b.category_id] ?? "Unknown";
      const groupLabel = catGroupName[b.category_id] ?? "Other";
      const isIncome = catIsIncome[b.category_id] ?? false;
      const row = {
        id: b.id,
        category: name,
        budgeted: b.budgeted,
        activity: b.activity,
        available: b.available,
      };

      const target = isIncome ? inflowMap : outflowMap;
      (target[groupLabel] ??= []).push(row);
    }

    const toGroups = (map: typeof inflowMap): BudgetGroup[] =>
      Object.entries(map).map(([label, rows]) => ({ label, rows }));

    return {
      budgetInflow: toGroups(inflowMap),
      budgetOutflow: toGroups(outflowMap),
    };
  }, [rawPage, groups]);

  return {
    ...result,
    isLoading: budgetLoading,
    isError,
    refetch,
  };
}

export function useCreateBudget() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: Record<string, unknown>) =>
      apiClient.post("/budgets", data).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["budgets"] }),
  });
}

export function useUpdateBudget() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...data }: { id: number } & Record<string, unknown>) =>
      apiClient.put(`/budgets/${id}`, data).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["budgets"] }),
  });
}

export function useCopyBudget() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: { source_month: string; target_month: string; overwrite: boolean }) =>
      apiClient.post("/budgets/copy", data).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["budgets"] }),
  });
}

export function useDeleteBudget() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => apiClient.delete(`/budgets/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["budgets"] }),
  });
}
