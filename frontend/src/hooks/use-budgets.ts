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
        .get<PaginatedResponse<ApiBudget>>("/budgets", { params: filters as Record<string, string | number | boolean | undefined> }),
  });
}

/** Activity (transaction sums) per category for a month. */
function useMonthActivity(month: string) {
  return useQuery({
    queryKey: ["budgets", "activity", month],
    queryFn: () =>
      apiClient.get<Record<string, number>>("/budgets/activity", { params: { month } }),
  });
}

/** Budgets split into inflow/outflow groups with category names resolved.
 *  Activity comes from actual transactions, available = budgeted + activity. */
export function useBudgetsForDisplay(month: string) {
  const { data: rawPage, isLoading: budgetLoading, isError, refetch } = useBudgets({
    "month[eq]": month,
    page: -1,
  });
  const { data: groups = [] } = useAllCategoryGroups();
  const { data: activityMap } = useMonthActivity(month);

  const result = useMemo(() => {
    if (!groups.length) {
      return { budgetInflow: [] as BudgetGroup[], budgetOutflow: [] as BudgetGroup[] };
    }

    // Index existing budgets by category_id
    const budgetByCat: Record<number, ApiBudget> = {};
    if (rawPage?.items) {
      for (const b of rawPage.items) {
        budgetByCat[b.category_id] = b;
      }
    }

    // Build rows from ALL categories, filling in budget data or zeros
    const inflowMap: Record<string, BudgetGroup["rows"]> = {};
    const outflowMap: Record<string, BudgetGroup["rows"]> = {};

    for (const g of groups) {
      if (g.hidden) continue;
      for (const c of g.categories) {
        if (c.hidden) continue;
        const existing = budgetByCat[c.id];
        const budgeted = existing?.budgeted ?? 0;
        const activity = activityMap?.[String(c.id)] ?? 0;
        const row = {
          id: existing?.id ?? null,
          categoryId: c.id,
          category: c.name,
          budgeted,
          activity,
          available: budgeted + activity,
        };

        const target = g.treatAsIncome ? inflowMap : outflowMap;
        (target[g.name] ??= []).push(row);
      }
    }

    const toGroups = (map: typeof inflowMap): BudgetGroup[] =>
      Object.entries(map).map(([label, rows]) => ({ label, rows }));

    return {
      budgetInflow: toGroups(inflowMap),
      budgetOutflow: toGroups(outflowMap),
    };
  }, [rawPage, groups, activityMap]);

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
      apiClient.post<ApiBudget>("/budgets", data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["budgets"] });
    },
  });
}

export function useUpdateBudget() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...data }: { id: number } & Record<string, unknown>) =>
      apiClient.put<ApiBudget>(`/budgets/${id}`, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["budgets"] });
    },
  });
}

export function useCopyBudget() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: { source_month: string; target_month: string; overwrite: boolean }) =>
      apiClient.post<unknown>("/budgets/copy", data),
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
