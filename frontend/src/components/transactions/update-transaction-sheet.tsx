"use client";

import { useState } from "react";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import { formatCurrency } from "@/lib/currency";
import { useQuery } from "@tanstack/react-query";
import { clientApi } from "@/lib/api-client";
import { useAllCategoryGroups } from "@/hooks/use-categories";
import { useAllAccounts } from "@/hooks/use-accounts";
import { useUpdateTransaction } from "@/hooks/use-transactions";
import { useRecurrentTransactions } from "@/hooks/use-recurrent";
import type { PaginatedResponse, ApiTransaction } from "@/types/api";
import type { Transaction, RecurrentTransaction } from "@/types";
import { startOfMonth, endOfMonth, startOfWeek, endOfWeek, startOfQuarter, endOfQuarter, format } from "date-fns";

/** Get the cycle date range for a recurrent item's cadence given a reference date. */
function getCycleRange(cadence: string, refDate: Date): { start: string; end: string } {
  switch (cadence) {
    case "weekly":
      return { start: format(startOfWeek(refDate, { weekStartsOn: 1 }), "yyyy-MM-dd"), end: format(endOfWeek(refDate, { weekStartsOn: 1 }), "yyyy-MM-dd") };
    case "quarterly":
      return { start: format(startOfQuarter(refDate), "yyyy-MM-dd"), end: format(endOfQuarter(refDate), "yyyy-MM-dd") };
    case "yearly":
      return { start: `${refDate.getFullYear()}-01-01`, end: `${refDate.getFullYear()}-12-31` };
    default: // monthly
      return { start: format(startOfMonth(refDate), "yyyy-MM-dd"), end: format(endOfMonth(refDate), "yyyy-MM-dd") };
  }
}

interface UpdateTransactionSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  transaction: Transaction | null;
}

interface FormErrors {
  amount?: string;
  payee?: string;
  date?: string;
  account?: string;
}

type SheetView = "edit" | "recurrence-options" | "create-recurrent";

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

