import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import apiClient from "@/lib/api-client";
import type { ApiBudgetSettings } from "@/types/api";
import type { BudgetSettings } from "@/types";

function toBudgetSettings(data: ApiBudgetSettings): BudgetSettings {
  return {
    budgetPeriodType: data.budget_period_type,
    budgetPeriodAnchor: data.budget_period_anchor ?? null,
    budgetPeriodInterval: data.budget_period_interval,
  };
}

function toApiPayload(data: Partial<BudgetSettings>): Partial<ApiBudgetSettings> {
  const payload: Record<string, unknown> = {};
  if (data.budgetPeriodType !== undefined) payload.budget_period_type = data.budgetPeriodType;
  if (data.budgetPeriodAnchor !== undefined) payload.budget_period_anchor = data.budgetPeriodAnchor;
  if (data.budgetPeriodInterval !== undefined) payload.budget_period_interval = data.budgetPeriodInterval;
  return payload as Partial<ApiBudgetSettings>;
}

export function useBudgetSettings() {
  return useQuery({
    queryKey: ["budget-settings"],
    queryFn: async (): Promise<BudgetSettings> => {
      const data = await apiClient.get<ApiBudgetSettings>("/budgets/settings");
      return toBudgetSettings(data);
    },
  });
}

export function useUpdateBudgetSettings() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: Partial<BudgetSettings>) =>
      apiClient.patch<ApiBudgetSettings>("/budgets/settings", toApiPayload(data)),
    onSuccess: (data) => {
      qc.setQueryData(["budget-settings"], toBudgetSettings(data));
      qc.invalidateQueries({ queryKey: ["budgets"] });
      qc.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}
