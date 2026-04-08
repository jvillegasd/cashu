"use client";

import { useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { toast } from "sonner";

import { cn } from "@/lib/utils";

interface AttachmentUploaderProps {
  onFilesSelected: (files: File[]) => void;
  /** Max size in bytes enforced on the client before touching the network. */
  maxSizeBytes?: number;
  /** Remaining slots — when 0, the uploader reports "limit reached". */
  remainingSlots?: number;
  disabled?: boolean;
}

// Keep in lockstep with backend ALLOWED_MIME_TYPES in src/attachment/constants.py
const ACCEPTED_MIME_TYPES = [
  "text/plain",
  "text/csv",
  "text/markdown",
  "image/jpeg",
  "image/png",
  "image/gif",
  "image/webp",
  "application/pdf",
  "application/zip",
  // Browsers sometimes report the legacy x-zip-compressed MIME for .zip
  // uploads — accept both so drag-and-drop from older clients still works.
  "application/x-zip-compressed",
];
const ACCEPTED_EXTENSIONS = [
  ".txt",
  ".csv",
  ".md",
  ".jpg",
  ".jpeg",
  ".png",
  ".gif",
  ".webp",
  ".pdf",
  ".zip",
];
const DEFAULT_MAX_SIZE = 10 * 1024 * 1024; // 10 MB — matches backend default

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function isAcceptedFile(file: File): boolean {
  if (ACCEPTED_MIME_TYPES.includes(file.type)) return true;
  const lower = file.name.toLowerCase();
  return ACCEPTED_EXTENSIONS.some((ext) => lower.endsWith(ext));
}

function showErrorToast(title: string, detail: string) {
  toast.custom(
    () => (
      <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-error">
        <div className="w-10 h-10 bg-error-container rounded-lg flex items-center justify-center shrink-0">
          <span className="material-symbols-outlined text-on-error-container font-bold">
            error
          </span>
        </div>
        <div className="flex flex-col">
          <p className="text-on-surface font-bold text-sm tracking-tight">{title}</p>
          <p className="text-on-surface-variant text-xs font-medium">{detail}</p>
        </div>
      </div>
    ),
    { position: "bottom-left", duration: 4000 },
  );
}

export function AttachmentUploader({
  onFilesSelected,
  maxSizeBytes = DEFAULT_MAX_SIZE,
  remainingSlots,
  disabled = false,
}: AttachmentUploaderProps) {
  const { t } = useTranslation();
  const inputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);

  const isFull = remainingSlots != null && remainingSlots <= 0;
  const isInteractive = !disabled && !isFull;

  function validateAndForward(files: FileList | File[]) {
    const rawFiles = Array.from(files);
    if (rawFiles.length === 0) return;

    if (remainingSlots != null && rawFiles.length > remainingSlots) {
      showErrorToast(
        t("transactions.attachments.limitReachedTitle"),
        t("transactions.attachments.limitReachedDetail", {
          remaining: remainingSlots,
        }),
      );
      return;
    }

    const accepted: File[] = [];
    for (const file of rawFiles) {
      if (!isAcceptedFile(file)) {
        showErrorToast(
          t("transactions.attachments.typeNotAllowedTitle"),
          t("transactions.attachments.typeNotAllowedDetail", {
            name: file.name,
          }),
        );
        continue;
      }
      if (file.size > maxSizeBytes) {
        showErrorToast(
          t("transactions.attachments.sizeExceededTitle"),
          t("transactions.attachments.sizeExceededDetail", {
            name: file.name,
            size: formatBytes(file.size),
            max: formatBytes(maxSizeBytes),
          }),
        );
        continue;
      }
      accepted.push(file);
    }

    if (accepted.length > 0) {
      onFilesSelected(accepted);
    }
  }

  function handleDragOver(event: React.DragEvent) {
    if (!isInteractive) return;
    event.preventDefault();
    setIsDragging(true);
  }

  function handleDragLeave(event: React.DragEvent) {
    event.preventDefault();
    setIsDragging(false);
  }

  function handleDrop(event: React.DragEvent) {
    if (!isInteractive) return;
    event.preventDefault();
    setIsDragging(false);
    if (event.dataTransfer.files.length > 0) {
      validateAndForward(event.dataTransfer.files);
    }
  }

  function handleInputChange(event: React.ChangeEvent<HTMLInputElement>) {
    if (event.target.files) {
      validateAndForward(event.target.files);
    }
    event.target.value = "";
  }

  return (
    <div>
      <input
        ref={inputRef}
        type="file"
        multiple
        accept={ACCEPTED_EXTENSIONS.join(",")}
        className="hidden"
        onChange={handleInputChange}
        disabled={!isInteractive}
      />
      <div
        onClick={() => {
          if (isInteractive) inputRef.current?.click();
        }}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        aria-disabled={!isInteractive}
        className={cn(
          "border-2 border-dashed rounded-xl p-6 text-center transition-all",
          isInteractive ? "cursor-pointer" : "cursor-not-allowed opacity-60",
          isDragging
            ? "border-primary-container bg-surface-container-low scale-[1.01]"
            : "border-outline-variant/30 hover:border-primary-container hover:bg-surface-container-low/50",
        )}
      >
        <span className="material-symbols-outlined text-3xl text-on-surface-variant mb-2 block">
          attach_file
        </span>
        <p className="text-sm font-semibold text-on-surface">
          {isFull
            ? t("transactions.attachments.limitReachedHint")
            : t("transactions.attachments.dropHint")}
        </p>
        <p className="text-xs text-on-surface-variant mt-1">
          {t("transactions.attachments.supportedFormats", {
            size: formatBytes(maxSizeBytes),
          })}
        </p>
      </div>
    </div>
  );
}
