"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import { subDays, format } from "date-fns";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import { cn } from "@/lib/utils";
import { clientApi } from "@/lib/api-client";
import { toast } from "sonner";
import type { PaginatedResponse, ApiTransaction } from "@/types/api";

type DateRange = "last90" | "all";

interface ExportDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  filters?: Record<string, string | number | boolean | undefined>;
}

function transactionsToCsv(items: ApiTransaction[]): string {
  const headers = ["date", "payee", "amount", "currency", "category", "account", "notes"];
  const rows = items.map((tx) => [
    tx.date,
    `"${(tx.payee ?? "").replace(/"/g, '""')}"`,
    tx.amount,
    tx.currency,
    `"${(tx.category?.name ?? "").replace(/"/g, '""')}"`,
    `"${(tx.account?.name ?? "").replace(/"/g, '""')}"`,
    `"${(tx.notes ?? "").replace(/"/g, '""')}"`,
  ]);
  return [headers.join(","), ...rows.map((r) => r.join(","))].join("\n");
}

function downloadFile(content: string, filename: string, mime: string) {
  const blob = new Blob([content], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export function ExportDialog({ open, onOpenChange, filters = {} }: ExportDialogProps) {
  const { t } = useTranslation();
  const [selectedFormat, setSelectedFormat] = useState("csv");
  const [dateRange, setDateRange] = useState<DateRange>("last90");
  const [downloading, setDownloading] = useState(false);

  const formats = [
    { id: "csv", label: t("transactions.exportDialog.csvLabel"), description: t("transactions.exportDialog.csvDescription") },
    { id: "ofx", label: t("transactions.exportDialog.ofxLabel"), description: t("transactions.exportDialog.ofxDescription") },
    { id: "pdf", label: t("transactions.exportDialog.pdfLabel"), description: t("transactions.exportDialog.pdfDescription") },
  ];

  const dateRangeOptions = [
    { id: "last90" as DateRange, label: t("transactions.exportDialog.last90Days") },
    { id: "all" as DateRange, label: t("transactions.exportDialog.allData") },
  ];

  const hasActiveFilters = Object.keys(filters).length > 0;

  async function handleDownload() {
    setDownloading(true);
    try {
      const params: Record<string, string | number | boolean | undefined> = {
        ...filters,
        sort_by: "date",
        sort_order: "desc",
        page: -1,
      };

      if (dateRange === "last90") {
        const since = format(subDays(new Date(), 90), "yyyy-MM-dd");
        params["date[ge]"] = since;
      }

      const data = await clientApi.get<PaginatedResponse<ApiTransaction>>("/transactions", { params });

      if (!data.items.length) {
        toast.error(t("transactions.exportDialog.noTransactions"));
        return;
      }

      const csv = transactionsToCsv(data.items);
      const dateSuffix = format(new Date(), "yyyy-MM-dd");
      downloadFile(csv, `transactions-${dateSuffix}.csv`, "text/csv");

      toast.success(t("transactions.exportDialog.exported"), {
        description: t("transactions.exportDialog.exportedMessage", {
          count: data.items.length,
          format: selectedFormat.toUpperCase(),
        }),
      });
      onOpenChange(false);
    } catch {
      toast.error(t("common.error"));
    } finally {
      setDownloading(false);
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="bg-surface-container-lowest rounded-lg max-w-md p-0 border-none shadow-ambient">
        <DialogHeader className="p-8 pb-4">
          <DialogTitle className="text-2xl font-light tracking-tight text-on-surface">
            {t("transactions.exportDialog.title")}
          </DialogTitle>
          <DialogDescription className="text-on-surface-variant text-sm">
            {t("transactions.exportDialog.description")}
          </DialogDescription>
        </DialogHeader>

        <div className="px-8 pb-4 space-y-6">
          {/* Date Range */}
          <div className="space-y-2">
            <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">
              {t("transactions.exportDialog.dateRange")}
            </label>
            <div className="grid grid-cols-2 gap-2">
              {dateRangeOptions.map((opt) => (
                <button
                  key={opt.id}
                  onClick={() => setDateRange(opt.id)}
                  className={cn(
                    "p-3 rounded-xl text-sm font-medium transition-all text-center",
                    dateRange === opt.id
                      ? "bg-primary-container text-on-primary"
                      : "bg-surface-container-low text-on-surface-variant hover:bg-surface-container-high"
                  )}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </div>

          {/* Format Selection */}
          <div className="space-y-2">
            <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">
              {t("transactions.exportDialog.format")}
            </label>
            <div className="space-y-2">
              {formats.map((fmt) => (
                <button
                  key={fmt.id}
                  onClick={() => setSelectedFormat(fmt.id)}
                  className={cn(
                    "w-full text-left p-4 rounded-xl transition-all",
                    selectedFormat === fmt.id
                      ? "bg-primary-container text-on-primary"
                      : "bg-surface-container-low text-on-surface hover:bg-surface-container-high"
                  )}
                >
                  <p className="text-sm font-semibold">{fmt.label}</p>
                  <p className={cn(
                    "text-xs mt-0.5",
                    selectedFormat === fmt.id ? "text-on-primary/70" : "text-on-surface-variant"
                  )}>
                    {fmt.description}
                  </p>
                </button>
              ))}
            </div>
          </div>

          {/* Filters note */}
          <div className="bg-surface-container-low rounded-xl p-4 flex items-center gap-3">
            <span className="material-symbols-outlined text-on-surface-variant">{hasActiveFilters ? "filter_list" : "info"}</span>
            <p className="text-xs text-on-surface-variant">
              {hasActiveFilters ? t("transactions.exportDialog.filtersAppliedNote") : t("transactions.exportDialog.filtersNote")}
            </p>
          </div>
        </div>

        {/* Footer */}
        <div className="p-8 pt-4 border-t border-outline-variant/10 flex gap-3">
          <button
            onClick={() => onOpenChange(false)}
            disabled={downloading}
            className="flex-1 py-3 bg-secondary-container text-on-secondary-container font-medium rounded-lg hover:bg-surface-container-high transition-all"
          >
            {t("common.cancel")}
          </button>
          <button
            onClick={handleDownload}
            disabled={downloading}
            className="flex-1 py-3 bg-primary-container text-on-primary font-medium rounded-lg hover:shadow-lg transition-all flex items-center justify-center gap-2 disabled:opacity-50"
          >
            <span className="material-symbols-outlined text-sm">download</span>
            {downloading ? t("transactions.exportDialog.downloading") : t("common.download")}
          </button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
