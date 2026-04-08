import { beforeEach, describe, expect, it, vi } from "vitest";
import { renderHook, waitFor } from "@testing-library/react";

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
  return {
    default: client,
    ApiError: class extends Error {
      constructor(
        public status: number,
        public statusText: string,
        public body?: unknown,
      ) {
        super(`${status} ${statusText}`);
      }
    },
  };
});

import apiClient from "@/lib/api-client";
import { useTransactionAttachments } from "./use-transaction-attachments";

const MOCK_ROWS = [
  {
    id: 1,
    transaction_id: 10,
    file_name: "receipt.pdf",
    file_size: 2048,
    mime_type: "application/pdf",
    scan_status: "clean",
    scan_details: null,
    scan_completed_at: "2026-04-07T00:00:05+00:00",
    uploaded_by_user_id: 7,
    created_at: "2026-04-07T00:00:00+00:00",
    updated_at: null,
  },
  {
    id: 2,
    transaction_id: 10,
    file_name: "malware.exe",
    file_size: 999,
    mime_type: "application/octet-stream",
    scan_status: "infected",
    scan_details: "Eicar-Test",
    scan_completed_at: "2026-04-07T00:00:05+00:00",
    uploaded_by_user_id: 7,
    created_at: "2026-04-07T00:00:00+00:00",
    updated_at: null,
  },
];

beforeEach(() => {
  vi.clearAllMocks();
  vi.mocked(apiClient.get).mockImplementation((url: string) => {
    if (url === "/transactions/10/attachments") {
      return Promise.resolve(MOCK_ROWS);
    }
    return Promise.reject(new Error(`Unexpected URL: ${url}`));
  });
});

describe("useTransactionAttachments", () => {
  it("maps snake_case API rows to camelCase domain objects", async () => {
    const { result } = renderHook(() => useTransactionAttachments(10), {
      wrapper: createWrapper(),
    });

    await waitFor(() =>
      expect(result.current.data && result.current.data.length).toBeGreaterThan(0),
    );

    const [clean, infected] = result.current.data!;
    expect(clean.fileName).toBe("receipt.pdf");
    expect(clean.transactionId).toBe(10);
    expect(clean.scanStatus).toBe("clean");
    expect(clean.uploadedByUserId).toBe(7);

    expect(infected.scanStatus).toBe("infected");
    expect(infected.scanDetails).toBe("Eicar-Test");
  });

  it("is disabled when transactionId is null", () => {
    const { result } = renderHook(() => useTransactionAttachments(null), {
      wrapper: createWrapper(),
    });

    expect(result.current.status).toBe("pending");
    expect(result.current.fetchStatus).toBe("idle");
    expect(apiClient.get).not.toHaveBeenCalled();
  });
});
