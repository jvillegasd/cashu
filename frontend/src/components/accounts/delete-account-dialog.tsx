"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Dialog, DialogContent } from "@/components/ui/dialog";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import { formatCurrency } from "@/lib/currency";
import { useAllAccounts, useDeleteAccountPreview, useDeleteAccountFull } from "@/hooks/use-accounts";
import type { Account } from "@/types";

interface DeleteAccountDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  account: Account | null;
}

function RadioDot({ selected }: { selected: boolean }) {
  return (
    <div className={cn(
      "w-5 h-5 rounded-full border-2 flex items-center justify-center shrink-0 transition-all",
      selected ? "border-primary-container" : "border-outline-variant/40"
    )}>
      {selected && <div className="w-2.5 h-2.5 rounded-full bg-primary-container" />}
    </div>
  );
}

function ErrorRadioDot({ selected }: { selected: boolean }) {
  return (
    <div className={cn(
      "w-5 h-5 rounded-full border-2 flex items-center justify-center shrink-0 transition-all",
      selected ? "border-error" : "border-outline-variant/40"
    )}>
      {selected && <div className="w-2.5 h-2.5 rounded-full bg-error" />}
    </div>
  );
}

export function DeleteAccountDialog({ open, onOpenChange, account }: DeleteAccountDialogProps) {
  const { t } = useTranslation();
  const { data: allAccounts = [] } = useAllAccounts();
  const { data: preview } = useDeleteAccountPreview(account?.id ?? null);
  const deleteAccount = useDeleteAccountFull();

  const [mode, setMode] = useState<"transfer" | "delete">("transfer");
  const [targetId, setTargetId] = useState<string>("");

  const otherActiveAccounts = allAccounts.filter(
    (a) => a.id !== account?.id && a.status === "active"
  );

  function handleConfirm() {
    if (!account) return;
    deleteAccount.mutate(
      {
        id: account.id,
        mode: effectiveMode,
        targetAccountId: effectiveMode === "transfer" ? Number(targetId) : undefined,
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
                <p className="text-on-surface font-bold text-sm tracking-tight">{t("accounts.deleteDialog.deleted")}</p>
                <p className="text-on-surface-variant text-xs font-medium">{account.name}</p>
              </div>
            </div>
          ), { position: "bottom-left", duration: 4000 });
        },
      }
    );
  }

  if (!account) return null;

  const hasItems = preview && (preview.transactions_count > 0 || preview.recurrent_count > 0);
  const effectiveMode = hasItems ? mode : "delete";
  const canConfirm = effectiveMode === "delete" || (effectiveMode === "transfer" && !!targetId);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="bg-surface-container-lowest rounded-xl max-w-[480px] p-0 border-none shadow-ambient">
        <div className="p-8 flex flex-col items-center text-center">
          <div className="w-14 h-14 bg-error-container flex items-center justify-center mb-6 rounded-lg">
            <span className="material-symbols-outlined text-error text-[28px]">delete</span>
          </div>
          <h2 className="text-2xl font-bold text-on-surface mb-2">{t("accounts.deleteDialog.title")}</h2>

          {/* Item counts */}
          {preview && hasItems && (
            <p className="text-sm text-on-surface-variant mb-6">
              {t("accounts.deleteDialog.itemCount", {
                transactions: preview.transactions_count,
                recurrent: preview.recurrent_count,
              })}
            </p>
          )}

          {/* Mode Selection */}
          {hasItems && (
            <div className="w-full space-y-3 mb-6">
              {/* Transfer option card */}
              <button
                onClick={() => setMode("transfer")}
                className={cn(
                  "w-full p-4 rounded-xl text-left transition-all cursor-pointer",
                  mode === "transfer"
                    ? "bg-surface-container-low ring-2 ring-primary-container shadow-sm"
                    : "bg-surface-container-low/50 hover:bg-surface-container-low"
                )}
              >
                <div className="flex items-start gap-3">
                  <RadioDot selected={mode === "transfer"} />
                  <div className="flex-1">
                    <p className="text-sm font-bold text-on-surface">{t("accounts.deleteDialog.transferMode")}</p>
                    <p className="text-xs text-on-surface-variant mt-0.5">{t("accounts.deleteDialog.transferDescription")}</p>
                  </div>
                  <span className="material-symbols-outlined text-on-surface-variant/50 text-[20px] mt-0.5">swap_horiz</span>
                </div>
              </button>

              {/* Transfer target dropdown — slides in when transfer selected */}
              {mode === "transfer" && (
                <div className="ml-8 mr-1">
                  <div className="relative">
                    <select
                      value={targetId}
                      onChange={(e) => setTargetId(e.target.value)}
                      className="w-full bg-surface-container-lowest border border-outline-variant/20 rounded-lg p-3 text-sm text-on-surface appearance-none cursor-pointer focus:ring-2 focus:ring-primary-container/20 focus:border-primary-container/30 outline-none transition-all"
                    >
                      <option value="">{t("accounts.deleteDialog.selectTarget")}...</option>
                      {otherActiveAccounts.map((a) => (
                        <option key={a.id} value={a.id}>{a.name}</option>
                      ))}
                    </select>
                    <span className="material-symbols-outlined absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none text-on-surface-variant text-sm">expand_more</span>
                  </div>
                </div>
              )}

              {/* Delete everything option card */}
              <button
                onClick={() => setMode("delete")}
                className={cn(
                  "w-full p-4 rounded-xl text-left transition-all cursor-pointer",
                  mode === "delete"
                    ? "bg-error-container/15 ring-2 ring-error shadow-sm"
                    : "bg-surface-container-low/50 hover:bg-surface-container-low"
                )}
              >
                <div className="flex items-start gap-3">
                  <ErrorRadioDot selected={mode === "delete"} />
                  <div className="flex-1">
                    <p className="text-sm font-bold text-on-surface">{t("accounts.deleteDialog.deleteMode")}</p>
                    <p className="text-xs text-on-surface-variant mt-0.5">{t("accounts.deleteDialog.deleteDescription")}</p>
                  </div>
                  <span className="material-symbols-outlined text-error/50 text-[20px] mt-0.5">delete_forever</span>
                </div>
              </button>

              {/* Delete warning */}
              {mode === "delete" && (
                <div className="ml-8 mr-1 p-3 bg-error-container/10 border border-error/10 rounded-lg">
                  <p className="text-xs text-error font-medium text-left">{t("accounts.deleteDialog.deleteWarning")}</p>
                </div>
              )}
            </div>
          )}

          {/* Actions */}
          <div className="w-full grid grid-cols-2 gap-3">
            <button
              onClick={() => onOpenChange(false)}
              className="w-full py-3.5 rounded-lg text-on-surface font-semibold hover:bg-surface-container-low transition-colors bg-surface-container-low"
            >
              {t("common.cancel")}
            </button>
            <button
              onClick={handleConfirm}
              disabled={deleteAccount.isPending || !canConfirm}
              className="w-full py-3.5 rounded-lg bg-error text-on-primary font-semibold hover:opacity-90 transition-opacity disabled:opacity-40"
            >
              {deleteAccount.isPending
                ? t("common.saving")
                : effectiveMode === "transfer"
                  ? t("accounts.deleteDialog.confirmTransfer")
                  : t("accounts.deleteDialog.confirmDelete")}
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
