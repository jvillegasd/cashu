"use client";

import { useTranslation } from "react-i18next";
import { Dialog, DialogContent } from "@/components/ui/dialog";
import { toast } from "sonner";
import { formatCurrency } from "@/lib/currency";
import { useDeleteTransaction } from "@/hooks/use-transactions";
import type { Transaction } from "@/types";

interface DeleteTransactionDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  transaction: Transaction | null;
}

export function DeleteTransactionDialog({ open, onOpenChange, transaction }: DeleteTransactionDialogProps) {
  const { t } = useTranslation();
  const deleteTransaction = useDeleteTransaction();

  function handleDelete() {
    if (!transaction) return;
    deleteTransaction.mutate(transaction.id, {
      onSuccess: () => {
        onOpenChange(false);
        toast.custom(() => (
          <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-[#4edea3]">
            <div className="w-10 h-10 bg-tertiary-fixed rounded-lg flex items-center justify-center shrink-0">
              <span className="material-symbols-outlined text-on-tertiary-fixed font-bold">check</span>
            </div>
            <div className="flex flex-col">
              <p className="text-on-surface font-bold text-sm tracking-tight">{t("transactions.deleteDialog.deleted")}</p>
              <p className="text-on-surface-variant text-xs font-medium">{transaction?.payee}</p>
            </div>
          </div>
        ), { position: "bottom-left", duration: 4000 });
      },
    });
  }

  if (!transaction) return null;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="bg-surface-container-lowest rounded-xl max-w-[440px] p-0 border-none shadow-ambient">
        <div className="p-8 flex flex-col items-center text-center">
          <div className="w-14 h-14 bg-error-container flex items-center justify-center mb-6 rounded-lg">
            <span className="material-symbols-outlined text-error text-[28px]">delete</span>
          </div>
          <h2 className="text-2xl font-bold text-on-surface mb-3">{t("transactions.deleteDialog.title")}</h2>
          <p className="text-on-surface-variant leading-relaxed mb-8">
            {t("transactions.deleteDialog.message")}
          </p>
          <div className="w-full grid grid-cols-2 gap-3">
            <button
              onClick={() => onOpenChange(false)}
              className="w-full py-3 rounded-lg text-on-surface font-semibold bg-surface-container-low hover:bg-surface-container-high transition-colors"
            >
              {t("common.cancel")}
            </button>
            <button
              onClick={handleDelete}
              className="w-full py-3 rounded-lg bg-error text-on-primary font-semibold hover:opacity-90 transition-opacity"
            >
              Delete
            </button>
          </div>
        </div>
        <div className="bg-surface-container-low px-8 py-4 border-t border-outline-variant/10 flex justify-between items-center rounded-b-xl">
          <div className="flex items-center gap-2">
            <span className="material-symbols-outlined text-on-surface-variant text-[18px]">receipt_long</span>
            <span className="text-[11px] font-medium text-on-surface-variant uppercase tracking-wider">{transaction.payee}</span>
          </div>
          <span className={`text-[11px] font-bold ${transaction.isIncome ? "text-on-tertiary-fixed-variant" : "text-error"}`}>
            {transaction.isIncome ? "+" : "-"}{formatCurrency(Math.abs(transaction.amount))}
          </span>
        </div>
      </DialogContent>
    </Dialog>
  );
}
