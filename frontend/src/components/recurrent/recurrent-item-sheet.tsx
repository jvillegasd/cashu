"use client";

import { useState } from "react";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import { useAllCategoryGroups } from "@/hooks/use-categories";
import { useAllAccounts } from "@/hooks/use-accounts";
import { useCreateRecurrent, useUpdateRecurrent } from "@/hooks/use-recurrent";
import { formatCurrency } from "@/lib/currency";
import type { RecurrentTransaction } from "@/types";

interface RecurrentItemSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  item?: RecurrentTransaction | null;
}

interface FormErrors {
  merchant?: string;
  initialDate?: string;
  billingDate?: string;
  category?: string;
  account?: string;
  startMonth?: string;
  endMonth?: string;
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

export function RecurrentItemSheet({ open, onOpenChange, item }: RecurrentItemSheetProps) {
  const isEditing = !!item;
  const { data: categoryGroups = [] } = useAllCategoryGroups();
  const { data: accounts = [] } = useAllAccounts();
  const createRecurrent = useCreateRecurrent();
  const updateRecurrent = useUpdateRecurrent();
  const isSaving = createRecurrent.isPending || updateRecurrent.isPending;

  const [merchant, setMerchant] = useState(item?.merchant ?? "");
  const [expectedAmount, setExpectedAmount] = useState(item ? String(Math.abs(item.amount)) : "");
  const [cadence, setCadence] = useState(item ? item.cadence.charAt(0).toUpperCase() + item.cadence.slice(1) : "Monthly");
  const [initialDate, setInitialDate] = useState(item?.nextBillingDate ?? "");
  const [billingDate, setBillingDate] = useState("");
  const [lastDayOfMonth, setLastDayOfMonth] = useState(item?.lastDayOfMonth ?? false);
  const [category, setCategory] = useState(item?.categoryId ? String(item.categoryId) : "");
  const [account, setAccount] = useState(item?.accountId ? String(item.accountId) : "");
  const [startMonth, setStartMonth] = useState(item?.startMonth ?? "");
  const [endMonth, setEndMonth] = useState(item?.endMonth ?? "");
  const [description, setDescription] = useState(item?.description ?? "");
  const [notes, setNotes] = useState(item?.notes ?? "");
  const [errors, setErrors] = useState<FormErrors>({});

  const allCategories = categoryGroups.flatMap((g: { categories: { id: number; name: string }[] }) => g.categories);

  function clearError(field: keyof FormErrors) {
    setErrors((prev) => ({ ...prev, [field]: undefined }));
  }

  function validate(): boolean {
    const newErrors: FormErrors = {};
    if (!merchant.trim()) newErrors.merchant = "Merchant name is required";
    const parsedAmount = parseFloat(expectedAmount);
    if (!expectedAmount || isNaN(parsedAmount) || parsedAmount <= 0) newErrors.merchant = newErrors.merchant || "Enter a valid expected amount";
    if (!initialDate) newErrors.initialDate = "Initial date is required";
    if (!isEditing && !billingDate.trim() && !lastDayOfMonth) newErrors.billingDate = "Enter a billing date or enable last day of month";
    if (!category) newErrors.category = "Category is required";
    if (!account) newErrors.account = "Account is required";
    if (!startMonth) newErrors.startMonth = "Start month is required";
    if (endMonth && startMonth && endMonth < startMonth) newErrors.endMonth = "End month must be after start month";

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
      merchant: merchant.trim(),
      cadence: cadence.toLowerCase(),
      next_billing_date: initialDate,
      expected_amount: parseFloat(expectedAmount),
      currency: "USD",
      status: "active",
      category_id: category ? Number(category) : null,
      account_id: account ? Number(account) : null,
      description: description.trim(),
      notes: notes.trim(),
      last_day_of_month: lastDayOfMonth,
      start_month: startMonth ? `${startMonth}-01` : null,
      end_month: endMonth ? `${endMonth}-01` : null,
    };
    const callbacks = {
      onSuccess: () => {
        onOpenChange(false);
        showSuccessToast(
          isEditing ? "Recurrent item updated" : "Recurrent item created",
          `${merchant} — ${cadence}`
        );
      },
      onError: () => showErrorToast("Failed to save recurrent item"),
    };
    if (isEditing) {
      updateRecurrent.mutate({ id: item!.id, ...payload }, callbacks);
    } else {
      createRecurrent.mutate(payload, callbacks);
    }
  }

