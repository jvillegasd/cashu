"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import { useCreateAccount, useUpdateAccount } from "@/hooks/use-accounts";
import type { Account } from "@/types";

interface AccountSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  account?: Account | null;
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

const CURRENCIES = ["USD ($)", "EUR (\u20AC)", "GBP (\u00A3)", "COP ($)"];

export function AccountSheet({ open, onOpenChange, account }: AccountSheetProps) {
  const { t } = useTranslation();
  const isEditing = !!account;
  const createAccount = useCreateAccount();
  const updateAccount = useUpdateAccount();
  const isSaving = createAccount.isPending || updateAccount.isPending;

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
  const [currency, setCurrency] = useState("USD ($)");
  const [status, setStatus] = useState<"active" | "closed">(account?.status ?? "active");
  const [errors, setErrors] = useState<FormErrors>({});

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
    const payload = {
      name: name.trim(),
      type: type.toLowerCase().replace(/ /g, "_"),
      balance: parseFloat(balance),
      currency: currency.slice(0, 3),
      status,
    };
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
                className={cn(inputClass, errors.name && "ring-2 ring-error/30")}
                placeholder={t("accounts.sheet.accountNamePlaceholder")}
                type="text"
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
                  className={cn(inputClass, "appearance-none cursor-pointer")}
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
                  className={cn(inputClass, errors.balance && "ring-2 ring-error/30")}
                  placeholder="0.00"
                  type="text"
                  inputMode="decimal"
                />
                {errors.balance && <p className="text-xs font-medium text-error">{errors.balance}</p>}
              </div>
              <div className="space-y-2">
                <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">{t("common.currency")}</label>
                <div className="relative">
                  <select
                    value={currency}
                    onChange={(e) => setCurrency(e.target.value)}
                    className={cn(inputClass, "appearance-none cursor-pointer")}
                  >
                    {CURRENCIES.map((c) => <option key={c}>{c}</option>)}
                  </select>
                  <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-on-surface-variant text-sm">expand_more</span>
                </div>
              </div>
            </div>

            {/* Account Status (edit only) */}
            {isEditing && (
              <div className="space-y-2">
                <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">{t("accounts.sheet.accountStatus")}</label>
                <div className="flex gap-2">
                  <button
                    onClick={() => setStatus("active")}
                    className={cn(
                      "flex-1 py-3 px-4 rounded-lg text-sm font-bold transition-all",
                      status === "active"
                        ? "bg-primary-container text-on-primary"
                        : "bg-surface-container-low text-on-surface-variant hover:bg-surface-container-high"
                    )}
                  >
                    {t("common.active")}
                  </button>
                  <button
                    onClick={() => setStatus("closed")}
                    className={cn(
                      "flex-1 py-3 px-4 rounded-lg text-sm font-bold transition-all",
                      status === "closed"
                        ? "bg-primary-container text-on-primary"
                        : "bg-surface-container-low text-on-surface-variant hover:bg-surface-container-high"
                    )}
                  >
                    {t("common.closed")}
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Footer */}
        <div className="px-8 py-8 border-t border-outline-variant/10 flex flex-col gap-3">
          <button
            onClick={handleSave}
            disabled={isSaving}
            className="w-full py-4 bg-primary-container text-on-primary font-bold text-sm rounded-lg hover:shadow-lg transition-all active:scale-[0.98] disabled:opacity-60"
          >
            {isSaving ? t("common.saving") : isEditing ? t("accounts.sheet.updateAccount") : t("accounts.sheet.saveAccount")}
          </button>
          <button
            onClick={() => onOpenChange(false)}
            className="w-full py-3 text-on-surface-variant font-bold text-sm rounded-lg hover:bg-surface-container-low transition-all"
          >
            {t("common.cancel")}
          </button>
        </div>
      </SheetContent>
    </Sheet>
  );
}
