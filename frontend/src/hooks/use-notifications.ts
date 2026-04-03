import { useQuery, useInfiniteQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { clientApi } from "@/lib/api-client";
import type { ApiNotification, ApiUnreadCount, PaginatedResponse } from "@/types/api";
import type { Notification } from "@/types";

function toNotification(n: ApiNotification): Notification {
  return {
    id: n.id,
    category: n.category,
    type: n.type,
    title: n.title,
    message: n.message,
    icon: n.icon,
    iconColor: n.icon_color,
    isRead: n.is_read,
    referenceType: n.reference_type,
    referenceId: n.reference_id,
    createdAt: n.created_at,
  };
}

const NOTIFICATIONS_PAGE_SIZE = 5;

export function useNotifications() {
  return useInfiniteQuery({
    queryKey: ["notifications"],
    queryFn: async ({ pageParam = 1 }) => {
      const data = await clientApi.get<PaginatedResponse<ApiNotification>>(
        `/notifications?page=${pageParam}&page_size=${NOTIFICATIONS_PAGE_SIZE}&sort_by=created_at&sort_order=desc`
      );
      return {
        ...data,
        items: data.items.map(toNotification),
      };
    },
    initialPageParam: 1,
    getNextPageParam: (lastPage) =>
      lastPage.has_next ? lastPage.page + 1 : undefined,
  });
}

export function useUnreadCount() {
  return useQuery({
    queryKey: ["notifications", "unread-count"],
    queryFn: () => clientApi.get<ApiUnreadCount>("/notifications/unread-count"),
    refetchInterval: 60_000,
  });
}

export function useMarkAllNotificationsRead() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => clientApi.patch("/notifications/read"),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["notifications"] });
    },
  });
}

export function useDeleteNotification() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => clientApi.delete(`/notifications/${id}`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["notifications"] });
    },
  });
}

export function useDeleteAllNotifications() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => clientApi.delete("/notifications"),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["notifications"] });
    },
  });
}
