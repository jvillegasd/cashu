"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Dialog, DialogContent } from "@/components/ui/dialog";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import { useAllAccounts, useCloseAccountPreview, useCloseAccount } from "@/hooks/use-accounts";
import type { Account } from "@/types";

interface CloseAccountDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  account: Account;
}

export function CloseAccountDialog({ open, onOpenChange, account }: CloseAccountDialogProps) {
  const { t } = useTranslation();
  const [closedAt, setClosedAt] = useState(new Date().toISOString().split("T")[0]);
  const [mode, setMode] = useState<"transfer" | "delete">("transfer");
  const [targetId, setTargetId] = useState<string>("");
  const closeAccount = useCloseAccount();

  const { data: allAccounts = [] } = useAllAccounts();
  const { data: preview } = useCloseAccountPreview(account.id, closedAt);

  const otherActiveAccounts = allAccounts.filter(
    (a) => a.id !== account.id && a.status === "active"
  );

  const hasRecurrent = preview && preview.recurrent_count > 0;
  const hasTransactions = preview && preview.transactions_count > 0;
  const hasItems = hasTransactions || hasRecurrent;
  const canConfirm = !hasRecurrent || mode === "delete" || (mode === "transfer" && targetId);

  function handleConfirm() {
    closeAccount.mutate(
      {
        id: account.id,
        closedAt,
        mode,
        targetAccountId: mode === "transfer" ? Number(targetId) : undefined,
      },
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

          {/* Mode Selection — only show when there are recurrent items */}
          {hasRecurrent && (
            <div className="w-full space-y-3 mb-6">
              <p className="text-xs font-bold text-on-surface-variant uppercase tracking-widest text-left">
                {t("accounts.closeDialog.selectMode")}
              </p>

              {/* Transfer option */}
              <button
                onClick={() => setMode("transfer")}
                className={cn(
                  "w-full p-4 rounded-lg text-left transition-all",
                  mode === "transfer"
                    ? "ring-2 ring-primary-container bg-surface-container-low"
                    : "bg-surface-container-lowest hover:bg-surface-container-low"
                )}
              >
                <div className="flex items-center gap-3">
                  <span className="material-symbols-outlined text-on-surface-variant">swap_horiz</span>
                  <div>
                    <p className="text-sm font-bold text-on-surface">{t("accounts.closeDialog.transferMode")}</p>
                    <p className="text-xs text-on-surface-variant">{t("accounts.closeDialog.transferDescription")}</p>
                  </div>
                </div>
              </button>

              {/* Transfer target dropdown */}
              {mode === "transfer" && (
                <div className="pl-10">
                  <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest block text-left mb-2">
                    {t("accounts.closeDialog.selectTarget")}
                  </label>
                  <div className="relative">
                    <select
                      value={targetId}
                      onChange={(e) => setTargetId(e.target.value)}
                      className="w-full bg-surface-container-low border-none rounded-lg p-3 text-sm text-on-surface appearance-none cursor-pointer focus:ring-2 focus:ring-primary-container/10 outline-none"
                    >
                      <option value="">{t("common.select")}</option>
                      {otherActiveAccounts.map((a) => (
                        <option key={a.id} value={a.id}>{a.name}</option>
                      ))}
                    </select>
                    <span className="material-symbols-outlined absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none text-on-surface-variant text-sm">expand_more</span>
                  </div>
                </div>
              )}

              {/* Delete option */}
              <button
                onClick={() => setMode("delete")}
                className={cn(
                  "w-full p-4 rounded-lg text-left transition-all",
                  mode === "delete"
                    ? "ring-2 ring-error bg-error-container/10"
                    : "bg-surface-container-lowest hover:bg-surface-container-low"
                )}
              >
                <div className="flex items-center gap-3">
                  <span className="material-symbols-outlined text-error">delete_forever</span>
                  <div>
                    <p className="text-sm font-bold text-on-surface">{t("accounts.closeDialog.deleteMode")}</p>
                    <p className="text-xs text-on-surface-variant">{t("accounts.closeDialog.deleteDescription")}</p>
                  </div>
                </div>
              </button>

              {mode === "delete" && (
                <div className="p-3 bg-error-container/10 rounded-lg">
                  <p className="text-xs text-error font-medium">{t("accounts.closeDialog.deleteWarning")}</p>
                </div>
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
              disabled={closeAccount.isPending || !canConfirm}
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
