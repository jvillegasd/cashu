"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Dialog, DialogContent } from "@/components/ui/dialog";
import { toast } from "sonner";
import { useCloseAccountPreview, useCloseAccount } from "@/hooks/use-accounts";
import type { Account } from "@/types";

interface CloseAccountDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  account: Account;
}

export function CloseAccountDialog({ open, onOpenChange, account }: CloseAccountDialogProps) {
  const { t } = useTranslation();
  const [closedAt, setClosedAt] = useState(new Date().toISOString().split("T")[0]);
  const closeAccount = useCloseAccount();

  const { data: preview } = useCloseAccountPreview(account.id, closedAt);

  function handleConfirm() {
    closeAccount.mutate(
      { id: account.id, closedAt },
      {
        onSuccess: () => {
          onOpenChange(false);
          toast.custom(() => (
            <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-[#4edea3]">
              <div className="w-10 h-10 bg-tertiary-fixed rounded-lg flex items-center justify-center shrink-0">
                <span className="material-symbols-outlined text-on-tertiary-fixed font-bold">check</span>
              </div>
              <div className="flex flex-col">
                <p className="text-on-surface font-bold text-sm tracking-tight">{t("accounts.closeDialog.success")}</p>
                <p className="text-on-surface-variant text-xs font-medium">{account.name}</p>
              </div>
            </div>
          ), { position: "bottom-left", duration: 4000 });
        },
      }
    );
  }

  const hasItems = preview && (preview.transactions_count > 0 || preview.recurrent_count > 0);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="bg-surface-container-lowest rounded-xl max-w-[480px] p-0 border-none shadow-ambient">
        <div className="p-8 flex flex-col items-center text-center">
          <div className="w-14 h-14 bg-error-container flex items-center justify-center mb-6 rounded-lg">
            <span className="material-symbols-outlined text-error text-[28px]">lock</span>
          </div>
          <h2 className="text-2xl font-bold text-on-surface mb-3">{t("accounts.closeDialog.title")}</h2>

          {/* Date Picker */}
          <div className="w-full mb-6">
            <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest block text-left mb-2">
              {t("accounts.closeDialog.selectDate")}
            </label>
            <input
              type="date"
              value={closedAt}
              onChange={(e) => setClosedAt(e.target.value)}
              className="w-full bg-surface-container-low border-none rounded-lg p-4 text-sm text-on-surface focus:ring-2 focus:ring-primary-container/10 outline-none"
            />
          </div>

          {/* Preview */}
          {preview && (
            <div className="w-full mb-6 p-4 bg-surface-container-low rounded-lg">
              {hasItems ? (
                <p className="text-sm text-error font-medium">
                  {t("accounts.closeDialog.preview", {
                    transactions: preview.transactions_count,
                    recurrent: preview.recurrent_count,
                  })}
                </p>
              ) : (
                <p className="text-sm text-on-surface-variant">
                  {t("accounts.closeDialog.noItems")}
                </p>
              )}
            </div>
          )}

          {/* Actions */}
          <div className="w-full grid grid-cols-2 gap-3">
            <button
              onClick={() => onOpenChange(false)}
              className="w-full py-3 rounded-lg text-on-surface font-semibold hover:bg-surface-container-low transition-colors bg-surface-container-low"
            >
              {t("common.cancel")}
            </button>
            <button
              onClick={handleConfirm}
              disabled={closeAccount.isPending}
              className="w-full py-3 rounded-lg bg-error text-on-primary font-semibold hover:opacity-90 transition-opacity disabled:opacity-60"
            >
              {closeAccount.isPending ? t("common.saving") : t("accounts.closeDialog.confirm")}
            </button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}
