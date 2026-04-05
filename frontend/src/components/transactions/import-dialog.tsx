"use client";

import { useRef, useState } from "react";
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
import { useAllAccounts } from "@/hooks/use-accounts";
import { useImportTransactions } from "@/hooks/use-transactions";

interface ImportDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

const ACCEPTED_TYPES = [".csv"];
// Intentionally stricter than backend (10MB) for faster client-side feedback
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
  const [accountId, setAccountId] = useState<number | "">("");
  const [showSettings, setShowSettings] = useState(false);
  const [delimiter, setDelimiter] = useState(",");
  const [currencyOverride, setCurrencyOverride] = useState("");
  const [encoding, setEncoding] = useState("utf-8");

  const { data: accounts } = useAllAccounts();
  const importMutation = useImportTransactions();

  const activeAccounts = accounts?.filter((a) => a.status === "active") ?? [];

  function handleFile(file: File) {
    const ext = "." + file.name.split(".").pop()?.toLowerCase();
    let error: string | null = null;
    if (!ACCEPTED_TYPES.includes(ext)) {
      error = t("transactions.importDialog.unsupportedFormat", { formats: ".csv" });
    } else if (file.size > MAX_SIZE) {
      error = t("transactions.importDialog.fileTooLarge", { size: formatFileSize(file.size) });
    }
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
  }

  function handleDragOver(e: React.DragEvent) {
    e.preventDefault();
    setIsDragging(true);
  }

  function handleDragLeave(e: React.DragEvent) {
    e.preventDefault();
    setIsDragging(false);
  }

  function handleDrop(e: React.DragEvent) {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files[0];
    if (file) handleFile(file);
  }

  function handleInputChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (file) handleFile(file);
    e.target.value = "";
  }

  async function handleImport() {
    if (!selectedFile || !accountId) return;

    const formData = new FormData();
    formData.append("file", selectedFile);
    formData.append("account_id", String(accountId));
    formData.append("delimiter", delimiter);
    if (currencyOverride.trim()) {
      formData.append("currency_override", currencyOverride.trim().toUpperCase());
    }
    formData.append("encoding", encoding);

    try {
      const result = await importMutation.mutateAsync(formData);
      onOpenChange(false);
      const skippedMsg = result.skipped > 0
        ? ` — ${t("transactions.importDialog.skippedCount", { skipped: result.skipped })}`
        : "";
      toast.custom(() => (
        <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-[#4edea3]">
          <div className="w-10 h-10 bg-tertiary-fixed rounded-lg flex items-center justify-center shrink-0">
            <span className="material-symbols-outlined text-on-tertiary-fixed font-bold">check</span>
          </div>
          <div className="flex flex-col">
            <p className="text-on-surface font-bold text-sm tracking-tight">{t("transactions.importDialog.importSuccess")}</p>
            <p className="text-on-surface-variant text-xs font-medium">
              {t("transactions.importDialog.importedCount", { count: result.imported })}{skippedMsg}
            </p>
          </div>
        </div>
      ), { position: "bottom-left", duration: 4000 });
      resetState();
    } catch (err) {
      const detail = (err as { body?: { detail?: string } })?.body?.detail ?? t("transactions.importDialog.importFailed");
      toast.custom(() => (
        <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-error">
          <div className="w-10 h-10 bg-error-container rounded-lg flex items-center justify-center shrink-0">
            <span className="material-symbols-outlined text-on-error-container font-bold">error</span>
          </div>
          <div className="flex flex-col">
            <p className="text-on-surface font-bold text-sm tracking-tight">{t("transactions.importDialog.importFailed")}</p>
            <p className="text-on-surface-variant text-xs font-medium">{detail}</p>
          </div>
        </div>
      ), { position: "bottom-left", duration: 4000 });
    }
  }

  function resetState() {
    setSelectedFile(null);
    setIsDragging(false);
    setAccountId("");
    setShowSettings(false);
    setDelimiter(",");
    setCurrencyOverride("");
    setEncoding("utf-8");
  }

  function handleClose() {
    onOpenChange(false);
    resetState();
  }

  const canImport = !!selectedFile && !!accountId && !importMutation.isPending;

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
            accept=".csv"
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
            <select
              value={accountId}
              onChange={(e) => setAccountId(e.target.value ? Number(e.target.value) : "")}
              className="w-full bg-surface-container-low border-none rounded-lg p-4 text-on-surface focus:ring-2 focus:ring-primary-container/10 appearance-none outline-none"
            >
              <option value="">{t("transactions.importDialog.accountRequired")}</option>
              {activeAccounts.map((a) => (
                <option key={a.id} value={a.id}>{a.name}</option>
              ))}
            </select>
          </div>

          {/* Advanced Settings Toggle */}
          <button
            type="button"
            onClick={() => setShowSettings(!showSettings)}
            className="flex items-center gap-1.5 text-xs font-semibold text-on-surface-variant hover:text-on-surface transition-colors"
          >
            <span className="material-symbols-outlined text-sm">
              {showSettings ? "expand_less" : "expand_more"}
            </span>
            {t("transactions.importDialog.advancedSettings")}
          </button>

          {/* Advanced Settings */}
          {showSettings && (
            <div className="space-y-4 bg-surface-container-low rounded-xl p-4">
              {/* Delimiter */}
              <div className="space-y-1.5">
                <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">
                  {t("transactions.importDialog.delimiter")}
                </label>
                <select
                  value={delimiter}
                  onChange={(e) => setDelimiter(e.target.value)}
                  className="w-full bg-surface-container-lowest border-none rounded-lg p-3 text-sm text-on-surface focus:ring-2 focus:ring-primary-container/10 appearance-none outline-none"
                >
                  <option value=",">{t("transactions.importDialog.delimiterComma")}</option>
                  <option value=";">{t("transactions.importDialog.delimiterSemicolon")}</option>
                  <option value="&#9;">{t("transactions.importDialog.delimiterTab")}</option>
                  <option value="|">{t("transactions.importDialog.delimiterPipe")}</option>
                </select>
              </div>

              {/* Currency Override */}
              <div className="space-y-1.5">
                <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">
                  {t("transactions.importDialog.currencyOverride")}
                </label>
                <input
                  type="text"
                  value={currencyOverride}
                  onChange={(e) => setCurrencyOverride(e.target.value.slice(0, 3))}
                  placeholder={t("transactions.importDialog.currencyOverridePlaceholder")}
                  className="w-full bg-surface-container-lowest border-none rounded-lg p-3 text-sm text-on-surface placeholder:text-on-surface-variant/50 focus:ring-2 focus:ring-primary-container/10 outline-none"
                />
                <p className="text-[10px] text-on-surface-variant">
                  {t("transactions.importDialog.currencyOverrideHelp")}
                </p>
              </div>

              {/* Encoding */}
              <div className="space-y-1.5">
                <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">
                  {t("transactions.importDialog.encoding")}
                </label>
                <select
                  value={encoding}
                  onChange={(e) => setEncoding(e.target.value)}
                  className="w-full bg-surface-container-lowest border-none rounded-lg p-3 text-sm text-on-surface focus:ring-2 focus:ring-primary-container/10 appearance-none outline-none"
                >
                  <option value="utf-8">UTF-8</option>
                  <option value="latin-1">Latin-1 (ISO-8859-1)</option>
                  <option value="cp1252">Windows-1252</option>
                </select>
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="p-8 pt-4 border-t border-outline-variant/10 flex gap-3">
          <button
            onClick={handleClose}
            disabled={importMutation.isPending}
            className="flex-1 py-3 bg-secondary-container text-on-secondary-container font-medium rounded-lg hover:opacity-80 active:scale-[0.98] transition-all"
          >
            {t("common.cancel")}
          </button>
          <button
            onClick={handleImport}
            disabled={!canImport}
            className={cn(
              "flex-1 py-3 font-medium rounded-lg active:scale-[0.98] transition-all flex items-center justify-center gap-2",
              canImport
                ? "bg-primary-container text-on-primary hover:opacity-90 hover:shadow-lg"
                : "bg-surface-dim text-on-surface-variant/40 cursor-not-allowed"
            )}
          >
            {importMutation.isPending ? (
              <span className="material-symbols-outlined text-sm animate-spin">progress_activity</span>
            ) : (
              <span className="material-symbols-outlined text-sm">upload</span>
            )}
            {importMutation.isPending
              ? t("transactions.importDialog.importing")
              : t("transactions.importDialog.importButton")}
          </button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
