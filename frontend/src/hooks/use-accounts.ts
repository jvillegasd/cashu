import { useMemo } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import apiClient from "@/lib/api-client";
import type { PaginatedResponse, ApiAccount } from "@/types/api";
import type { Account, AccountGroup } from "@/types";

interface AccountFilters {
  page?: number;
  page_size?: number;
  sort_by?: string;
  sort_order?: string;
  [key: string]: string | number | undefined;
}

function toAccount(a: ApiAccount): Account {
  return {
    id: a.id,
    name: a.name,
    type: a.type as Account["type"],
    balance: a.balance,
    currency: a.currency,
    status: a.status as Account["status"],
    lastUpdated: a.updated_at ?? a.created_at,
  };
}

const TYPE_LABELS: Record<string, string> = {
  cash: "Cash & Banking",
  credit: "Credit Cards",
  investment: "Investments",
  loan: "Loans",
};

const TYPE_ORDER = ["cash", "credit", "investment", "loan"];

/** Fetch all accounts (page=-1), transformed to UI type. */
export function useAllAccounts() {
  return useQuery({
    queryKey: ["accounts", { page: -1 }],
    queryFn: () =>
      apiClient
        .get<PaginatedResponse<ApiAccount>>("/accounts", { params: { page: -1 } })
        .then((r) => r.data.items.map(toAccount)),
  });
}

/** All accounts grouped by type, matching AccountGroup[] shape. */
export function useAccountGroups() {
  const { data: accounts, ...rest } = useAllAccounts();
  const groups = useMemo(() => {
    if (!accounts) return [];
    const byType: Record<string, Account[]> = {};
    for (const a of accounts) {
      (byType[a.type] ??= []).push(a);
    }
    return TYPE_ORDER
      .filter((t) => byType[t]?.length)
      .map((t): AccountGroup => ({
        label: TYPE_LABELS[t] ?? t,
        type: t as Account["type"],
        accounts: byType[t],
      }));
  }, [accounts]);
  return { data: groups, ...rest };
}

export function useAccounts(filters: AccountFilters = {}) {
  return useQuery({
    queryKey: ["accounts", filters],
    queryFn: () => apiClient.get("/accounts", { params: filters }).then((r) => r.data),
  });
}

export function useAccount(id: number) {
  return useQuery({
    queryKey: ["accounts", id],
    queryFn: () => apiClient.get(`/accounts/${id}`).then((r) => r.data),
    enabled: !!id,
  });
}

export function useCreateAccount() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: Record<string, unknown>) =>
      apiClient.post("/accounts", data).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["accounts"] }),
  });
}

export function useUpdateAccount() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...data }: { id: number } & Record<string, unknown>) =>
      apiClient.put(`/accounts/${id}`, data).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["accounts"] }),
  });
}

export function useDeleteAccount() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => apiClient.delete(`/accounts/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["accounts"] }),
  });
}
