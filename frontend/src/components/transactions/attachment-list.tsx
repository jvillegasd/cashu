"use client";

import { useTranslation } from "react-i18next";

import { cn } from "@/lib/utils";
import type { TransactionAttachment } from "@/types";

interface AttachmentListProps {
  attachments: TransactionAttachment[];
  onDownload?: (attachment: TransactionAttachment) => void;
  onDelete?: (attachment: TransactionAttachment) => void;
  deletingId?: number | null;
  downloadingId?: number | null;
  disabled?: boolean;
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function iconForMime(mime: string): string {
  if (mime.startsWith("image/")) return "image";
  if (mime === "application/pdf") return "picture_as_pdf";
  if (mime === "application/zip" || mime === "application/x-zip-compressed")
    return "folder_zip";
  if (mime.startsWith("text/")) return "description";
  return "attach_file";
}

function StatusBadge({ attachment }: { attachment: TransactionAttachment }) {
  const { t } = useTranslation();

  if (attachment.scanStatus === "clean") {
    return (
      <span className="inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-widest bg-tertiary-fixed/20 text-on-tertiary-fixed-variant rounded px-2 py-0.5">
        <span className="material-symbols-outlined text-sm leading-none">check</span>
        {t("transactions.attachments.status.clean")}
      </span>
    );
  }
  if (attachment.scanStatus === "infected") {
    return (
      <span
        className="inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-widest bg-error-container text-on-error-container rounded px-2 py-0.5"
        title={attachment.scanDetails ?? undefined}
      >
        <span className="material-symbols-outlined text-sm leading-none">
          dangerous
        </span>
        {t("transactions.attachments.status.infected")}
      </span>
    );
  }
  if (attachment.scanStatus === "error") {
    return (
      <span className="inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-widest bg-surface-container-high text-on-surface-variant rounded px-2 py-0.5">
        <span className="material-symbols-outlined text-sm leading-none">
          warning
        </span>
        {t("transactions.attachments.status.error")}
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-widest bg-surface-container-high text-on-surface-variant rounded px-2 py-0.5">
      <span className="material-symbols-outlined text-sm leading-none animate-spin">
        progress_activity
      </span>
      {t(
        attachment.scanStatus === "scanning"
          ? "transactions.attachments.status.scanning"
          : "transactions.attachments.status.pending",
      )}
    </span>
  );
}

export function AttachmentList({
  attachments,
  onDownload,
  onDelete,
  deletingId,
  downloadingId,
  disabled = false,
}: AttachmentListProps) {
  const { t } = useTranslation();

  if (attachments.length === 0) {
    return (
      <p className="text-xs text-on-surface-variant italic">
        {t("transactions.attachments.empty")}
      </p>
    );
  }

  return (
    <ul className="flex flex-col gap-2">
      {attachments.map((attachment) => {
        const canDownload = attachment.scanStatus === "clean" && !!onDownload;
        const isDownloading = downloadingId === attachment.id;
        const isDeleting = deletingId === attachment.id;
        return (
          <li
            key={attachment.id}
            className="flex items-center gap-3 bg-surface-container-low rounded-xl p-3"
          >
            <div
              className={cn(
                "w-10 h-10 rounded-lg flex items-center justify-center shrink-0",
                attachment.scanStatus === "infected"
                  ? "bg-error-container/40"
                  : "bg-surface-container-lowest",
              )}
            >
              <span
                className={cn(
                  "material-symbols-outlined",
                  attachment.scanStatus === "infected"
                    ? "text-on-error-container"
                    : "text-on-surface-variant",
                )}
              >
                {iconForMime(attachment.mimeType)}
              </span>
            </div>
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2">
                <p className="text-sm font-semibold text-on-surface truncate">
                  {attachment.fileName}
                </p>
                <StatusBadge attachment={attachment} />
              </div>
              <p className="text-xs text-on-surface-variant">
                {formatBytes(attachment.fileSize)}
              </p>
            </div>
            {canDownload && (
              <button
                type="button"
                onClick={() => onDownload?.(attachment)}
                disabled={disabled || isDownloading}
                className="p-1.5 rounded-full hover:bg-surface-container-high transition-colors disabled:opacity-50"
                aria-label={t("transactions.attachments.download")}
              >
                <span className="material-symbols-outlined text-on-surface-variant text-base">
                  {isDownloading ? "progress_activity" : "download"}
                </span>
              </button>
            )}
            {onDelete && (
              <button
                type="button"
                onClick={() => onDelete(attachment)}
                disabled={disabled || isDeleting}
                className="p-1.5 rounded-full hover:bg-error-container/30 hover:text-error transition-colors disabled:opacity-50"
                aria-label={t("transactions.attachments.delete")}
              >
                <span className="material-symbols-outlined text-on-surface-variant text-base">
                  {isDeleting ? "progress_activity" : "close"}
                </span>
              </button>
            )}
          </li>
        );
      })}
    </ul>
  );
}