  const inputBase = "w-full bg-surface-container-low border-none rounded-lg p-4 text-sm text-on-surface focus:ring-2 focus:ring-primary-container/10 outline-none";
  const inputError = "ring-2 ring-error/30";

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent side="right" showCloseButton={false} className="w-full max-w-lg bg-surface-container-lowest p-0 flex flex-col border-l border-outline-variant/15">
        {/* Header */}
        <SheetHeader className="p-8 border-b border-outline-variant/15 flex flex-row justify-between items-start space-y-0">
          <div>
            <SheetTitle className="text-2xl font-bold tracking-tight text-on-surface">
              {isEditing ? "Edit Recurrent Item" : "New Recurrent Transaction"}
            </SheetTitle>
            <p className="text-sm text-on-surface-variant mt-1">
              Configure your automated ledger entry.
            </p>
          </div>
          <button
            onClick={() => onOpenChange(false)}
            className="p-2 hover:bg-surface-container-low rounded-lg transition-colors"
          >
            <span className="material-symbols-outlined text-on-surface-variant">close</span>
          </button>
        </SheetHeader>

        {/* Form */}
        <div className="flex-1 overflow-y-auto p-8 space-y-8">
          {/* Linked Transactions (edit only) — requires dedicated API endpoint */}
          {isEditing && (() => {
            const linked: { id: number; date: string; account: string; amount: number; isIncome: boolean }[] = [];
            if (linked.length === 0) return null;
            return (
              <div className="bg-surface-container-low p-5 rounded-xl space-y-4">
                <div className="flex items-center gap-2">
                  <span className="material-symbols-outlined text-on-tertiary-fixed-variant text-lg">link</span>
                  <span className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">
                    Linked Transactions ({linked.length})
                  </span>
                </div>
                {linked.map((tx) => (
                  <div key={tx.id} className="flex items-center justify-between py-2">
                    <div>
                      <p className="text-sm font-medium text-on-surface">{tx.date}</p>
                      <p className="text-[10px] text-on-surface-variant">{tx.account}</p>
                    </div>
                    <div className="text-right">
                      <p className={cn("text-sm font-bold", tx.isIncome ? "text-on-tertiary-fixed-variant" : "text-on-surface")}>
                        {tx.isIncome ? "+" : "-"}{formatCurrency(Math.abs(tx.amount))}
                      </p>
                      {Math.abs(tx.amount) !== (parseFloat(expectedAmount) || 0) && (
                        <p className="text-[10px] text-on-surface-variant">
                          Expected: {formatCurrency(parseFloat(expectedAmount) || 0)}
                        </p>
                      )}
                    </div>
                  </div>
                ))}
                {(() => {
                  const totalLinked = linked.reduce((s, t) => s + Math.abs(t.amount), 0);
                  const totalExpected = (parseFloat(expectedAmount) || 0) * linked.length;
                  const diff = totalLinked - totalExpected;
                  return diff !== 0 ? (
                    <div className="pt-3 border-t border-outline-variant/15 flex justify-between items-center">
                      <span className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">Variance</span>
                      <span className={cn("text-xs font-bold", diff > 0 ? "text-error" : "text-on-tertiary-fixed-variant")}>
                        {diff > 0 ? "+" : ""}{formatCurrency(diff)}
                      </span>
                    </div>
                  ) : null;
                })()}
              </div>
            );
          })()}

          {/* Merchant */}
          <div className="space-y-2">
            <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">Merchant Name</label>
            <input
              value={merchant}
              onChange={(e) => { setMerchant(e.target.value); clearError("merchant"); }}
              className={cn(inputBase, errors.merchant && inputError)}
              placeholder="e.g. Netflix, Amazon Prime"
              type="text"
            />
            {errors.merchant && <p className="text-xs font-medium text-error">{errors.merchant}</p>}
          </div>

          {/* Expected Amount */}
          <div className="space-y-2">
            <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">Expected Amount</label>
            <div className="relative">
              <div className="absolute left-4 top-1/2 -translate-y-1/2 text-lg font-light text-on-surface-variant">$</div>
              <input
                value={expectedAmount}
                onChange={(e) => setExpectedAmount(e.target.value.replace(/[^0-9.]/g, ""))}
                className={inputBase + " pl-8"}
                placeholder="0.00"
                type="text"
                inputMode="decimal"
              />
            </div>
          </div>

          {/* Cadence & Initial Date */}
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">Repeating Cadence</label>
              <select value={cadence} onChange={(e) => setCadence(e.target.value)} className={cn(inputBase, "appearance-none")}>
                <option>Weekly</option>
                <option>Monthly</option>
                <option>Quarterly</option>
                <option>Yearly</option>
              </select>
            </div>
            <div className="space-y-2">
              <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">Initial Date</label>
              <input
                value={initialDate}
                onChange={(e) => { setInitialDate(e.target.value); clearError("initialDate"); }}
                className={cn(inputBase, errors.initialDate && inputError)}
                type="date"
              />
              {errors.initialDate && <p className="text-xs font-medium text-error">{errors.initialDate}</p>}
            </div>
          </div>

