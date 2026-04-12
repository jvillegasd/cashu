import { useMemo } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import apiClient, { ApiError } from "@/lib/api-client";
import type { PaginatedResponse, ApiTransaction, ApiImportResult } from "@/types/api";
import type { Transaction } from "@/types";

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

/** Transactions with names resolved by the backend + pagination metadata. */
export function useTransactionsForDisplay(filters: TransactionFilters = {}) {
  const { data: rawPage, isLoading, isError, refetch } = useTransactions(filters);

  const transactions = useMemo(() => {
    if (!rawPage?.items) return [];
    return rawPage.items.map((t): Transaction => {
      const cat = t.category;
      const group = cat?.category_group;
      const isIncome = cat
        ? cat.treat_as_income || (group?.treat_as_income ?? false)
        : false;
      const isTrackable = cat
        ? !cat.hidden && !(group?.hidden ?? false)
        : true;
      return {
        id: t.id,
        date: t.date,
        category: cat?.name ?? "Uncategorized",
        categoryGroup: group?.name ?? "",
        categoryId: t.category_id,
        payee: t.payee,
        amount: t.amount,
        currency: t.currency,
        account: t.account.name,
        accountId: t.account_id,
        notes: t.notes,
        isIncome,
        isTrackable,
        recurrentId: t.recurrent_id,
        recurrent: t.recurrent ? {
          id: t.recurrent.id,
          merchant: t.recurrent.merchant,
          cadence: t.recurrent.cadence,
          expectedAmount: t.recurrent.expected_amount,
        } : null,
        exchangeRateId: t.exchange_rate_id,
        exchangeRateValue: t.exchange_rate_value,
      };
    });
  }, [rawPage]);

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
    isLoading,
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
      qc.invalidateQueries({ queryKey: ["accounts"] });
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
      qc.invalidateQueries({ queryKey: ["accounts"] });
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
      qc.invalidateQueries({ queryKey: ["accounts"] });
    },
  });
}

export function useImportTransactions() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (formData: FormData): Promise<ApiImportResult> => {
      const response = await fetch("/api/transactions/import", {
        method: "POST",
        body: formData,
      });
      if (!response.ok) {
        let body: unknown;
        try {
          body = await response.json();
        } catch {
          body = await response.text().catch(() => undefined);
        }
        throw new ApiError(response.status, response.statusText, body);
      }
      return response.json();
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["transactions"] });
      qc.invalidateQueries({ queryKey: ["dashboard"] });
      qc.invalidateQueries({ queryKey: ["accounts"] });
    },
  });
}
