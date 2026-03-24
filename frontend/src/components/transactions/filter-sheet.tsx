"use client";

import { useState } from "react";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { cn } from "@/lib/utils";
import { useAllCategoryGroups } from "@/hooks/use-categories";
import { useAllAccounts } from "@/hooks/use-accounts";
import type { CategoryGroup } from "@/types";

export interface TransactionFilterValues {
  payee?: string;
  category_id?: number;
  account_id?: number;
  is_income?: boolean | null;
  amount_min?: number;
  amount_max?: number;
}

interface FilterSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onApply: (filters: TransactionFilterValues) => void;
  current?: TransactionFilterValues;
}

export function FilterSheet({ open, onOpenChange, onApply, current }: FilterSheetProps) {
  const { data: categoryGroups = [] } = useAllCategoryGroups();
  const { data: accounts = [] } = useAllAccounts();

  const [payee, setPayee] = useState(current?.payee ?? "");
  const [categoryId, setCategoryId] = useState(current?.category_id ? String(current.category_id) : "");
  const [accountId, setAccountId] = useState(current?.account_id ? String(current.account_id) : "");
  const [txType, setTxType] = useState<"all" | "income" | "expense">(
    current?.is_income === true ? "income" : current?.is_income === false ? "expense" : "all"
  );
  const [amountMin, setAmountMin] = useState(current?.amount_min ? String(current.amount_min) : "");
  const [amountMax, setAmountMax] = useState(current?.amount_max ? String(current.amount_max) : "");

  function handleReset() {
    setPayee("");
    setCategoryId("");
    setAccountId("");
    setTxType("all");
    setAmountMin("");
    setAmountMax("");
    onApply({});
    onOpenChange(false);
  }

  function handleApply() {
    const filters: TransactionFilterValues = {};
    if (payee.trim()) filters.payee = payee.trim();
    if (categoryId) filters.category_id = Number(categoryId);
    if (accountId) filters.account_id = Number(accountId);
    if (txType === "income") filters.is_income = true;
    if (txType === "expense") filters.is_income = false;
    const min = parseFloat(amountMin);
    const max = parseFloat(amountMax);
    if (!isNaN(min)) filters.amount_min = min;
    if (!isNaN(max)) filters.amount_max = max;
    onApply(filters);
    onOpenChange(false);
  }

  const allCategories = categoryGroups.flatMap((g: CategoryGroup) => g.categories);
  const inputClass = "w-full bg-surface-container-low border-none rounded-lg p-3.5 text-sm text-on-surface focus:ring-2 focus:ring-primary-container/10 outline-none transition-all";

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent side="right" showCloseButton={false} className="w-full max-w-sm bg-surface-container-lowest p-0 flex flex-col border-l border-outline-variant/15">
        <SheetHeader className="p-8 border-b border-outline-variant/10 flex flex-row justify-between items-center space-y-0">
          <div>
            <SheetTitle className="text-xl font-bold text-on-surface">
              Filter Transactions
            </SheetTitle>
            <p className="text-on-surface-variant text-sm">Narrow down your results</p>
          </div>
          <button
            onClick={() => onOpenChange(false)}
            className="w-10 h-10 rounded-full hover:bg-surface-container-low flex items-center justify-center transition-colors"
          >
            <span className="material-symbols-outlined">close</span>
          </button>
        </SheetHeader>

        <div className="flex-1 overflow-y-auto p-8 space-y-6">
          {/* Payee */}
          <div className="space-y-2">
            <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">Payee</label>
            <div className="relative">
              <input
                value={payee}
                onChange={(e) => setPayee(e.target.value)}
                className={inputClass}
                placeholder="Search by name..."
                type="text"
              />
              <span className="material-symbols-outlined absolute right-3.5 top-1/2 -translate-y-1/2 text-on-surface-variant/50 text-sm pointer-events-none">search</span>
            </div>
          </div>

          {/* Type */}
          <div className="space-y-2">
            <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">Type</label>
            <div className="grid grid-cols-3 gap-2">
              {(["all", "income", "expense"] as const).map((opt) => (
                <button
                  key={opt}
                  onClick={() => setTxType(opt)}
                  className={cn(
                    "px-3 py-2.5 rounded-lg text-xs font-bold uppercase tracking-wider transition-colors",
                    txType === opt
                      ? "bg-primary-container text-on-primary"
                      : "bg-surface-container-low text-on-surface-variant hover:bg-surface-container-high"
                  )}
                >
                  {opt}
                </button>
              ))}
            </div>
          </div>

          {/* Category */}
          <div className="space-y-2">
            <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">Category</label>
            <div className="relative">
              <select
                value={categoryId}
                onChange={(e) => setCategoryId(e.target.value)}
                className={cn(inputClass, "appearance-none cursor-pointer")}
              >
                <option value="">All categories</option>
                {allCategories.map((c) => (
                  <option key={c.id} value={String(c.id)}>{c.name}</option>
                ))}
              </select>
              <span className="material-symbols-outlined absolute right-3.5 top-1/2 -translate-y-1/2 text-on-surface-variant/50 text-sm pointer-events-none">expand_more</span>
            </div>
          </div>

          {/* Account */}
          <div className="space-y-2">
            <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">Account</label>
            <div className="relative">
              <select
                value={accountId}
                onChange={(e) => setAccountId(e.target.value)}
                className={cn(inputClass, "appearance-none cursor-pointer")}
              >
                <option value="">All accounts</option>
                {accounts.map((a) => (
                  <option key={a.id} value={String(a.id)}>{a.name}</option>
                ))}
              </select>
              <span className="material-symbols-outlined absolute right-3.5 top-1/2 -translate-y-1/2 text-on-surface-variant/50 text-sm pointer-events-none">expand_more</span>
            </div>
          </div>

          {/* Amount Range */}
          <div className="space-y-2">
            <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">Amount Range</label>
            <div className="grid grid-cols-2 gap-3">
              <div className="relative">
                <div className="absolute left-3.5 top-1/2 -translate-y-1/2 text-on-surface-variant/50 text-sm">$</div>
                <input
                  value={amountMin}
                  onChange={(e) => setAmountMin(e.target.value.replace(/[^0-9.]/g, ""))}
                  className={cn(inputClass, "pl-7")}
                  placeholder="Min"
                  type="text"
                  inputMode="decimal"
                />
              </div>
              <div className="relative">
                <div className="absolute left-3.5 top-1/2 -translate-y-1/2 text-on-surface-variant/50 text-sm">$</div>
                <input
                  value={amountMax}
                  onChange={(e) => setAmountMax(e.target.value.replace(/[^0-9.]/g, ""))}
                  className={cn(inputClass, "pl-7")}
                  placeholder="Max"
                  type="text"
                  inputMode="decimal"
                />
              </div>
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="p-8 border-t border-outline-variant/10 grid grid-cols-2 gap-4">
          <button
            onClick={handleReset}
            className="py-3 px-4 rounded-lg bg-secondary-container text-on-secondary-container font-semibold text-sm hover:opacity-80 transition-opacity"
          >
            Reset
          </button>
          <button
            onClick={handleApply}
            className="py-3 px-4 rounded-lg bg-primary-container text-on-primary font-semibold text-sm shadow-ambient hover:opacity-95 active:scale-[0.98] transition-all"
          >
            Apply Filters
          </button>
        </div>
      </SheetContent>
    </Sheet>
  );
}
