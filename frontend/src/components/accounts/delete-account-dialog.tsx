"use client";

import { useTranslation } from "react-i18next";
import { Dialog, DialogContent } from "@/components/ui/dialog";
import { toast } from "sonner";
import { formatCurrency } from "@/lib/currency";
import { useDeleteAccount } from "@/hooks/use-accounts";
import type { Account } from "@/types";

interface DeleteAccountDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  account: Account | null;
}

export function DeleteAccountDialog({ open, onOpenChange, account }: DeleteAccountDialogProps) {
  const { t } = useTranslation();
  const deleteAccount = useDeleteAccount();

  function handleDelete() {
    if (!account) return;
    deleteAccount.mutate(account.id, {
      onSuccess: () => {
        onOpenChange(false);
        toast.custom(() => (
          <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-[#4edea3]">
            <div className="w-10 h-10 bg-tertiary-fixed rounded-lg flex items-center justify-center shrink-0">
              <span className="material-symbols-outlined text-on-tertiary-fixed font-bold">check</span>
            </div>
            <div className="flex flex-col">
              <p className="text-on-surface font-bold text-sm tracking-tight">{t("accounts.deleteDialog.deleted")}</p>
              <p className="text-on-surface-variant text-xs font-medium">{account?.name}</p>
            </div>
          </div>
        ), { position: "bottom-left", duration: 4000 });
      },
    });
  }

  if (!account) return null;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="bg-surface-container-lowest rounded-xl max-w-[440px] p-0 border-none shadow-ambient">
        <div className="p-8 flex flex-col items-center text-center">
          <div className="w-14 h-14 bg-error-container flex items-center justify-center mb-6 rounded-lg">
            <span className="material-symbols-outlined text-error text-[28px]">delete</span>
          </div>
          <h2 className="text-2xl font-bold text-on-surface mb-3">{t("accounts.deleteDialog.title")}</h2>
          <p className="text-on-surface-variant leading-relaxed mb-8">
            {t("accounts.deleteDialog.message")}
          </p>
          <div className="w-full grid grid-cols-2 gap-3">
            <button
              onClick={() => onOpenChange(false)}
              className="w-full py-3 rounded-lg text-on-surface font-semibold hover:bg-surface-container-low transition-colors bg-surface-container-low"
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
        {/* Context detail */}
        <div className="bg-surface-container-low px-8 py-4 border-t border-outline-variant/10 flex justify-between items-center rounded-b-xl">
          <div className="flex items-center gap-2">
            <span className="material-symbols-outlined text-on-surface-variant text-[18px]">account_balance</span>
            <span className="text-[11px] font-medium text-on-surface-variant uppercase tracking-wider">{account.name}</span>
          </div>
          <span className={`text-[11px] font-bold ${account.balance < 0 ? "text-error" : "text-on-surface"}`}>
            {formatCurrency(account.balance)}
          </span>
        </div>
      </DialogContent>
    </Dialog>
  );
}
