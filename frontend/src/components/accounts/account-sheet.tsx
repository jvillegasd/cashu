"use client";

import { useState, useEffect } from "react";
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

function showSuccessToast(title: string, subtitle: string) {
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

function showErrorToast(message: string) {
  toast.custom(() => (
    <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-error">
      <div className="w-10 h-10 bg-error-container rounded-lg flex items-center justify-center shrink-0">
        <span className="material-symbols-outlined text-on-error-container font-bold">error</span>
      </div>
      <div className="flex flex-col">
        <p className="text-on-surface font-bold text-sm tracking-tight">Validation Error</p>
        <p className="text-on-surface-variant text-xs font-medium">{message}</p>
      </div>
    </div>
  ), { position: "bottom-left", duration: 4000 });
}

const ACCOUNT_TYPES = ["Cash", "Credit", "Loan", "Investments", "Other Asset", "Other Liability"];
const CURRENCIES = ["USD ($)", "EUR (\u20AC)", "GBP (\u00A3)", "COP ($)"];

export function AccountSheet({ open, onOpenChange, account }: AccountSheetProps) {
  const isEditing = !!account;
  const createAccount = useCreateAccount();
  const updateAccount = useUpdateAccount();
  const isSaving = createAccount.isPending || updateAccount.isPending;

  const [name, setName] = useState("");
  const [type, setType] = useState("Cash");
  const [balance, setBalance] = useState("");
  const [currency, setCurrency] = useState("USD ($)");
  const [status, setStatus] = useState<"active" | "closed">("active");
  const [errors, setErrors] = useState<FormErrors>({});

  useEffect(() => {
    if (account) {
      setName(account.name);
      setType(account.type.charAt(0).toUpperCase() + account.type.slice(1));
      setBalance(String(Math.abs(account.balance)));
      setCurrency("USD ($)");
      setStatus(account.status);
    } else {
      setName("");
      setType("Cash");
      setBalance("");
      setCurrency("USD ($)");
      setStatus("active");
    }
    setErrors({});
  }, [account, open]);

  function clearError(field: keyof FormErrors) {
    setErrors((prev) => ({ ...prev, [field]: undefined }));
  }

  function validate(): boolean {
    const newErrors: FormErrors = {};
    if (!name.trim()) newErrors.name = "Account name is required";
    const parsed = parseFloat(balance);
    if (!balance || isNaN(parsed)) newErrors.balance = "Enter a valid balance";
    setErrors(newErrors);
    if (Object.keys(newErrors).length > 0) {
      showErrorToast(Object.values(newErrors)[0]!);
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
        showSuccessToast(isEditing ? "Account Updated" : "Account Created", name);
      },
      onError: () => showErrorToast("Failed to save account"),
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
            {isEditing ? "Update Account" : "Add Account"}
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
              ? "Modify the details for this financial entity."
              : "Connect a new financial entity to your ledger."}
          </p>

          <div className="space-y-6">
            {/* Account Name */}
            <div className="space-y-2">
              <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">Account Name</label>
              <input
                value={name}
                onChange={(e) => { setName(e.target.value); clearError("name"); }}
                className={cn(inputClass, errors.name && "ring-2 ring-error/30")}
                placeholder="e.g. Main Checking"
                type="text"
              />
              {errors.name && <p className="text-xs font-medium text-error">{errors.name}</p>}
            </div>

            {/* Account Type */}
            <div className="space-y-2">
              <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">Account Type</label>
              <div className="relative">
                <select
                  value={type}
                  onChange={(e) => setType(e.target.value)}
                  className={cn(inputClass, "appearance-none cursor-pointer")}
                >
                  {ACCOUNT_TYPES.map((t) => <option key={t}>{t}</option>)}
                </select>
                <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-on-surface-variant text-sm">expand_more</span>
              </div>
            </div>

            {/* Balance & Currency */}
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">
                  {isEditing ? "Current Balance" : "Initial Balance"}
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
                <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">Currency</label>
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
                <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">Account Status</label>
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
                    Active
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
                    Closed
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
            {isSaving ? "Saving..." : isEditing ? "Update Account" : "Save Account"}
          </button>
          <button
            onClick={() => onOpenChange(false)}
            className="w-full py-3 text-on-surface-variant font-bold text-sm rounded-lg hover:bg-surface-container-low transition-all"
          >
            Cancel
          </button>
        </div>
      </SheetContent>
    </Sheet>
  );
}
