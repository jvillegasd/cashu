"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import { cn } from "@/lib/utils";

interface ExportDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function ExportDialog({ open, onOpenChange }: ExportDialogProps) {
  const { t } = useTranslation();
  const [selected, setSelected] = useState("csv");

  const formats = [
    { id: "csv", label: t("transactions.exportDialog.csvLabel"), description: t("transactions.exportDialog.csvDescription") },
    { id: "ofx", label: t("transactions.exportDialog.ofxLabel"), description: t("transactions.exportDialog.ofxDescription") },
    { id: "pdf", label: t("transactions.exportDialog.pdfLabel"), description: t("transactions.exportDialog.pdfDescription") },
  ];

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
          {/* Format Selection */}
          <div className="space-y-2">
            <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">
              {t("transactions.exportDialog.format")}
            </label>
            <div className="space-y-2">
              {formats.map((fmt) => (
                <button
                  key={fmt.id}
                  onClick={() => setSelected(fmt.id)}
                  className={cn(
                    "w-full text-left p-4 rounded-xl transition-all",
                    selected === fmt.id
                      ? "bg-primary-container text-on-primary"
                      : "bg-surface-container-low text-on-surface hover:bg-surface-container-high"
                  )}
                >
                  <p className="text-sm font-semibold">{fmt.label}</p>
                  <p className={cn(
                    "text-xs mt-0.5",
                    selected === fmt.id ? "text-on-primary/70" : "text-on-surface-variant"
                  )}>
                    {fmt.description}
                  </p>
                </button>
              ))}
            </div>
          </div>

          {/* Date Range Info */}
          <div className="bg-surface-container-low rounded-xl p-4 flex items-center gap-3">
            <span className="material-symbols-outlined text-on-surface-variant">date_range</span>
            <div>
              <p className="text-xs font-semibold text-on-surface">October 1 — October 31, 2023</p>
              <p className="text-xs text-on-surface-variant">{t("transactions.exportDialog.transactionCount", { count: 8 })}</p>
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="p-8 pt-4 border-t border-outline-variant/10 flex gap-3">
          <button
            onClick={() => onOpenChange(false)}
            className="flex-1 py-3 bg-secondary-container text-on-secondary-container font-medium rounded-lg hover:bg-surface-container-high transition-all"
          >
            {t("common.cancel")}
          </button>
          <button
            onClick={() => onOpenChange(false)}
            className="flex-1 py-3 bg-primary-container text-on-primary font-medium rounded-lg hover:shadow-lg transition-all flex items-center justify-center gap-2"
          >
            <span className="material-symbols-outlined text-sm">download</span>
            {t("common.download")}
          </button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
