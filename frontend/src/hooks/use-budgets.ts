import { useMemo } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import apiClient from "@/lib/api-client";
import type { ApiBudget, ApiBudgetSummary } from "@/types/api";
import type { BudgetGroup } from "@/types";

/** Fetch the full budget summary for a month (single API call). */
function useBudgetSummary(month: string) {
  return useQuery({
    queryKey: ["budgets", "summary", month],
    queryFn: () =>
      apiClient.get<ApiBudgetSummary>("/budgets/summary", { params: { month } }),
  });
}

/** Budgets split into inflow/outflow groups, powered by the summary endpoint. */
export function useBudgetsForDisplay(month: string) {
  const { data: summary, isLoading, isError, refetch } = useBudgetSummary(month);

  const result = useMemo(() => {
    if (!summary) {
      return { budgetInflow: [] as BudgetGroup[], budgetOutflow: [] as BudgetGroup[] };
    }

    const inflowMap: Record<string, BudgetGroup["rows"]> = {};
    const outflowMap: Record<string, BudgetGroup["rows"]> = {};

    for (const entry of summary.categories) {
      if (entry.category.hidden) continue;

      const row = {
        id: entry.totals.budget_id,
        categoryId: entry.category.id,
        category: entry.category.name,
        budgeted: entry.totals.budgeted,
        activity: entry.totals.activity,
        available: entry.totals.available,
      };

      const groupName = entry.category.group_name ?? "Other";
      const target = entry.category.is_income ? inflowMap : outflowMap;
      (target[groupName] ??= []).push(row);
    }

    const toGroups = (map: typeof inflowMap): BudgetGroup[] =>
      Object.entries(map).map(([label, rows]) => ({ label, rows }));

    return {
      budgetInflow: toGroups(inflowMap),
      budgetOutflow: toGroups(outflowMap),
    };
  }, [summary]);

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

export function useDeleteBudget() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => apiClient.delete(`/budgets/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["budgets"] }),
  });
}
