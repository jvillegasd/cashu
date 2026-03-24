import { useMemo } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import apiClient from "@/lib/api-client";
import type { PaginatedResponse, ApiTransaction } from "@/types/api";
import type { Transaction } from "@/types";
import { useAllCategoryGroups } from "./use-categories";
import { useAllAccounts } from "./use-accounts";
import { buildCategoryLookup } from "@/lib/lookup";

interface TransactionFilters {
  page?: number;
  page_size?: number;
  sort_by?: string;
  sort_order?: string;
  [key: string]: string | number | boolean | undefined;
}

/** Raw paginated transactions from API. */
export function useTransactions(filters: TransactionFilters = {}) {
  return useQuery({
    queryKey: ["transactions", filters],
    queryFn: () =>
      apiClient
        .get<PaginatedResponse<ApiTransaction>>("/transactions", { params: filters as Record<string, string | number | boolean | undefined> }),
  });
}

/** Transactions with resolved category/account names + pagination metadata. */
export function useTransactionsForDisplay(filters: TransactionFilters = {}) {
  const { data: rawPage, isLoading: txLoading, isError, refetch } = useTransactions(filters);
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

  const transactions = useMemo(() => {
    if (!rawPage?.items || !lookup) return [];
    return rawPage.items.map((t): Transaction => ({
      id: t.id,
      date: t.date,
      category: t.category_id ? (lookup.categoryName[t.category_id] ?? "Uncategorized") : "Uncategorized",
      categoryGroup: t.category_id
        ? (lookup.categoryGroupName[lookup.categoryToGroup[t.category_id]] ?? "")
        : "",
      payee: t.payee,
      amount: t.amount,
      currency: t.currency,
      account: t.account_id ? (accountMap[t.account_id] ?? "Unknown") : "Unknown",
      notes: t.notes,
      isIncome: t.is_income,
      recurrentId: t.recurrent_id ?? undefined,
    }));
  }, [rawPage, lookup, accountMap]);

  const pagination = rawPage
    ? {
        total: rawPage.total,
        page: rawPage.page,
        pageSize: rawPage.page_size,
        totalPages: rawPage.total_pages,
        hasNext: rawPage.has_next,
        hasPrev: rawPage.has_prev,
      }
    : null;

  return {
    transactions,
    pagination,
    isLoading: txLoading,
    isError,
    refetch,
  };
}

export function useCreateTransaction() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: Record<string, unknown>) =>
      apiClient.post<ApiTransaction>("/transactions", data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["transactions"] });
      qc.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}

export function useUpdateTransaction() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...data }: { id: number } & Record<string, unknown>) =>
      apiClient.put<ApiTransaction>(`/transactions/${id}`, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["transactions"] });
      qc.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}

export function useDeleteTransaction() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => apiClient.delete(`/transactions/${id}`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["transactions"] });
      qc.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });
}
