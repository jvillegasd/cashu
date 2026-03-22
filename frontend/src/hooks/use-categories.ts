import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import apiClient from "@/lib/api-client";

interface Filters {
  page?: number;
  page_size?: number;
  sort_by?: string;
  sort_order?: string;
  [key: string]: string | number | boolean | undefined;
}

export function useCategories(filters: Filters = {}) {
  return useQuery({
    queryKey: ["categories", filters],
    queryFn: () => apiClient.get("/categories", { params: filters }).then((r) => r.data),
  });
}

export function useCategoryGroups(filters: Filters = {}) {
  return useQuery({
    queryKey: ["category-groups", filters],
    queryFn: () => apiClient.get("/category-groups", { params: filters }).then((r) => r.data),
  });
}

export function useCreateCategory() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: Record<string, unknown>) => apiClient.post("/categories", data).then((r) => r.data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["categories"] });
      qc.invalidateQueries({ queryKey: ["category-groups"] });
    },
  });
}

export function useUpdateCategory() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...data }: { id: number } & Record<string, unknown>) =>
      apiClient.put(`/categories/${id}`, data).then((r) => r.data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["categories"] });
      qc.invalidateQueries({ queryKey: ["category-groups"] });
    },
  });
}

export function useDeleteCategory() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => apiClient.delete(`/categories/${id}`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["categories"] });
      qc.invalidateQueries({ queryKey: ["category-groups"] });
    },
  });
}

export function useCreateCategoryGroup() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: Record<string, unknown>) => apiClient.post("/category-groups", data).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["category-groups"] }),
  });
}

export function useUpdateCategoryGroup() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...data }: { id: number } & Record<string, unknown>) =>
      apiClient.put(`/category-groups/${id}`, data).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["category-groups"] }),
  });
}

export function useDeleteCategoryGroup() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => apiClient.delete(`/category-groups/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["category-groups"] }),
  });
}
