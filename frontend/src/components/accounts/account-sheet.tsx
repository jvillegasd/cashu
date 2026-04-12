"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import { useCreateAccount, useUpdateAccount, useReopenAccount } from "@/hooks/use-accounts";
import { useCurrencies } from "@/hooks/use-currencies";
import { CloseAccountDialog } from "@/components/accounts/close-account-dialog";
import type { Account } from "@/types";

interface AccountSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  account?: Account | null;
  /**
   * When `true`, the sheet renders all fields disabled, hides Save and any
   * destructive actions, and only allows the user to inspect the record.
   * Pages should pass `readOnly={!canUpdateAccount}` for the edit instance
   * so users without update permission can still view details instead of
   * walking into a 403 on submit.
   */
  readOnly?: boolean;
}

interface FormErrors {
  name?: string;
  balance?: string;
}

function showSuccessToast(t: (key: string) => string, title: string, subtitle: string) {
  toast.custom(() => (
    <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-[#4edea3]">
      <div className="w-10 h-10 bg-tertiary-fixed rounded-lg flex items-center justify-center shrink-0">
        <span className="material-symbols-outlined text-on-tertiary-fixed font-bold">check</span>
      </div>
      <div className="flex flex-col">
        <p className="text-on-surface font-bold text-sm tracking-tight">{title}</p>
        <p className="text-on-surface-variant text-xs font-medium">{subtitle}</p>
      </div>
    </div>
  ), { position: "bottom-left", duration: 4000 });
}

function showErrorToast(t: (key: string) => string, message: string) {
  toast.custom(() => (
    <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-error">
      <div className="w-10 h-10 bg-error-container rounded-lg flex items-center justify-center shrink-0">
        <span className="material-symbols-outlined text-on-error-container font-bold">error</span>
      </div>
      <div className="flex flex-col">
        <p className="text-on-surface font-bold text-sm tracking-tight">{t("common.validationError")}</p>
        <p className="text-on-surface-variant text-xs font-medium">{message}</p>
      </div>
    </div>
  ), { position: "bottom-left", duration: 4000 });
}

export function AccountSheet({ open, onOpenChange, account, readOnly = false }: AccountSheetProps) {
  const { t, i18n } = useTranslation();
  const { data: apiCurrencies } = useCurrencies();
  const currencyOptions = (apiCurrencies ?? [
    { code: "USD", name: "US Dollar" },
    { code: "EUR", name: "Euro" },
    { code: "GBP", name: "British Pound" },
    { code: "COP", name: "Colombian Peso" },
  ]);
  const isEditing = !!account;
  const isClosed = account?.status === "closed";
  // Read-only only applies when editing — create mode is already gated by
  // `canCreateAccount` at the page level (the trigger button is hidden).
  const isReadOnly = readOnly && isEditing;
  const createAccount = useCreateAccount();
  const updateAccount = useUpdateAccount();
  const reopenAccountMutation = useReopenAccount();
  const isSaving = createAccount.isPending || updateAccount.isPending || reopenAccountMutation.isPending;

  const ACCOUNT_TYPES = [
    { value: "Cash", label: t("accounts.types.cash") },
    { value: "Credit", label: t("accounts.types.credit") },
    { value: "Loan", label: t("accounts.types.loan") },
    { value: "Investments", label: t("accounts.types.investment") },
    { value: "Other Asset", label: "Other Asset" },
    { value: "Other Liability", label: "Other Liability" },
  ];

  const [name, setName] = useState(account ? account.name : "");
  const [type, setType] = useState(account ? account.type.charAt(0).toUpperCase() + account.type.slice(1) : ACCOUNT_TYPES[0].value);
  const [balance, setBalance] = useState(account ? String(Math.abs(account.balance)) : "");
  const [currency, setCurrency] = useState(account?.currency ?? "USD");
  const [isDefault, setIsDefault] = useState(account?.isDefault ?? false);
  const [errors, setErrors] = useState<FormErrors>({});
  const [closeDialogOpen, setCloseDialogOpen] = useState(false);

  function clearError(field: keyof FormErrors) {
    setErrors((prev) => ({ ...prev, [field]: undefined }));
  }

  function validate(): boolean {
    const newErrors: FormErrors = {};
    if (!name.trim()) newErrors.name = t("accounts.sheet.nameRequired");
    const parsed = parseFloat(balance);
    if (!balance || isNaN(parsed)) newErrors.balance = t("accounts.sheet.validBalance");
    setErrors(newErrors);
    if (Object.keys(newErrors).length > 0) {
      showErrorToast(t, Object.values(newErrors)[0]!);
      return false;
    }
    return true;
  }

  function handleSave() {
    if (!validate()) return;
    const payload: Record<string, unknown> = {
      name: name.trim(),
      type: type.toLowerCase().replace(/ /g, "_"),
      balance: parseFloat(balance),
      currency,
    };
    if (isEditing) {
      payload.is_default = isDefault;
    }
    const callbacks = {
      onSuccess: () => {
        onOpenChange(false);
        showSuccessToast(t, isEditing ? t("accounts.sheet.updated") : t("accounts.sheet.created"), name);
      },
      onError: () => showErrorToast(t, t("accounts.sheet.saveFailed")),
    };
    if (isEditing) {
      updateAccount.mutate({ id: account!.id, ...payload }, callbacks);
    } else {
      createAccount.mutate(payload, callbacks);
    }
  }

  const inputClass = "w-full bg-surface-container-low border-none rounded-lg p-4 text-sm text-on-surface focus:ring-2 focus:ring-primary-container/10 outline-none transition-all";

  return (
    <>
      <Sheet open={open} onOpenChange={onOpenChange}>
        <SheetContent side="right" showCloseButton={false} className="w-full max-w-md bg-surface-container-lowest p-0 flex flex-col border-l border-outline-variant/15">
          {/* Header */}
          <SheetHeader className="px-8 pt-10 pb-6 flex flex-row justify-between items-center space-y-0">
            <SheetTitle className="text-2xl font-extrabold tracking-tight text-on-surface">
              {isEditing ? t("accounts.sheet.editTitle") : t("accounts.sheet.createTitle")}
            </SheetTitle>
            <button
              onClick={() => onOpenChange(false)}
              className="p-2 hover:bg-surface-container-low rounded-lg transition-colors"
            >
              <span className="material-symbols-outlined text-on-surface-variant">close</span>
            </button>
          </SheetHeader>

          {/* Form */}
          <div className="flex-1 px-8 overflow-y-auto space-y-8 py-4">
            {isReadOnly && (
              <div className="flex items-start gap-3 rounded-lg bg-surface-container-low px-4 py-3 text-xs text-on-surface-variant">
                <span className="material-symbols-outlined text-base">lock</span>
                <span>{t("common.readOnly")}</span>
              </div>
            )}
            <p className="text-sm text-on-surface-variant leading-relaxed">
              {isEditing
                ? t("accounts.sheet.editDescription")
                : t("accounts.sheet.createDescription")}
            </p>

            <div className="space-y-6">
              {/* Account Name */}
              <div className="space-y-2">
                <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">{t("accounts.sheet.accountName")}</label>
                <input
                  value={name}
                  onChange={(e) => { setName(e.target.value); clearError("name"); }}
                  className={cn(inputClass, errors.name && "ring-2 ring-error/30", isReadOnly && "opacity-70 cursor-not-allowed")}
                  placeholder={t("accounts.sheet.accountNamePlaceholder")}
                  type="text"
                  disabled={isReadOnly}
                />
                {errors.name && <p className="text-xs font-medium text-error">{errors.name}</p>}
              </div>

              {/* Account Type */}
              <div className="space-y-2">
                <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">{t("accounts.sheet.accountType")}</label>
                <div className="relative">
                  <select
                    value={type}
                    onChange={(e) => setType(e.target.value)}
                    className={cn(inputClass, "appearance-none cursor-pointer", isReadOnly && "opacity-70 cursor-not-allowed")}
                    disabled={isReadOnly}
                  >
                    {ACCOUNT_TYPES.map((at) => <option key={at.value} value={at.value}>{at.label}</option>)}
                  </select>
                  <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-on-surface-variant text-sm">expand_more</span>
                </div>
              </div>

              {/* Balance & Currency */}
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">
                    {isEditing ? t("accounts.sheet.currentBalance") : t("accounts.sheet.initialBalance")}
                  </label>
                  <input
                    value={balance}
                    onChange={(e) => { setBalance(e.target.value.replace(/[^0-9.]/g, "")); clearError("balance"); }}
                    className={cn(inputClass, errors.balance && "ring-2 ring-error/30", isReadOnly && "opacity-70 cursor-not-allowed")}
                    placeholder="0.00"
                    type="text"
                    inputMode="decimal"
                    disabled={isReadOnly}
                  />
                  {errors.balance && <p className="text-xs font-medium text-error">{errors.balance}</p>}
                </div>
                <div className="space-y-2">
                  <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">{t("common.currency")}</label>
                  <div className="relative">
                    <select
                      value={currency}
                      onChange={(e) => setCurrency(e.target.value)}
                      className={cn(inputClass, "appearance-none cursor-pointer", isReadOnly && "opacity-70 cursor-not-allowed")}
                      disabled={isReadOnly}
                    >
                      {currencyOptions.map((c) => <option key={c.code} value={c.code}>{c.name} ({c.code})</option>)}
                    </select>
                    <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-on-surface-variant text-sm">expand_more</span>
                  </div>
                </div>
              </div>

              {/* Default Account Toggle (edit only, active accounts) */}
              {isEditing && !isClosed && (
                <div className="flex items-center justify-between">
                  <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">{t("accounts.sheet.defaultAccount")}</label>
                  <button
                    type="button"
                    onClick={() => setIsDefault(!isDefault)}
                    disabled={isReadOnly}
                    className={cn(
                      "w-12 h-6 rounded-full transition-colors duration-200 ease-in-out relative",
                      isDefault ? "bg-primary-container" : "bg-surface-container-high",
                      isReadOnly && "opacity-70 cursor-not-allowed"
                    )}
                  >
                    <span
                      className={cn(
                        "absolute top-0.5 left-0.5 w-5 h-5 bg-on-primary rounded-full transition-transform duration-200 ease-in-out",
                        isDefault && "translate-x-6"
                      )}
                    />
                  </button>
                </div>
              )}

              {/* Account Status (edit only) — destructive actions hidden when read-only */}
              {isEditing && !isReadOnly && (
                <div className="space-y-2">
                  <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">{t("accounts.sheet.accountStatus")}</label>
                  {isClosed ? (
                    <div className="space-y-2">
                      <p className="text-sm text-on-surface-variant">
                        {t("accounts.closedOn", { date: new Date(account!.closedAt!).toLocaleDateString(i18n.language, { month: "short", day: "numeric", year: "numeric" }) })}
                      </p>
                      <button
                        type="button"
                        onClick={() => {
                          reopenAccountMutation.mutate(account!.id, {
                            onSuccess: () => {
                              onOpenChange(false);
                              showSuccessToast(t, t("accounts.sheet.reopened"), account!.name);
                            },
                          });
                        }}
                        className="w-full py-3 px-4 rounded-lg text-sm font-bold border border-primary-container/30 text-primary hover:bg-primary-container/10 transition-all"
                      >
                        {t("accounts.sheet.reopenAccount")}
                      </button>
                    </div>
                  ) : (
                    <button
                      type="button"
                      onClick={() => setCloseDialogOpen(true)}
                      className="w-full py-3 px-4 rounded-lg text-sm font-bold border border-error/30 text-error hover:bg-error-container/20 transition-all"
                    >
                      {t("accounts.sheet.closeAccount")}
                    </button>
                  )}
                </div>
              )}
            </div>
          </div>

          {/* Footer */}
          <div className="px-8 py-8 border-t border-outline-variant/10 flex flex-col gap-3">
            {!isReadOnly && (
              <button
                onClick={handleSave}
                disabled={isSaving}
                className="w-full py-4 bg-primary-container text-on-primary font-bold text-sm rounded-lg hover:shadow-lg transition-all active:scale-[0.98] disabled:opacity-60"
              >
                {isSaving ? t("common.saving") : isEditing ? t("accounts.sheet.updateAccount") : t("accounts.sheet.saveAccount")}
              </button>
            )}
            <button
              onClick={() => onOpenChange(false)}
              className="w-full py-3 text-on-surface-variant font-bold text-sm rounded-lg hover:bg-surface-container-low transition-all"
            >
              {isReadOnly ? t("common.close") : t("common.cancel")}
            </button>
          </div>
        </SheetContent>
      </Sheet>

      {/* Close Account Dialog */}
      {account && (
        <CloseAccountDialog
          open={closeDialogOpen}
          onOpenChange={(v) => {
            setCloseDialogOpen(v);
            if (!v) onOpenChange(false);
          }}
          account={account}
        />
      )}
    </>
  );
}
