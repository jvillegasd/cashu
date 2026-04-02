import { describe, it, expect, vi, beforeEach } from "vitest";
import { renderHook, waitFor, act } from "@testing-library/react";
import { createWrapper } from "@/test/wrapper";

vi.mock("@/lib/api-client", () => {
  const client = {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    patch: vi.fn(),
    delete: vi.fn(),
    request: vi.fn(),
    raw: vi.fn(),
  };
  return { clientApi: client, default: client };
});

import { clientApi } from "@/lib/api-client";
import {
  useNotifications,
  useUnreadCount,
  useMarkNotificationsRead,
  useMarkAllNotificationsRead,
  useDeleteNotification,
} from "./use-notifications";
import type { ApiNotification, ApiUnreadCount, PaginatedResponse } from "@/types/api";

const mockNotifications: ApiNotification[] = [
  {
    id: 1,
    category: "payment_reminder",
    type: "payment_upcoming",
    title: "Rent due tomorrow",
    message: null,
    icon: "schedule",
    icon_color: "text-primary-container",
    is_read: false,
    reference_type: "recurrent_transaction",
    reference_id: 42,
    created_at: "2026-04-01T08:00:00Z",
  },
  {
    id: 2,
    category: "transaction_event",
    type: "income_received",
    title: "Salary deposited — $5,500.00",
    message: null,
    icon: "check_circle",
    icon_color: "text-on-tertiary-fixed-variant",
    is_read: true,
    reference_type: "transaction",
    reference_id: 10,
    created_at: "2026-03-31T12:00:00Z",
  },
];

const mockPaginatedResponse: PaginatedResponse<ApiNotification> = {
  items: mockNotifications,
  total: 2,
  page: 1,
  page_size: 10,
  total_pages: 1,
  has_next: false,
  has_prev: false,
};

beforeEach(() => {
  vi.clearAllMocks();
});

describe("useNotifications", () => {
  it("transforms API notifications to UI shape", async () => {
    vi.mocked(clientApi.get).mockResolvedValue(mockPaginatedResponse);

    const { result } = renderHook(() => useNotifications(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.data).toBeDefined());

    const items = result.current.data!.items;
    expect(items).toHaveLength(2);
    expect(items[0]).toMatchObject({
      id: 1,
      category: "payment_reminder",
      type: "payment_upcoming",
      title: "Rent due tomorrow",
      icon: "schedule",
      iconColor: "text-primary-container",
      isRead: false,
      referenceType: "recurrent_transaction",
      referenceId: 42,
    });
  });

  it("maps snake_case to camelCase", async () => {
    vi.mocked(clientApi.get).mockResolvedValue(mockPaginatedResponse);

    const { result } = renderHook(() => useNotifications(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.data).toBeDefined());

    const n = result.current.data!.items[1];
    expect(n.iconColor).toBe("text-on-tertiary-fixed-variant");
    expect(n.isRead).toBe(true);
    expect(n.referenceType).toBe("transaction");
    expect(n.referenceId).toBe(10);
    expect(n.createdAt).toBe("2026-03-31T12:00:00Z");
  });

  it("preserves pagination metadata", async () => {
    vi.mocked(clientApi.get).mockResolvedValue(mockPaginatedResponse);

    const { result } = renderHook(() => useNotifications(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.data).toBeDefined());

    expect(result.current.data!.total).toBe(2);
    expect(result.current.data!.has_next).toBe(false);
  });

  it("passes page_size to query", async () => {
    vi.mocked(clientApi.get).mockResolvedValue({ ...mockPaginatedResponse, items: [] });

    renderHook(() => useNotifications(5), { wrapper: createWrapper() });

    await waitFor(() =>
      expect(vi.mocked(clientApi.get)).toHaveBeenCalledWith(
        expect.stringContaining("page_size=5")
      )
    );
  });

  it("handles empty notification list", async () => {
    vi.mocked(clientApi.get).mockResolvedValue({ ...mockPaginatedResponse, items: [], total: 0 });

    const { result } = renderHook(() => useNotifications(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.data).toBeDefined());
    expect(result.current.data!.items).toHaveLength(0);
  });
});

describe("useUnreadCount", () => {
  it("returns unread count", async () => {
    vi.mocked(clientApi.get).mockResolvedValue({ count: 3 });

    const { result } = renderHook(() => useUnreadCount(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.data).toBeDefined());
    expect(result.current.data!.count).toBe(3);
  });

  it("returns zero when no unread", async () => {
    vi.mocked(clientApi.get).mockResolvedValue({ count: 0 });

    const { result } = renderHook(() => useUnreadCount(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.data).toBeDefined());
    expect(result.current.data!.count).toBe(0);
  });
});

describe("useMarkNotificationsRead", () => {
  it("sends PATCH with notification IDs", async () => {
    vi.mocked(clientApi.patch).mockResolvedValue({ updated: 2 });

    const { result } = renderHook(() => useMarkNotificationsRead(), {
      wrapper: createWrapper(),
    });

    await act(() => result.current.mutateAsync([1, 2]));

    expect(vi.mocked(clientApi.patch)).toHaveBeenCalledWith("/notifications/read", {
      ids: [1, 2],
    });
  });
});

describe("useMarkAllNotificationsRead", () => {
  it("sends PATCH to read-all endpoint", async () => {
    vi.mocked(clientApi.patch).mockResolvedValue({ updated: 5 });

    const { result } = renderHook(() => useMarkAllNotificationsRead(), {
      wrapper: createWrapper(),
    });

    await act(() => result.current.mutateAsync());

    expect(vi.mocked(clientApi.patch)).toHaveBeenCalledWith("/notifications/read-all");
  });
});

describe("useDeleteNotification", () => {
  it("sends DELETE with notification ID", async () => {
    vi.mocked(clientApi.delete).mockResolvedValue(undefined);

    const { result } = renderHook(() => useDeleteNotification(), {
      wrapper: createWrapper(),
    });

    await act(() => result.current.mutateAsync(42));

    expect(vi.mocked(clientApi.delete)).toHaveBeenCalledWith("/notifications/42");
  });
});
