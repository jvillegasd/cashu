import { useMemo } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import apiClient from "@/lib/api-client";
import type { PaginatedResponse, ApiRecurrentTransaction } from "@/types/api";
import type { RecurrentTransaction } from "@/types";
import { useAllCategoryGroups } from "./use-categories";
import { useAllAccounts } from "./use-accounts";
import { buildCategoryLookup } from "@/lib/lookup";

interface RecurrentFilters {
  page?: number;
  page_size?: number;
  sort_by?: string;
  sort_order?: string;
  [key: string]: string | number | boolean | undefined;
}

/** Raw paginated recurrent transactions from API. */
export function useRecurrentTransactions(filters: RecurrentFilters = {}) {
  return useQuery({
    queryKey: ["recurrent-transactions", filters],
    queryFn: () =>
      apiClient
        .get<PaginatedResponse<ApiRecurrentTransaction>>("/recurrent-transactions", { params: filters as Record<string, string | number | boolean | undefined> }),
  });
}

/** Recurrent transactions with resolved category/account names. */
export function useRecurrentForDisplay(filters: RecurrentFilters = {}) {
  const { data: rawPage, isLoading: rtLoading, isError, refetch, isFetching } = useRecurrentTransactions(filters);
  const { data: groups = [] } = useAllCategoryGroups();
  const { data: accounts = [] } = useAllAccounts();

  const lookup = useMemo(() => {
    if (!groups.length) return null;
    return buildCategoryLookup(
      groups.map((g) => ({
        id: g.id,
        name: g.name,
        description: g.description,
        treat_as_income: g.treatAsIncome,
        hidden: g.hidden,
        categories: g.categories.map((c) => ({
          id: c.id,
          name: c.name,
          description: c.description,
          treat_as_income: c.treatAsIncome,
          hidden: c.hidden,
          category_group_id: null,
          created_at: "",
          updated_at: null,
        })),
        created_at: "",
        updated_at: null,
      })),
    );
  }, [groups]);

  const accountMap = useMemo(() => {
    const m: Record<number, string> = {};
    for (const a of accounts) m[a.id] = a.name;
    return m;
  }, [accounts]);

  const incomeCategories = useMemo(() => {
    const set = new Set<number>();
    for (const g of groups) {
      for (const c of g.categories) {
        if (c.treatAsIncome || g.treatAsIncome) set.add(c.id);
      }
    }
    return set;
  }, [groups]);

  const recurrentTransactions = useMemo(() => {
    if (!rawPage?.items || !lookup) return [];
    return rawPage.items.map((r): RecurrentTransaction => ({
      id: r.id,
      merchant: r.merchant,
      cadence: r.cadence as RecurrentTransaction["cadence"],
      anchorDate: r.anchor_date,
      amount: r.expected_amount,
      currency: r.currency,
      status: r.status as RecurrentTransaction["status"],
      category: r.category_id ? (lookup.categoryName[r.category_id] ?? "Uncategorized") : "Uncategorized",
      categoryId: r.category_id,
      categoryGroup: r.category_id
        ? (lookup.categoryGroupName[lookup.categoryToGroup[r.category_id]] ?? "")
        : "",
      account: r.account_id ? (accountMap[r.account_id] ?? "Unknown") : "Unknown",
      accountId: r.account_id,
      isIncome: r.category_id ? incomeCategories.has(r.category_id) : false,
      description: r.description ?? "",
      notes: r.notes ?? "",
      startDate: r.start_date,
      endDate: r.end_date,
      cycles: (r.cycles ?? []).map((c) => ({
        billingDate: c.billing_date,
        cycleStart: c.cycle_start,
        cycleEnd: c.cycle_end,
        isPaid: c.is_paid,
        transactionId: c.transaction_id,
      })),
    }));
  }, [rawPage, lookup, accountMap, incomeCategories]);

  return {
    recurrentTransactions,
    total: rawPage?.total ?? 0,
    page: rawPage?.page ?? 1,
    pageSize: rawPage?.page_size ?? 20,
    totalPages: rawPage?.total_pages ?? 1,
    hasNext: rawPage?.has_next ?? false,
    hasPrev: rawPage?.has_prev ?? false,
    isLoading: rtLoading,
    isFetching,
    isError,
    refetch,
  };
}

interface RecurrentBurn {
  total_income: number;
  total_expenses: number;
  current_month_paid: number;
  previous_month_paid: number;
}

/** Fetch monthly burn totals (income + expenses) for all active recurrent items. */
export function useRecurrentBurn() {
  return useQuery({
    queryKey: ["recurrent-transactions", "burn"],
    queryFn: () => apiClient.get<RecurrentBurn>("/recurrent-transactions/burn"),
  });
}

function invalidateRecurrentAndDashboard(qc: ReturnType<typeof useQueryClient>) {
  qc.invalidateQueries({ queryKey: ["recurrent-transactions"] });
  qc.invalidateQueries({ queryKey: ["dashboard"] });
}

export function useCreateRecurrent() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: Record<string, unknown>) =>
      apiClient.post<ApiRecurrentTransaction>("/recurrent-transactions", data),
    onSuccess: () => invalidateRecurrentAndDashboard(qc),
  });
}

export function useUpdateRecurrent() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...data }: { id: number } & Record<string, unknown>) =>
      apiClient.put<ApiRecurrentTransaction>(`/recurrent-transactions/${id}`, data),
    onSuccess: () => invalidateRecurrentAndDashboard(qc),
  });
}

export function useDeleteRecurrent() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => apiClient.delete(`/recurrent-transactions/${id}`),
    onSuccess: () => invalidateRecurrentAndDashboard(qc),
  });
}
