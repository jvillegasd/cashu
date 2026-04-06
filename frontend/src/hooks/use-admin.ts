import { useQueryClient, useQuery, useMutation } from "@tanstack/react-query";
import apiClient from "@/lib/api-client";
import type {
  AdminMetrics,
  AdminPermission,
  AdminRoleWithPermissions,
  AdminUser,
  PaginatedResponse,
  RecentActivity,
  UserGrowthPoint,
} from "@/types";

// ---------------------------------------------------------------------------
// Metrics
// ---------------------------------------------------------------------------

export function useAdminMetrics() {
  return useQuery({
    queryKey: ["admin", "metrics"],
    queryFn: () => apiClient.get<AdminMetrics>("/admin/metrics"),
  });
}

export function useAdminUserGrowth(days = 30) {
  return useQuery({
    queryKey: ["admin", "user-growth", days],
    queryFn: () =>
      apiClient.get<UserGrowthPoint[]>(`/admin/metrics/user-growth?days=${days}`),
  });
}

export function useAdminRecentActivity(limit = 20) {
  return useQuery({
    queryKey: ["admin", "recent-activity", limit],
    queryFn: () =>
      apiClient.get<RecentActivity[]>(
        `/admin/metrics/recent-activity?limit=${limit}`
      ),
  });
}

// ---------------------------------------------------------------------------
// Users
// ---------------------------------------------------------------------------

export function useAdminUsers(params?: { page?: number; page_size?: number }) {
  return useQuery({
    queryKey: ["admin", "users", params],
    queryFn: () =>
      apiClient.get<PaginatedResponse<AdminUser>>("/admin/users", {
        params,
      }),
  });
}

export function useAdminUser(userId: number) {
  return useQuery({
    queryKey: ["admin", "users", userId],
    queryFn: () => apiClient.get<AdminUser>(`/admin/users/${userId}`),
    enabled: !!userId,
  });
}

export function useCreateAdminUser() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: {
      fullname: string;
      email: string;
      password: string;
      role_id: number;
      tenant_id: number;
    }) => apiClient.post<AdminUser>("/admin/users", data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["admin", "users"] }),
  });
}

export function useUpdateAdminUser() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      userId,
      data,
    }: {
      userId: number;
      data: { fullname?: string; email?: string; role_id?: number };
    }) => apiClient.patch<AdminUser>(`/admin/users/${userId}`, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["admin", "users"] }),
  });
}

export function useDeleteAdminUser() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (userId: number) => apiClient.delete(`/admin/users/${userId}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["admin", "users"] }),
  });
}

// ---------------------------------------------------------------------------
// Roles & Permissions
// ---------------------------------------------------------------------------

export function useAdminRoles() {
  return useQuery({
    queryKey: ["admin", "roles"],
    queryFn: () => apiClient.get<AdminRoleWithPermissions[]>("/admin/roles"),
  });
}

export function useAdminPermissions() {
  return useQuery({
    queryKey: ["admin", "permissions"],
    queryFn: () => apiClient.get<AdminPermission[]>("/admin/permissions"),
  });
}

export function useCreateAdminRole() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: {
      name: string;
      detailed_name: string;
      description?: string;
    }) => apiClient.post<AdminRoleWithPermissions>("/admin/roles", data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["admin", "roles"] }),
  });
}

export function useUpdateAdminRole() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      roleId,
      data,
    }: {
      roleId: number;
      data: { detailed_name?: string; description?: string };
    }) => apiClient.patch<AdminRoleWithPermissions>(`/admin/roles/${roleId}`, data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["admin", "roles"] }),
  });
}

export function useDeleteAdminRole() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (roleId: number) => apiClient.delete(`/admin/roles/${roleId}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["admin", "roles"] }),
  });
}

export function useCreateAdminPermission() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: { name: string; description?: string }) =>
      apiClient.post<AdminPermission>("/admin/permissions", data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin", "permissions"] });
      qc.invalidateQueries({ queryKey: ["admin", "roles"] });
    },
  });
}

export function useUpdateAdminPermission() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      permissionId,
      data,
    }: {
      permissionId: number;
      data: { name?: string; description?: string };
    }) =>
      apiClient.patch<AdminPermission>(
        `/admin/permissions/${permissionId}`,
        data
      ),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin", "permissions"] });
      qc.invalidateQueries({ queryKey: ["admin", "roles"] });
    },
  });
}

export function useDeleteAdminPermission() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (permissionId: number) =>
      apiClient.delete(`/admin/permissions/${permissionId}`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["admin", "permissions"] });
      qc.invalidateQueries({ queryKey: ["admin", "roles"] });
    },
  });
}

export function useAssignPermission() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      roleId,
      permissionId,
    }: {
      roleId: number;
      permissionId: number;
    }) =>
      apiClient.post(
        `/admin/roles/${roleId}/permissions/${permissionId}`,
        {}
      ),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["admin", "roles"] }),
  });
}

export function useRevokePermission() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      roleId,
      permissionId,
    }: {
      roleId: number;
      permissionId: number;
    }) => apiClient.delete(`/admin/roles/${roleId}/permissions/${permissionId}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["admin", "roles"] }),
  });
}
