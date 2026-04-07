"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import { useAllCategoryGroups } from "@/hooks/use-categories";
import { useAllAccounts } from "@/hooks/use-accounts";
import { useCreateRecurrent, useUpdateRecurrent } from "@/hooks/use-recurrent";
import { formatCurrency } from "@/lib/currency";
import { endOfMonth, format } from "date-fns";
import type { RecurrentTransaction } from "@/types";

interface RecurrentItemSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  item?: RecurrentTransaction | null;
  /**
   * When `true`, all inputs are disabled and the Save button is hidden.
   * Pages should pass `readOnly={!canUpdateRecurrent}` for the edit instance
   * so users without update permission can still inspect the record without
   * walking into a 403.
   */
  readOnly?: boolean;
}

interface FormErrors {
  merchant?: string;
  anchorDate?: string;
  category?: string;
  account?: string;
  startDate?: string;
  endDate?: string;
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

function showErrorToast(title: string, message: string) {
  toast.custom(() => (
    <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-error">
      <div className="w-10 h-10 bg-error-container rounded-lg flex items-center justify-center shrink-0">
        <span className="material-symbols-outlined text-on-error-container font-bold">error</span>
      </div>
      <div className="flex flex-col">
        <p className="text-on-surface font-bold text-sm tracking-tight">{title}</p>
        <p className="text-on-surface-variant text-xs font-medium">{message}</p>
      </div>
    </div>
  ), { position: "bottom-left", duration: 4000 });
}

export function RecurrentItemSheet({ open, onOpenChange, item, readOnly = false }: RecurrentItemSheetProps) {
  const { t } = useTranslation();
  const isEditing = !!item;
  // Read-only only applies in edit mode — create is gated by canCreateRecurrent
  // at the page level (the trigger is hidden).
  const isReadOnly = readOnly && isEditing;
  const { data: categoryGroups = [] } = useAllCategoryGroups();
  const { data: accounts = [] } = useAllAccounts();
  const createRecurrent = useCreateRecurrent();
  const updateRecurrent = useUpdateRecurrent();
  const isSaving = createRecurrent.isPending || updateRecurrent.isPending;

  const [merchant, setMerchant] = useState(item?.merchant ?? "");
  const [expectedAmount, setExpectedAmount] = useState(item ? String(Math.abs(item.amount)) : "");
  const [cadence, setCadence] = useState(item ? item.cadence.charAt(0).toUpperCase() + item.cadence.slice(1) : "Monthly");
  const [anchorDate, setAnchorDate] = useState(item?.anchorDate ?? "");
  const [lastDayToggle, setLastDayToggle] = useState(false);
  const [category, setCategory] = useState(item?.categoryId ? String(item.categoryId) : "");
  const [account, setAccount] = useState(item?.accountId ? String(item.accountId) : "");
  const [startDate, setStartDate] = useState(item?.startDate ?? "");
  const [endDate, setEndDate] = useState(item?.endDate ?? "");
  const [description, setDescription] = useState(item?.description ?? "");
  const [notes, setNotes] = useState(item?.notes ?? "");
  const [errors, setErrors] = useState<FormErrors>({});

  const allCategories = categoryGroups.flatMap((g: { categories: { id: number; name: string }[] }) => g.categories);

  function clearError(field: keyof FormErrors) {
    setErrors((prev) => ({ ...prev, [field]: undefined }));
  }

  function validate(): boolean {
    const newErrors: FormErrors = {};
    if (!merchant.trim()) newErrors.merchant = t("recurrent.sheet.merchantRequired");
    const parsedAmount = parseFloat(expectedAmount);
    if (!expectedAmount || isNaN(parsedAmount) || parsedAmount <= 0) newErrors.merchant = newErrors.merchant || t("recurrent.sheet.validAmount");
    if (!anchorDate) newErrors.anchorDate = t("recurrent.sheet.anchorRequired");
    if (!category) newErrors.category = t("common.category");
    if (!account) newErrors.account = t("common.account");
    if (!startDate) newErrors.startDate = t("recurrent.sheet.startRequired");
    if (endDate && startDate && endDate < startDate) newErrors.endDate = t("recurrent.sheet.endAfterStart");

    setErrors(newErrors);
    if (Object.keys(newErrors).length > 0) {
      showErrorToast(t("common.validationError"), Object.values(newErrors)[0]!);
      return false;
    }
    return true;
  }

  function handleSave() {
    if (!validate()) return;
    const payload = {
      merchant: merchant.trim(),
      cadence: cadence.toLowerCase(),
      anchor_date: anchorDate,
      expected_amount: parseFloat(expectedAmount),
      currency: "USD",
      status: "active",
      category_id: category ? Number(category) : null,
      account_id: account ? Number(account) : null,
      description: description.trim(),
      notes: notes.trim(),
      start_date: startDate || null,
      end_date: endDate || null,
    };
    const callbacks = {
      onSuccess: () => {
        onOpenChange(false);
        showSuccessToast(
          isEditing ? t("recurrent.sheet.updated") : t("recurrent.sheet.created"),
          `${merchant} — ${cadence}`
        );
      },
      onError: () => showErrorToast(t("common.validationError"), t("recurrent.sheet.saveFailed")),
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
              {isEditing ? t("recurrent.sheet.editTitle") : t("recurrent.sheet.createTitle")}
            </SheetTitle>
            <p className="text-sm text-on-surface-variant mt-1">
              {t("recurrent.sheet.configureEntry")}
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
          {isReadOnly && (
            <div className="flex items-start gap-3 rounded-lg bg-surface-container-low px-4 py-3 text-xs text-on-surface-variant">
              <span className="material-symbols-outlined text-base">lock</span>
              <span>{t("common.readOnly")}</span>
            </div>
          )}
          {/* Linked Transactions (edit only) — requires dedicated API endpoint */}
          {isEditing && (() => {
            const linked: { id: number; date: string; account: string; amount: number; isIncome: boolean }[] = [];
            if (linked.length === 0) return null;
            return (
              <div className="bg-surface-container-low p-5 rounded-xl space-y-4">
                <div className="flex items-center gap-2">
                  <span className="material-symbols-outlined text-on-tertiary-fixed-variant text-lg">link</span>
                  <span className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">
                    {t("recurrent.sheet.linkedTransactions")} ({linked.length})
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
                          {t("recurrent.sheet.expected")} {formatCurrency(parseFloat(expectedAmount) || 0)}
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
                      <span className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">{t("recurrent.sheet.variance")}</span>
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
            <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">{t("recurrent.sheet.merchantName")}</label>
            <input
              value={merchant}
              onChange={(e) => { setMerchant(e.target.value); clearError("merchant"); }}
              className={cn(inputBase, errors.merchant && inputError, isReadOnly && "opacity-70 cursor-not-allowed")}
              placeholder={t("recurrent.sheet.merchantPlaceholder")}
              type="text"
              disabled={isReadOnly}
            />
            {errors.merchant && <p className="text-xs font-medium text-error">{errors.merchant}</p>}
          </div>

          {/* Expected Amount */}
          <div className="space-y-2">
            <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">{t("recurrent.sheet.expectedAmount")}</label>
            <div className="relative">
              <div className="absolute left-4 top-1/2 -translate-y-1/2 text-lg font-light text-on-surface-variant">$</div>
              <input
                value={expectedAmount}
                onChange={(e) => setExpectedAmount(e.target.value.replace(/[^0-9.]/g, ""))}
                className={cn(inputBase + " pl-8", isReadOnly && "opacity-70 cursor-not-allowed")}
                placeholder="0.00"
                type="text"
                inputMode="decimal"
                disabled={isReadOnly}
              />
            </div>
          </div>

          {/* Cadence & Initial Date */}
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">{t("recurrent.sheet.repeatingCadence")}</label>
              <select
                value={cadence}
                onChange={(e) => setCadence(e.target.value)}
                className={cn(inputBase, "appearance-none", isReadOnly && "opacity-70 cursor-not-allowed")}
                disabled={isReadOnly}
              >
                <option value="Weekly">{t("common.weekly")}</option>
                <option value="Monthly">{t("common.monthly")}</option>
                <option value="Quarterly">{t("common.quarterly")}</option>
                <option value="Yearly">{t("common.yearly")}</option>
              </select>
            </div>
            <div className="space-y-2">
              <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">{t("recurrent.sheet.anchorDate")}</label>
              <input
                value={anchorDate}
                onChange={(e) => { setAnchorDate(e.target.value); setLastDayToggle(false); clearError("anchorDate"); }}
                className={cn(inputBase, errors.anchorDate && inputError, isReadOnly && "opacity-70 cursor-not-allowed")}
                type="date"
                disabled={lastDayToggle || isReadOnly}
              />
              {errors.anchorDate && <p className="text-xs font-medium text-error">{errors.anchorDate}</p>}
            </div>
          </div>

          {/* Last day of month shortcut */}
          <div className="flex items-center justify-between p-4 bg-surface-container-low rounded-xl">
            <div className="flex flex-col">
              <span className="text-sm font-semibold text-on-surface">{t("recurrent.sheet.lastDayOfMonth")}</span>
              <span className="text-xs text-on-surface-variant">{t("recurrent.sheet.lastDayHelp")}</span>
            </div>
            <button
              onClick={() => {
                const next = !lastDayToggle;
                setLastDayToggle(next);
                if (next) {
                  setAnchorDate(format(endOfMonth(new Date()), "yyyy-MM-dd"));
                  clearError("anchorDate");
                }
              }}
              disabled={isReadOnly}
              className={cn("w-11 h-6 rounded-full relative transition-colors duration-200", lastDayToggle ? "bg-tertiary-fixed" : "bg-surface-dim", isReadOnly && "opacity-70 cursor-not-allowed")}
            >
              <div className={cn("absolute top-1 left-1 w-4 h-4 rounded-full transition-transform duration-200 ease-in-out", lastDayToggle ? "translate-x-[18px] bg-on-tertiary-fixed" : "translate-x-0 bg-on-surface-variant")} />
            </button>
          </div>

          {/* Category & Account */}
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">{t("common.category")}</label>
              <select
                value={category}
                onChange={(e) => { setCategory(e.target.value); clearError("category"); }}
                className={cn(inputBase, "appearance-none", errors.category && inputError, isReadOnly && "opacity-70 cursor-not-allowed")}
                disabled={isReadOnly}
              >
                <option value="">{t("common.select")}</option>
                {allCategories.map((c: { id: number; name: string }) => (<option key={c.id} value={c.id}>{c.name}</option>))}
              </select>
              {errors.category && <p className="text-xs font-medium text-error">{errors.category}</p>}
            </div>
            <div className="space-y-2">
              <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">{t("recurrent.sheet.paidFrom")}</label>
              <select
                value={account}
                onChange={(e) => { setAccount(e.target.value); clearError("account"); }}
                className={cn(inputBase, "appearance-none", errors.account && inputError, isReadOnly && "opacity-70 cursor-not-allowed")}
                disabled={isReadOnly}
              >
                <option value="">{t("common.select")}</option>
                {accounts.map((a: { id: number; name: string }) => (<option key={a.id} value={a.id}>{a.name}</option>))}
              </select>
              {errors.account && <p className="text-xs font-medium text-error">{errors.account}</p>}
            </div>
          </div>

          {/* Duration */}
          <div className="space-y-2">
            <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">{t("recurrent.sheet.duration")}</label>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-1">
                <input
                  value={startDate}
                  onChange={(e) => { setStartDate(e.target.value); clearError("startDate"); }}
                  className={cn(inputBase, errors.startDate && inputError, isReadOnly && "opacity-70 cursor-not-allowed")}
                  placeholder={t("recurrent.sheet.startDate")}
                  type="date"
                  disabled={isReadOnly}
                />
                {errors.startDate && <p className="text-xs font-medium text-error">{errors.startDate}</p>}
              </div>
              <div className="space-y-1">
                <input
                  value={endDate}
                  onChange={(e) => { setEndDate(e.target.value); clearError("endDate"); }}
                  className={cn(inputBase, errors.endDate && inputError, isReadOnly && "opacity-70 cursor-not-allowed")}
                  placeholder={t("recurrent.sheet.endDateOptional")}
                  type="date"
                  disabled={isReadOnly}
                />
                {errors.endDate && <p className="text-xs font-medium text-error">{errors.endDate}</p>}
              </div>
            </div>
          </div>

          {/* Description & Notes */}
          <div className="space-y-4">
            <div className="space-y-2">
              <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">{t("recurrent.sheet.descriptionLabel")}</label>
              <input
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                className={cn(inputBase, isReadOnly && "opacity-70 cursor-not-allowed")}
                placeholder={t("recurrent.sheet.descriptionPlaceholder")}
                type="text"
                disabled={isReadOnly}
              />
            </div>
            <div className="space-y-2">
              <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">{t("common.notes")}</label>
              <textarea
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                className={cn(inputBase, "resize-none", isReadOnly && "opacity-70 cursor-not-allowed")}
                placeholder={t("recurrent.sheet.notesPlaceholder")}
                rows={3}
                disabled={isReadOnly}
              />
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="p-8 border-t border-outline-variant/15 glass-nav flex items-center gap-4">
          {!isReadOnly && (
            <button
              onClick={handleSave}
              disabled={isSaving}
              className="flex-1 py-4 bg-primary-container text-on-primary font-bold rounded-lg shadow-ambient hover:opacity-90 transition-all flex items-center justify-center gap-2 disabled:opacity-60"
            >
              <span className="material-symbols-outlined text-sm">save</span>
              {isSaving ? t("common.saving") : isEditing ? t("recurrent.sheet.saveChanges") : t("recurrent.sheet.saveTransaction")}
            </button>
          )}
          <button
            onClick={() => onOpenChange(false)}
            className={cn(
              "px-6 py-4 bg-secondary-container text-on-secondary-container font-medium rounded-lg hover:bg-surface-container-high transition-all",
              isReadOnly && "flex-1"
            )}
          >
            {isReadOnly ? t("common.close") : t("common.cancel")}
          </button>
        </div>
      </SheetContent>
    </Sheet>
  );
}