/* ─── Recurrence Options View ─── */
function RecurrenceOptionsView({
  onBack,
  onCreateNew,
  onClose,
  onLink,
  recurrentItems,
  takenIds,
}: {
  onBack: () => void;
  onCreateNew: () => void;
  onClose: () => void;
  onLink: (recurrentId: number) => void;
  recurrentItems: RecurrentTransaction[];
  takenIds: Set<number>;
}) {
  const [search, setSearch] = useState("");

  const filtered = recurrentItems.filter((rt) =>
    rt.merchant.toLowerCase().includes(search.toLowerCase())
  );

  function handleLink(rt: RecurrentTransaction) {
    onLink(rt.id);
    showSuccessToast("Transaction Linked", `Linked to "${rt.merchant}" recurring plan`);
  }

  return (
    <>
      {/* Header */}
      <div className="p-8 pb-4 space-y-4">
        <div className="flex justify-between items-center">
          <button
            onClick={onBack}
            className="flex items-center gap-2 text-on-surface-variant hover:text-on-surface transition-colors"
          >
            <span className="material-symbols-outlined text-lg">arrow_back</span>
            <span className="text-xs font-semibold uppercase tracking-widest">Back to Transaction Details</span>
          </button>
          <button
            onClick={onClose}
            className="w-10 h-10 rounded-full hover:bg-surface-container-low transition-colors flex items-center justify-center"
          >
            <span className="material-symbols-outlined text-on-surface-variant">close</span>
          </button>
        </div>
        <h2 className="text-2xl font-light tracking-tight text-on-surface">Recurrence Options</h2>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-8 pt-4 space-y-8">
        {/* Info Card */}
        <div className="bg-surface-container-low p-5 rounded-lg border border-outline-variant/15">
          <p className="text-sm text-on-surface-variant leading-relaxed">
            Set up this transaction to repeat automatically or link it to an existing recurring plan to keep your ledger organized.
          </p>
        </div>

        <div className="space-y-6">
          {/* Create New */}
          <div className="space-y-3">
            <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">
              New Plan
            </label>
            <button
              onClick={onCreateNew}
              className="w-full py-5 bg-surface-container-high text-on-surface font-medium rounded-xl hover:bg-surface-container transition-all flex items-center justify-center gap-3 border border-outline-variant/30 group"
            >
              <span className="material-symbols-outlined text-primary-container transition-transform group-hover:scale-110">
                add_circle
              </span>
              Create New Recurring Item
            </button>
          </div>

          {/* Link Existing */}
          <div className="space-y-3">
            <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">
              Link to Existing Recurring Item
            </label>
            <div className="relative mb-3">
              <span className="material-symbols-outlined absolute left-4 top-1/2 -translate-y-1/2 text-on-surface-variant text-lg">
                search
              </span>
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="w-full bg-surface-container-low border-none rounded-lg py-3 pl-12 pr-10 text-on-surface focus:ring-2 focus:ring-primary-container/10 transition-shadow placeholder:text-surface-dim text-sm outline-none"
                placeholder="Search recurring plans..."
                type="text"
              />
            </div>
            <div className="bg-surface-container-low rounded-xl overflow-hidden border border-outline-variant/15">
              {filtered.length === 0 ? (
                <div className="p-6 text-center text-sm text-on-surface-variant">
                  No recurring plans found
                </div>
              ) : (
                filtered.map((rt, i) => {
                  const taken = takenIds.has(rt.id);
                  return (
                    <div
                      key={rt.id}
                      onClick={() => !taken && handleLink(rt)}
                      className={cn(
                        "p-4 flex justify-between items-center transition-colors",
                        i < filtered.length - 1 && "border-b border-outline-variant/10",
                        taken ? "opacity-40 cursor-not-allowed" : "hover:bg-surface-container-high cursor-pointer"
                      )}
                    >
                      <div className="flex flex-col">
                        <span className="text-on-surface font-medium text-sm">{rt.merchant}</span>
                        <span className="text-[10px] text-on-surface-variant uppercase tracking-tight">
                          Every {rt.cadence} &bull; Next: {rt.nextBillingDate}
                        </span>
                        {taken && (
                          <span className="text-[10px] text-error font-medium mt-0.5">Already linked this cycle</span>
                        )}
                      </div>
                      <span className="text-on-surface font-semibold text-sm">
                        {formatCurrency(rt.amount)}
                      </span>
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Footer */}
      <div className="p-8 border-t border-outline-variant/15 glass-nav flex flex-col gap-3">
        <button
          onClick={onBack}
          className="w-full py-4 bg-secondary-container text-on-secondary-container font-medium rounded-lg hover:bg-surface-container-high transition-all"
        >
          Cancel
        </button>
      </div>
    </>
  );
}

/* ─── Create New Recurrent View ─── */
interface RecurrentErrors {
  merchant?: string;
  initialDate?: string;
  billingDate?: string;
  startMonth?: string;
  endMonth?: string;
}

function CreateRecurrentView({
  onBack,
  onClose,
  transaction,
  allCategories,
  allAccounts,
}: {
  onBack: () => void;
  onClose: () => void;
  transaction: Transaction;
  allCategories: { id: number; name: string }[];
  allAccounts: { id: number; name: string }[];
}) {
  const [merchant, setMerchant] = useState(transaction.payee);
  const [cadence, setCadence] = useState("Monthly");
  const [initialDate, setInitialDate] = useState(transaction.date);
  const [billingDate, setBillingDate] = useState("");
  const [lastDayOfMonth, setLastDayOfMonth] = useState(false);
  const [category, setCategory] = useState(transaction.category);
  const [account, setAccount] = useState(transaction.account);
  const [startMonth, setStartMonth] = useState("");
  const [endMonth, setEndMonth] = useState("");
  const [notes, setNotes] = useState(transaction.notes);
  const [errors, setErrors] = useState<RecurrentErrors>({});

  function clearError(field: keyof RecurrentErrors) {
    setErrors((prev) => ({ ...prev, [field]: undefined }));
  }

  function validate(): boolean {
    const newErrors: RecurrentErrors = {};

    if (!merchant.trim()) {
      newErrors.merchant = "Merchant name is required";
    }
    if (!initialDate) {
      newErrors.initialDate = "Initial date is required";
    }
    if (!billingDate.trim() && !lastDayOfMonth) {
      newErrors.billingDate = "Enter a billing date or enable last day of month";
    }
    if (!startMonth) {
      newErrors.startMonth = "Start month is required";
    }
    if (endMonth && startMonth && endMonth < startMonth) {
      newErrors.endMonth = "End month must be after start month";
    }

    setErrors(newErrors);

    if (Object.keys(newErrors).length > 0) {
      showErrorToast(Object.values(newErrors)[0]!);
      return false;
    }
    return true;
  }

  function handleSave() {
    if (!validate()) return;
    onClose();
    showSuccessToast("Recurrent transaction saved", `${merchant} — ${cadence}`);
  }

  const inputBase = "w-full bg-surface-container-low border-none rounded-lg p-4 text-sm text-on-surface focus:ring-2 focus:ring-primary-container/10 outline-none";
  const inputError = "ring-2 ring-error/30";

  return (
    <>
      {/* Header */}
      <div className="p-8 pb-4 space-y-4">
        <div className="flex justify-between items-center">
          <button
            onClick={onBack}
            className="flex items-center gap-2 text-on-surface-variant hover:text-on-surface transition-colors"
          >
            <span className="material-symbols-outlined text-lg">arrow_back</span>
            <span className="text-xs font-semibold uppercase tracking-widest">Back to Options</span>
          </button>
          <button
            onClick={onClose}
            className="w-10 h-10 rounded-full hover:bg-surface-container-low transition-colors flex items-center justify-center"
          >
            <span className="material-symbols-outlined text-on-surface-variant">close</span>
          </button>
        </div>
        <div>
          <h2 className="text-2xl font-bold tracking-tight text-on-surface">New Recurrent Transaction</h2>
          <p className="text-sm text-on-surface-variant mt-1">Configure your automated ledger entry.</p>
        </div>
      </div>

      {/* Form */}
      <div className="flex-1 overflow-y-auto p-8 pt-4 space-y-8">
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

        {/* Cadence & Initial Date */}
        <div className="grid grid-cols-2 gap-4">
          <div className="space-y-2">
            <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">Repeating Cadence</label>
            <select
              value={cadence}
              onChange={(e) => setCadence(e.target.value)}
              className={cn(inputBase, "appearance-none")}
            >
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
                <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 text-on-surface-variant text-sm pointer-events-none">
                  calendar_today
                </span>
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
              className={cn(
                "w-11 h-6 rounded-full relative transition-colors duration-200",
                lastDayOfMonth ? "bg-tertiary-fixed" : "bg-surface-dim"
              )}
            >
              <div
                className={cn(
                  "absolute top-1 left-1 w-4 h-4 rounded-full transition-transform duration-200 ease-in-out",
                  lastDayOfMonth
                    ? "translate-x-[18px] bg-on-tertiary-fixed"
                    : "translate-x-0 bg-on-surface-variant"
                )}
              />
            </button>
          </div>
        </div>

        {/* Category & Account */}
        <div className="grid grid-cols-2 gap-4">
          <div className="space-y-2">
            <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">Category</label>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className={cn(inputBase, "appearance-none")}
            >
              {allCategories.map((c) => (
                <option key={c.id} value={c.id}>{c.name}</option>
              ))}
            </select>
          </div>
          <div className="space-y-2">
            <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">Paid From</label>
            <select
              value={account}
              onChange={(e) => setAccount(e.target.value)}
              className={cn(inputBase, "appearance-none")}
            >
              {allAccounts.map((a) => (
                <option key={a.id} value={a.id}>{a.name}</option>
              ))}
            </select>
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

        {/* Notes */}
        <div className="space-y-2">
          <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">Notes</label>
          <textarea
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            className={cn(inputBase, "resize-none")}
            placeholder="Add any specific details or billing notes..."
            rows={3}
          />
        </div>
      </div>

      {/* Footer */}
      <div className="p-8 border-t border-outline-variant/15 glass-nav flex items-center gap-4">
        <button
          onClick={handleSave}
          className="flex-1 py-4 bg-primary-container text-on-primary font-medium rounded-lg hover:shadow-lg transition-all flex items-center justify-center gap-2"
        >
          <span className="material-symbols-outlined text-sm">save</span>
          Save Transaction
        </button>
        <button
          onClick={onBack}
          className="px-6 py-4 bg-secondary-container text-on-secondary-container font-medium rounded-lg hover:bg-surface-container-high transition-all"
        >
          Cancel
        </button>
      </div>
    </>
  );
}

/* ─── Main Update Transaction Sheet ─── */
export function UpdateTransactionSheet({ open, onOpenChange, transaction }: UpdateTransactionSheetProps) {
  const { data: categoryGroups = [] } = useAllCategoryGroups();
  const { data: accountsList = [] } = useAllAccounts();
  const { data: recurrentData } = useRecurrentTransactions({ page: -1 });
  const updateTransaction = useUpdateTransaction();

  // Fetch transactions linked to recurrents to determine which are "taken" this cycle
  const txDate = transaction?.date ? new Date(transaction.date + "T12:00:00") : new Date();
  const cycleMonth = format(startOfMonth(txDate), "yyyy-MM-dd");
  const cycleMonthEnd = format(endOfMonth(txDate), "yyyy-MM-dd");
  const { data: linkedTxData } = useQuery({
    queryKey: ["transactions", "linked-recurrents", cycleMonth],
    queryFn: () => clientApi.get<PaginatedResponse<ApiTransaction>>("/transactions", {
      params: { "recurrent_id[is_not_null]": "true", "date[ge]": cycleMonth, "date[le]": cycleMonthEnd, page: -1 },
    }),
    enabled: open,
  });

  const allCategories = categoryGroups.flatMap((g) => g.categories);
  const allAccounts = accountsList;
  const recurrentItems: RecurrentTransaction[] = (recurrentData?.items ?? []).map((rt) => ({
    id: rt.id,
    merchant: rt.merchant,
    cadence: rt.cadence as RecurrentTransaction["cadence"],
    nextBillingDate: rt.next_billing_date,
    amount: rt.expected_amount,
    currency: rt.currency,
    status: rt.status as RecurrentTransaction["status"],
    category: "",
    categoryId: rt.category_id,
    categoryGroup: "",
    account: "",
    accountId: rt.account_id,
    isIncome: false,
    description: rt.description ?? "",
    notes: rt.notes ?? "",
    lastDayOfMonth: rt.last_day_of_month,
    startMonth: rt.start_month ? rt.start_month.slice(0, 7) : null,
    endMonth: rt.end_month ? rt.end_month.slice(0, 7) : null,
  }));

  // Compute taken recurrent IDs: items already linked by another transaction this cycle
  // For non-monthly cadences, we do a per-item cycle check
  const takenIds = new Set<number>();
  if (linkedTxData?.items) {
    for (const tx of linkedTxData.items) {
      if (tx.recurrent_id && tx.id !== transaction?.id) {
        // For monthly (most common), the month query already scopes correctly
        // For other cadences, check the specific cycle range
        const rt = recurrentItems.find((r) => r.id === tx.recurrent_id);
        if (rt && rt.cadence !== "monthly") {
          const range = getCycleRange(rt.cadence, new Date(tx.date + "T12:00:00"));
          const txDateStr = transaction?.date ?? "";
          const myRange = getCycleRange(rt.cadence, new Date(txDateStr + "T12:00:00"));
          if (range.start === myRange.start) takenIds.add(tx.recurrent_id);
        } else if (tx.recurrent_id) {
          takenIds.add(tx.recurrent_id);
        }
      }
    }
  }

  const initialLinkedId = transaction?.recurrentId ?? null;

  const [view, setView] = useState<SheetView>("edit");
  const [type, setType] = useState<"expense" | "income">(transaction && transaction.amount >= 0 ? "income" : "expense");
  const [amount, setAmount] = useState(transaction ? String(Math.abs(transaction.amount)) : "");
  const [date, setDate] = useState(transaction?.date ?? "");
  const [payee, setPayee] = useState(transaction?.payee ?? "");
  const [category, setCategory] = useState(transaction?.categoryId ? String(transaction.categoryId) : "");
  const [account, setAccount] = useState(transaction?.accountId ? String(transaction.accountId) : "");
  const [notes, setNotes] = useState(transaction?.notes ?? "");
  const [errors, setErrors] = useState<FormErrors>({});
  const [linkedRecurrentId, setLinkedRecurrentId] = useState<number | null>(initialLinkedId);

  const linkedRecurrent = linkedRecurrentId
    ? recurrentItems.find((rt) => rt.id === linkedRecurrentId) ?? null
    : null;

  function handleLink(recurrentId: number) {
    setLinkedRecurrentId(recurrentId);
    setView("edit");
  }

  function handleUnlink() {
    setLinkedRecurrentId(null);
    showSuccessToast("Unlinked", "Transaction is no longer recurring");
  }

  function validate(): boolean {
    const newErrors: FormErrors = {};
    const parsed = parseFloat(amount);
    if (!amount || isNaN(parsed) || parsed <= 0) newErrors.amount = "Enter a valid amount";
    if (!payee.trim()) newErrors.payee = "Payee is required";
    if (!date) newErrors.date = "Date is required";
    if (!account) newErrors.account = "Account is required";
    setErrors(newErrors);
    if (Object.keys(newErrors).length > 0) {
      showErrorToast(Object.values(newErrors)[0]!);
      return false;
    }
    return true;
  }

  function handleSave() {
    if (!validate()) return;
    if (!transaction) return;
    const parsed = parseFloat(amount);
    updateTransaction.mutate(
      {
        id: transaction.id,
        date,
        payee: payee.trim(),
        amount: type === "expense" ? -parsed : parsed,
        currency: "USD",
        notes: notes.trim(),
        account_id: account ? Number(account) : null,
        category_id: category ? Number(category) : null,
        recurrent_id: linkedRecurrentId,
      },
      {
        onSuccess: () => {
          onOpenChange(false);
          showSuccessToast("Transaction Updated", `${formatCurrency(parsed)} — ${payee}`);
        },
        onError: () => showErrorToast("Failed to update transaction"),
      },
    );
  }

  function handleClose() {
    onOpenChange(false);
    setView("edit");
  }

  return (
    <Sheet open={open && !!transaction} onOpenChange={(v) => { if (!v) handleClose(); else onOpenChange(v); }}>
      <SheetContent side="right" showCloseButton={false} className="w-full max-w-md bg-surface-container-lowest p-0 flex flex-col border-l border-outline-variant/15">

        {/* ─── Recurrence Options View ─── */}
        {transaction && view === "recurrence-options" && (
          <RecurrenceOptionsView
            onBack={() => setView("edit")}
            onCreateNew={() => setView("create-recurrent")}
            onClose={handleClose}
            onLink={handleLink}
            recurrentItems={recurrentItems}
            takenIds={takenIds}
          />
        )}

        {/* ─── Create Recurrent View ─── */}
        {transaction && view === "create-recurrent" && (
          <CreateRecurrentView
            onBack={() => setView("recurrence-options")}
            onClose={handleClose}
            transaction={transaction}
            allCategories={allCategories}
            allAccounts={allAccounts}
          />
        )}

        {/* ─── Edit Transaction View ─── */}
        {transaction && view === "edit" && (
          <>
            <SheetHeader className="p-8 pb-4 flex flex-row justify-between items-center space-y-0">
              <SheetTitle className="text-2xl font-light tracking-tight text-on-surface">
                Edit Transaction
              </SheetTitle>
              <button
                onClick={handleClose}
                className="w-10 h-10 rounded-full hover:bg-surface-container-low transition-colors flex items-center justify-center"
              >
                <span className="material-symbols-outlined text-on-surface-variant">close</span>
              </button>
            </SheetHeader>

            <div className="flex-1 overflow-y-auto p-8 pt-4 space-y-8">
              {/* Amount */}
              <div className="space-y-4">
                <div className="flex justify-between items-center">
                  <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">Amount</label>
                  <div className="flex items-center gap-2">
                    <div className="flex bg-surface-container-low rounded-lg p-1">
                      <button
                        onClick={() => setType("expense")}
                        className={cn(
                          "px-3 py-1 rounded text-xs font-medium transition-all",
                          type === "expense" ? "bg-surface-container-lowest shadow-sm text-on-surface" : "text-on-surface-variant hover:text-on-surface"
                        )}
                      >Money Out</button>
                      <button
                        onClick={() => setType("income")}
                        className={cn(
                          "px-3 py-1 rounded text-xs font-medium transition-all",
                          type === "income" ? "bg-surface-container-lowest shadow-sm text-on-surface" : "text-on-surface-variant hover:text-on-surface"
                        )}
                      >Money In</button>
                    </div>
                    <select className="bg-surface-container-low border-none rounded-lg py-1 px-3 text-xs font-medium text-on-surface outline-none">
                      <option>USD</option><option>EUR</option><option>COP</option>
                    </select>
                  </div>
                </div>
                <div className="relative group">
                  <div className="absolute left-4 top-1/2 -translate-y-1/2 text-2xl font-light text-on-surface-variant group-focus-within:text-on-surface transition-colors">$</div>
                  <input
                    value={amount}
                    onChange={(e) => { setAmount(e.target.value); setErrors((p) => ({ ...p, amount: undefined })); }}
                    className={cn(
                      "w-full bg-surface-container-low border-none rounded-lg py-6 pl-10 pr-6 text-3xl font-light tracking-tighter text-on-surface focus:ring-2 focus:ring-primary-container/5 transition-all placeholder:text-surface-dim outline-none",
                      errors.amount && "ring-2 ring-error/30"
                    )}
                    placeholder="0.00" type="text" inputMode="decimal"
                  />
                </div>
                {errors.amount && <p className="text-xs font-medium text-error">{errors.amount}</p>}
              </div>

              {/* Date & Payee */}
              <div className="space-y-6">
                <div className="space-y-2">
                  <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">Date</label>
                  <div className="relative">
                    <input value={date} onChange={(e) => { setDate(e.target.value); setErrors((p) => ({ ...p, date: undefined })); }}
                      className={cn("w-full bg-surface-container-low border-none rounded-lg p-4 pr-12 text-on-surface focus:ring-2 focus:ring-primary-container/10 transition-shadow outline-none [&::-webkit-calendar-picker-indicator]:opacity-0 [&::-webkit-calendar-picker-indicator]:absolute [&::-webkit-calendar-picker-indicator]:right-0 [&::-webkit-calendar-picker-indicator]:w-12 [&::-webkit-calendar-picker-indicator]:h-full [&::-webkit-calendar-picker-indicator]:cursor-pointer", errors.date && "ring-2 ring-error/30")}
                      type="date" />
                    <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 text-on-surface-variant pointer-events-none">calendar_today</span>
                  </div>
                  {errors.date && <p className="text-xs font-medium text-error">{errors.date}</p>}
                </div>
                <div className="space-y-2">
                  <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">Payee</label>
                  <div className="relative">
                    <input value={payee} onChange={(e) => { setPayee(e.target.value); setErrors((p) => ({ ...p, payee: undefined })); }}
                      className={cn(
                        "w-full bg-surface-container-low border-none rounded-lg p-4 text-on-surface focus:ring-2 focus:ring-primary-container/10 transition-shadow placeholder:text-surface-dim outline-none",
                        errors.payee && "ring-2 ring-error/30"
                      )}
                      placeholder="Where did it go?" type="text" />
                    <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 text-on-surface-variant pointer-events-none">store</span>
                  </div>
                  {errors.payee && <p className="text-xs font-medium text-error">{errors.payee}</p>}
                </div>
              </div>

              {/* Category & Account */}
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">Category</label>
                  <select value={category} onChange={(e) => setCategory(e.target.value)}
                    className="w-full bg-surface-container-low border-none rounded-lg p-4 text-on-surface focus:ring-2 focus:ring-primary-container/10 appearance-none outline-none">
                    <option value="">Select...</option>
                    {allCategories.map((c) => (<option key={c.id} value={c.id}>{c.name}</option>))}
                  </select>
                </div>
                <div className="space-y-2">
                  <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">Account</label>
                  <select value={account} onChange={(e) => { setAccount(e.target.value); setErrors((p) => ({ ...p, account: undefined })); }}
                    className={cn("w-full bg-surface-container-low border-none rounded-lg p-4 text-on-surface focus:ring-2 focus:ring-primary-container/10 appearance-none outline-none", errors.account && "ring-2 ring-error/30")}>
                    <option value="">Select...</option>
                    {allAccounts.map((a) => (<option key={a.id} value={a.id}>{a.name}</option>))}
                  </select>
                  {errors.account && <p className="text-xs font-medium text-error">{errors.account}</p>}
                </div>
              </div>

              {/* Recurrence Section */}
              <div className="pt-2 border-t border-outline-variant/15 space-y-3">
                {linkedRecurrent ? (
                  <>
                    <div className="bg-surface-container-low p-4 rounded-xl flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <div className="w-9 h-9 rounded-lg bg-tertiary-fixed/20 flex items-center justify-center">
                          <span className="material-symbols-outlined text-on-tertiary-fixed-variant text-lg">autorenew</span>
                        </div>
                        <div>
                          <p className="text-sm font-semibold text-on-surface">{linkedRecurrent.merchant}</p>
                          <p className="text-[10px] text-on-surface-variant uppercase tracking-tight">
                            {linkedRecurrent.cadence} &bull; {linkedRecurrent.category}
                          </p>
                        </div>
                      </div>
                      <button
                        onClick={handleUnlink}
                        className="text-xs font-bold text-error hover:underline transition-all"
                      >
                        Unlink
                      </button>
                    </div>
                    <p className="text-[10px] text-on-surface-variant">
                      Linked to a recurring plan. Payee and category remain editable.
                    </p>
                  </>
                ) : (
                  <button
                    onClick={() => setView("recurrence-options")}
                    className="w-full py-4 bg-primary-container text-on-primary font-medium rounded-lg hover:shadow-lg transition-all flex items-center justify-center gap-2"
                  >
                    <span className="material-symbols-outlined text-sm">autorenew</span>
                    Convert to recurrent item
                  </button>
                )}
              </div>

              {/* Notes */}
              <div className="space-y-2">
                <label className="text-xs font-semibold uppercase tracking-widest text-on-surface-variant">Notes</label>
                <textarea value={notes} onChange={(e) => setNotes(e.target.value)}
                  className="w-full bg-surface-container-low border-none rounded-lg p-4 text-on-surface focus:ring-2 focus:ring-primary-container/10 transition-shadow resize-none placeholder:text-surface-dim outline-none"
                  placeholder="Add some context to this transaction..." rows={3} />
              </div>
            </div>

            {/* Footer */}
            <div className="p-8 border-t border-outline-variant/15 glass-nav flex flex-col gap-3">
              <button onClick={handleSave}
                className="w-full py-4 bg-primary-container text-on-primary font-medium rounded-lg hover:shadow-lg transition-all flex items-center justify-center gap-2">
                <span className="material-symbols-outlined text-sm">save</span>
                Save Changes
              </button>
              <button onClick={handleClose}
                className="w-full py-4 bg-secondary-container text-on-secondary-container font-medium rounded-lg hover:bg-surface-container-high transition-all">
                Cancel
              </button>
            </div>
          </>
        )}

      </SheetContent>
    </Sheet>
  );
}
