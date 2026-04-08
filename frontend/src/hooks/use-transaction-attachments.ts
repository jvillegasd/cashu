import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import apiClient, { ApiError } from "@/lib/api-client";
import type { AttachmentScanStatus, TransactionAttachment } from "@/types";

interface ApiTransactionAttachment {
  id: number;
  transaction_id: number;
  file_name: string;
  file_size: number;
  mime_type: string;
  scan_status: AttachmentScanStatus;
  scan_details: string | null;
  scan_completed_at: string | null;
  uploaded_by_user_id: number;
  created_at: string;
  updated_at: string | null;
}

interface ApiPresignedDownload {
  url: string;
  expires_at: string;
}

function mapAttachment(row: ApiTransactionAttachment): TransactionAttachment {
  return {
    id: row.id,
    transactionId: row.transaction_id,
    fileName: row.file_name,
    fileSize: row.file_size,
    mimeType: row.mime_type,
    scanStatus: row.scan_status,
    scanDetails: row.scan_details,
    scanCompletedAt: row.scan_completed_at,
    uploadedByUserId: row.uploaded_by_user_id,
    createdAt: row.created_at,
  };
}

/**
 * Live list of attachments for a transaction.
 *
 * Refetches every 4 seconds while any row is still in ``pending`` or
 * ``scanning`` so the UI reflects the scan verdict without a manual reload.
 * Once all rows settle (``clean`` / ``infected`` / ``error``) polling stops.
 */
export function useTransactionAttachments(transactionId: number | null) {
  return useQuery<TransactionAttachment[]>({
    queryKey: ["transaction-attachments", transactionId],
    enabled: transactionId != null,
    refetchInterval: (query) => {
      const data = query.state.data;
      if (!data) return false;
      const hasInFlight = data.some(
        (row) => row.scanStatus === "pending" || row.scanStatus === "scanning",
      );
      return hasInFlight ? 4000 : false;
    },
    queryFn: async () => {
      const rows = await apiClient.get<ApiTransactionAttachment[]>(
        `/transactions/${transactionId}/attachments`,
      );
      return rows.map(mapAttachment);
    },
  });
}

/**
 * Upload a single file as a new attachment.
 *
 * Uses a raw ``fetch`` for the multipart body — this mirrors how
 * ``useImportTransactions`` already posts FormData (see use-transactions.ts).
 * The TanStack Query cache is invalidated on success so the attachment list
 * immediately includes the new pending row.
 */
export function useUploadAttachment() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async ({
      transactionId,
      file,
    }: {
      transactionId: number;
      file: File;
    }): Promise<TransactionAttachment> => {
      const formData = new FormData();
      formData.append("file", file);

      const response = await fetch(
        `/api/transactions/${transactionId}/attachments`,
        {
          method: "POST",
          body: formData,
        },
      );
      if (!response.ok) {
        let body: unknown;
        try {
          body = await response.json();
        } catch {
          body = await response.text().catch(() => undefined);
        }
        throw new ApiError(response.status, response.statusText, body);
      }

      const payload: ApiTransactionAttachment = await response.json();
      return mapAttachment(payload);
    },
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({
        queryKey: ["transaction-attachments", variables.transactionId],
      });
      qc.invalidateQueries({ queryKey: ["transactions"] });
    },
  });
}

export function useDeleteAttachment() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async ({
      transactionId,
      attachmentId,
    }: {
      transactionId: number;
      attachmentId: number;
    }) => {
      await apiClient.delete(
        `/transactions/${transactionId}/attachments/${attachmentId}`,
      );
    },
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({
        queryKey: ["transaction-attachments", variables.transactionId],
      });
      qc.invalidateQueries({ queryKey: ["transactions"] });
    },
  });
}

/**
 * Open a presigned download URL for the given attachment in a new tab.
 *
 * Returns a mutation rather than a query so the URL is only minted on
 * explicit user action (avoiding wasted R2 presign round-trips on hover).
 */
export function useDownloadAttachment() {
  return useMutation({
    mutationFn: async ({
      transactionId,
      attachmentId,
    }: {
      transactionId: number;
      attachmentId: number;
    }): Promise<string> => {
      const payload = await apiClient.get<ApiPresignedDownload>(
        `/transactions/${transactionId}/attachments/${attachmentId}/download`,
      );
      if (typeof window !== "undefined") {
        window.open(payload.url, "_blank", "noopener,noreferrer");
      }
      return payload.url;
    },
  });
}
