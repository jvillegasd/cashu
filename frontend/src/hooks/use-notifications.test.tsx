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
  useMarkAllNotificationsRead,
  useDeleteNotification,
  useDeleteAllNotifications,
} from "./use-notifications";
import type { ApiNotification, PaginatedResponse } from "@/types/api";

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
  page_size: 5,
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

    const items = result.current.data!.pages[0].items;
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

    const n = result.current.data!.pages[0].items[1];
    expect(n.iconColor).toBe("text-on-tertiary-fixed-variant");
    expect(n.isRead).toBe(true);
    expect(n.referenceType).toBe("transaction");
    expect(n.referenceId).toBe(10);
    expect(n.createdAt).toBe("2026-03-31T12:00:00Z");
  });

  it("reports hasNextPage when has_next is true", async () => {
    vi.mocked(clientApi.get).mockResolvedValue({ ...mockPaginatedResponse, has_next: true });

    const { result } = renderHook(() => useNotifications(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.data).toBeDefined());
    expect(result.current.hasNextPage).toBe(true);
  });

  it("reports no next page when has_next is false", async () => {
    vi.mocked(clientApi.get).mockResolvedValue(mockPaginatedResponse);

    const { result } = renderHook(() => useNotifications(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.data).toBeDefined());
    expect(result.current.hasNextPage).toBe(false);
  });

  it("handles empty notification list", async () => {
    vi.mocked(clientApi.get).mockResolvedValue({ ...mockPaginatedResponse, items: [], total: 0 });

    const { result } = renderHook(() => useNotifications(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.data).toBeDefined());
    expect(result.current.data!.pages[0].items).toHaveLength(0);
  });

  it("fetches next page", async () => {
    const page1 = { ...mockPaginatedResponse, has_next: true, page: 1 };
    const page2 = {
      ...mockPaginatedResponse,
      items: [{ ...mockNotifications[0], id: 3, title: "Page 2 item" }],
      page: 2,
      has_next: false,
    };
    vi.mocked(clientApi.get)
      .mockResolvedValueOnce(page1)
      .mockResolvedValueOnce(page2);

    const { result } = renderHook(() => useNotifications(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.data).toBeDefined());
    expect(result.current.data!.pages).toHaveLength(1);

    await act(() => result.current.fetchNextPage());

    await waitFor(() => expect(result.current.data!.pages).toHaveLength(2));
    expect(result.current.data!.pages[1].items[0].title).toBe("Page 2 item");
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

describe("useMarkAllNotificationsRead", () => {
  it("sends PATCH to read endpoint", async () => {
    vi.mocked(clientApi.patch).mockResolvedValue({ updated: 5 });

    const { result } = renderHook(() => useMarkAllNotificationsRead(), {
      wrapper: createWrapper(),
    });

    await act(() => result.current.mutateAsync());

    expect(vi.mocked(clientApi.patch)).toHaveBeenCalledWith("/notifications/read");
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

describe("useDeleteAllNotifications", () => {
  it("sends DELETE to notifications endpoint", async () => {
    vi.mocked(clientApi.delete).mockResolvedValue({ deleted: 5 });

    const { result } = renderHook(() => useDeleteAllNotifications(), {
      wrapper: createWrapper(),
    });

    await act(() => result.current.mutateAsync());

    expect(vi.mocked(clientApi.delete)).toHaveBeenCalledWith("/notifications");
  });
});
