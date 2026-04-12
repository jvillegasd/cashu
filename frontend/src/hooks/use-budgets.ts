import { useMemo } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import apiClient from "@/lib/api-client";
import type { ApiBudget, ApiBudgetSummary } from "@/types/api";
import type { BaseIncome, BudgetGroup } from "@/types";

/** Fetch the full budget summary for a month (single API call). */
function useBudgetSummary(month: string) {
  return useQuery({
    queryKey: ["budgets", "summary", month],
    queryFn: () =>
      apiClient.get<ApiBudgetSummary>("/budgets/summary", { params: { month } }),
  });
}

/** Compute the budgetable/available value for an inflow row based on the base income setting. */
function computeInflowAvailable(budgeted: number, activity: number, baseIncome: BaseIncome): number {
  switch (baseIncome) {
    case "expected": return budgeted;
    case "current": return activity;
    case "larger": return Math.max(budgeted, activity);
  }
}

/** Budget suggestions for a specific category/month (lazy-loaded on focus). */
export function useBudgetSuggestions(month: string, categoryId: number | null) {
  return useQuery({
    queryKey: ["budgets", "suggestions", month, categoryId],
    queryFn: () =>
      apiClient.get<{
        previous_budgeted: number | null;
        previous_activity: number | null;
        average_activity_3m: number | null;
        recurring_total: number | null;
        left_to_budget: number;
      }>("/budgets/suggestions", { params: { month, category_id: categoryId } }),
    enabled: categoryId !== null,
    staleTime: 60_000,
  });
}

/** Budgets split into inflow/outflow groups, powered by the summary endpoint. */
export function useBudgetsForDisplay(month: string, baseIncome: BaseIncome = "expected") {
  const { data: summary, isLoading, isError, refetch } = useBudgetSummary(month);

  const result = useMemo(() => {
    if (!summary) {
      return {
        budgetInflow: [] as BudgetGroup[],
        budgetOutflow: [] as BudgetGroup[],
        generalPoolCarryover: 0,
      };
    }

    const inflowMap: Record<string, BudgetGroup["rows"]> = {};
    const outflowMap: Record<string, BudgetGroup["rows"]> = {};

    for (const entry of summary.categories) {
      const isIncome = entry.category.is_income;
      const available = isIncome
        ? computeInflowAvailable(entry.totals.budgeted, entry.totals.activity, baseIncome)
        : entry.totals.available;

      const row = {
        id: entry.totals.budget_id,
        categoryId: entry.category.id,
        category: entry.category.name,
        budgeted: entry.totals.budgeted,
        activity: entry.totals.activity,
        available,
        carryover: entry.totals.carryover ?? 0,
      };

      const groupName = entry.category.group_name ?? "Other";
      const target = isIncome ? inflowMap : outflowMap;
      (target[groupName] ??= []).push(row);
    }

    const toGroups = (map: typeof inflowMap): BudgetGroup[] =>
      Object.entries(map).map(([label, rows]) => ({ label, rows }));

    return {
      budgetInflow: toGroups(inflowMap),
      budgetOutflow: toGroups(outflowMap),
      generalPoolCarryover: summary.general_pool_carryover ?? 0,
    };
  }, [summary, baseIncome]);

  return {
    ...result,
    isLoading,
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

export function useMoveBudget() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: {
      month: string;
      from_category_id: number;
      to_category_id: number;
      amount: number;
    }) => apiClient.post<unknown>("/budgets/move", data),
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

export function useClearBudgets() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (month: string) =>
      apiClient.delete("/budgets/clear", { params: { month } }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["budgets"] }),
  });
}
