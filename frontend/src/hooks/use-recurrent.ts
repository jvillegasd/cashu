import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import apiClient from "@/lib/api-client";

interface RecurrentFilters {
  page?: number;
  page_size?: number;
  sort_by?: string;
  sort_order?: string;
  [key: string]: string | number | boolean | undefined;
}

export function useRecurrentTransactions(filters: RecurrentFilters = {}) {
  return useQuery({
    queryKey: ["recurrent-transactions", filters],
    queryFn: () => apiClient.get("/recurrent-transactions", { params: filters }).then((r) => r.data),
  });
}

export function useCreateRecurrent() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: Record<string, unknown>) => apiClient.post("/recurrent-transactions", data).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["recurrent-transactions"] }),
  });
}

export function useUpdateRecurrent() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...data }: { id: number } & Record<string, unknown>) =>
      apiClient.put(`/recurrent-transactions/${id}`, data).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["recurrent-transactions"] }),
  });
}

export function useDeleteRecurrent() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => apiClient.delete(`/recurrent-transactions/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["recurrent-transactions"] }),
  });
}