          {/* Billing Logic */}
          <div className="space-y-4">
            {!lastDayOfMonth && (
              <div className="space-y-2">
                <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">Estimated Billing Date</label>
                <div className="relative">
                  <input
                    value={billingDate}
                    onChange={(e) => { setBillingDate(e.target.value); clearError("billingDate"); }}
                    className={cn(inputBase, "pr-12 [&::-webkit-calendar-picker-indicator]:opacity-0 [&::-webkit-calendar-picker-indicator]:absolute [&::-webkit-calendar-picker-indicator]:right-0 [&::-webkit-calendar-picker-indicator]:w-12 [&::-webkit-calendar-picker-indicator]:h-full [&::-webkit-calendar-picker-indicator]:cursor-pointer", errors.billingDate && inputError)}
                    type="date"
                  />
                  <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 text-on-surface-variant text-sm pointer-events-none">calendar_today</span>
                </div>
                {errors.billingDate && <p className="text-xs font-medium text-error">{errors.billingDate}</p>}
              </div>
            )}
            <div className="flex items-center justify-between p-4 bg-surface-container-low rounded-xl">
              <div className="flex flex-col">
                <span className="text-sm font-semibold text-on-surface">Last day of the month</span>
                <span className="text-xs text-on-surface-variant">Adjust automatically for short months</span>
              </div>
              <button
                onClick={() => { setLastDayOfMonth(!lastDayOfMonth); clearError("billingDate"); }}
                className={cn("w-11 h-6 rounded-full relative transition-colors duration-200", lastDayOfMonth ? "bg-tertiary-fixed" : "bg-surface-dim")}
              >
                <div className={cn("absolute top-1 left-1 w-4 h-4 rounded-full transition-transform duration-200 ease-in-out", lastDayOfMonth ? "translate-x-[18px] bg-on-tertiary-fixed" : "translate-x-0 bg-on-surface-variant")} />
              </button>
            </div>
          </div>

          {/* Category & Account */}
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">Category</label>
              <select value={category} onChange={(e) => { setCategory(e.target.value); clearError("category"); }} className={cn(inputBase, "appearance-none", errors.category && inputError)}>
                <option value="">Select...</option>
                {allCategories.map((c: { id: number; name: string }) => (<option key={c.id} value={c.id}>{c.name}</option>))}
              </select>
              {errors.category && <p className="text-xs font-medium text-error">{errors.category}</p>}
            </div>
            <div className="space-y-2">
              <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">Paid From</label>
              <select value={account} onChange={(e) => { setAccount(e.target.value); clearError("account"); }} className={cn(inputBase, "appearance-none", errors.account && inputError)}>
                <option value="">Select...</option>
                {accounts.map((a: { id: number; name: string }) => (<option key={a.id} value={a.id}>{a.name}</option>))}
              </select>
              {errors.account && <p className="text-xs font-medium text-error">{errors.account}</p>}
            </div>
          </div>

          {/* Duration */}
          <div className="space-y-2">
            <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">Duration</label>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-1">
                <input
                  value={startMonth}
                  onChange={(e) => { setStartMonth(e.target.value); clearError("startMonth"); }}
                  className={cn(inputBase, errors.startMonth && inputError)}
                  placeholder="Start Month"
                  type="month"
                />
                {errors.startMonth && <p className="text-xs font-medium text-error">{errors.startMonth}</p>}
              </div>
              <div className="space-y-1">
                <input
                  value={endMonth}
                  onChange={(e) => { setEndMonth(e.target.value); clearError("endMonth"); }}
                  className={cn(inputBase, errors.endMonth && inputError)}
                  placeholder="End Month (Optional)"
                  type="month"
                />
                {errors.endMonth && <p className="text-xs font-medium text-error">{errors.endMonth}</p>}
              </div>
            </div>
          </div>

          {/* Description & Notes */}
          <div className="space-y-4">
            <div className="space-y-2">
              <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">Description</label>
              <input value={description} onChange={(e) => setDescription(e.target.value)} className={inputBase} placeholder="Internal reference name" type="text" />
            </div>
            <div className="space-y-2">
              <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">Notes</label>
              <textarea value={notes} onChange={(e) => setNotes(e.target.value)} className={cn(inputBase, "resize-none")} placeholder="Add any specific details or billing notes..." rows={3} />
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="p-8 border-t border-outline-variant/15 glass-nav flex items-center gap-4">
          <button
            onClick={handleSave}
            disabled={isSaving}
            className="flex-1 py-4 bg-primary-container text-on-primary font-bold rounded-lg shadow-ambient hover:opacity-90 transition-all flex items-center justify-center gap-2 disabled:opacity-60"
          >
            <span className="material-symbols-outlined text-sm">save</span>
            {isSaving ? "Saving..." : isEditing ? "Save Changes" : "Save Transaction"}
          </button>
          <button
            onClick={() => onOpenChange(false)}
            className="px-6 py-4 bg-secondary-container text-on-secondary-container font-medium rounded-lg hover:bg-surface-container-high transition-all"
          >
            Cancel
          </button>
        </div>
      </SheetContent>
    </Sheet>
  );
}
