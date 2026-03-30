"use client";

import { useRef, useState, useCallback } from "react";
import { useTranslation } from "react-i18next";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import { cn } from "@/lib/utils";
import { toast } from "sonner";

interface ImportDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

const ACCEPTED_TYPES = [".csv", ".ofx", ".qfx"];
const MAX_SIZE = 5 * 1024 * 1024; // 5MB

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function ImportDialog({ open, onOpenChange }: ImportDialogProps) {
  const { t } = useTranslation();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  function validateFile(file: File): string | null {
    const ext = "." + file.name.split(".").pop()?.toLowerCase();
    if (!ACCEPTED_TYPES.includes(ext)) {
      return t("transactions.importDialog.unsupportedFormat");
    }
    if (file.size > MAX_SIZE) {
      return t("transactions.importDialog.fileTooLarge");
    }
    return null;
  }

  const handleFile = useCallback((file: File) => {
    const error = validateFile(file);
    if (error) {
      toast.custom(() => (
        <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-error">
          <div className="w-10 h-10 bg-error-container rounded-lg flex items-center justify-center shrink-0">
            <span className="material-symbols-outlined text-on-error-container font-bold">error</span>
          </div>
          <div className="flex flex-col">
            <p className="text-on-surface font-bold text-sm tracking-tight">{t("transactions.importDialog.invalidFile")}</p>
            <p className="text-on-surface-variant text-xs font-medium">{error}</p>
          </div>
        </div>
      ), { position: "bottom-left", duration: 4000 });
      return;
    }
    setSelectedFile(file);
  }, [t]);

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
  }, []);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files[0];
    if (file) handleFile(file);
  }, [handleFile]);

  function handleInputChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (file) handleFile(file);
    e.target.value = "";
  }

  function handleImport() {
    if (!selectedFile) return;
    onOpenChange(false);
    toast.custom(() => (
      <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-[#4edea3]">
        <div className="w-10 h-10 bg-tertiary-fixed rounded-lg flex items-center justify-center shrink-0">
          <span className="material-symbols-outlined text-on-tertiary-fixed font-bold">check</span>
        </div>
        <div className="flex flex-col">
          <p className="text-on-surface font-bold text-sm tracking-tight">{t("transactions.importDialog.importStarted")}</p>
          <p className="text-on-surface-variant text-xs font-medium">{selectedFile.name} ({formatFileSize(selectedFile.size)})</p>
        </div>
      </div>
    ), { position: "bottom-left", duration: 4000 });
    setSelectedFile(null);
  }

  function handleClose() {
    onOpenChange(false);
    setSelectedFile(null);
    setIsDragging(false);
  }

  return (
    <Dialog open={open} onOpenChange={(v) => { if (!v) handleClose(); else onOpenChange(v); }}>
      <DialogContent className="bg-surface-container-lowest rounded-lg max-w-lg p-0 border-none shadow-ambient">
        <DialogHeader className="p-8 pb-4">
          <DialogTitle className="text-2xl font-light tracking-tight text-on-surface">
            {t("transactions.importDialog.title")}
          </DialogTitle>
          <DialogDescription className="text-on-surface-variant text-sm">
            {t("transactions.importDialog.description")}
          </DialogDescription>
        </DialogHeader>

        <div className="px-8 pb-4 space-y-6">
          {/* Hidden file input */}
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv,.ofx,.qfx"
            className="hidden"
            onChange={handleInputChange}
          />

          {/* File Upload Area */}
          {selectedFile ? (
            <div className="bg-surface-container-low rounded-xl p-6 flex items-center gap-4">
              <div className="w-12 h-12 bg-tertiary-fixed/20 rounded-lg flex items-center justify-center shrink-0">
                <span className="material-symbols-outlined text-on-tertiary-fixed-variant">description</span>
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-semibold text-on-surface truncate">{selectedFile.name}</p>
                <p className="text-xs text-on-surface-variant">{formatFileSize(selectedFile.size)}</p>
              </div>
              <button
                onClick={() => setSelectedFile(null)}
                className="p-1.5 rounded-full hover:bg-surface-container-high transition-colors"
              >
                <span className="material-symbols-outlined text-on-surface-variant text-base">close</span>
              </button>
            </div>
          ) : (
            <div
              onClick={() => fileInputRef.current?.click()}
              onDragOver={handleDragOver}
              onDragLeave={handleDragLeave}
              onDrop={handleDrop}
              className={cn(
                "border-2 border-dashed rounded-xl p-10 text-center transition-all cursor-pointer",
                isDragging
                  ? "border-primary-container bg-surface-container-low scale-[1.01]"
                  : "border-outline-variant/30 hover:border-primary-container hover:bg-surface-container-low/50 hover:scale-[1.01] active:scale-[0.99]"
              )}
            >
              <span className="material-symbols-outlined text-4xl text-on-surface-variant mb-3 block">
                cloud_upload
              </span>
              <p className="text-sm font-semibold text-on-surface mb-1">
                {t("transactions.importDialog.dropFile")}
              </p>
              <p className="text-xs text-on-surface-variant">
                {t("transactions.importDialog.supportedFormats")}
              </p>
            </div>
          )}

          {/* Format Info */}
          <div className="bg-surface-container-low rounded-xl p-4 space-y-3">
            <p className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">
              {t("transactions.importDialog.expectedFormat")}
            </p>
            <div className="text-xs text-on-surface-variant font-mono bg-surface-container rounded-lg p-3">
              {t("transactions.importDialog.formatExample")}
            </div>
          </div>

          {/* Account Selector */}
          <div className="space-y-2">
            <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">
              {t("transactions.importDialog.defaultAccount")}
            </label>
            <select className="w-full bg-surface-container-low border-none rounded-lg p-4 text-on-surface focus:ring-2 focus:ring-primary-container/10 appearance-none outline-none">
              <option>Main Checking</option>
              <option>Savings Account</option>
              <option>Visa ****4242</option>
            </select>
          </div>
        </div>

        {/* Footer */}
        <div className="p-8 pt-4 border-t border-outline-variant/10 flex gap-3">
          <button
            onClick={handleClose}
            className="flex-1 py-3 bg-secondary-container text-on-secondary-container font-medium rounded-lg hover:opacity-80 active:scale-[0.98] transition-all"
          >
            {t("common.cancel")}
          </button>
          <button
            onClick={handleImport}
            disabled={!selectedFile}
            className={cn(
              "flex-1 py-3 font-medium rounded-lg active:scale-[0.98] transition-all flex items-center justify-center gap-2",
              selectedFile
                ? "bg-primary-container text-on-primary hover:opacity-90 hover:shadow-lg"
                : "bg-surface-dim text-on-surface-variant/40 cursor-not-allowed"
            )}
          >
            <span className="material-symbols-outlined text-sm">upload</span>
            {t("transactions.importDialog.importButton")}
          </button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
