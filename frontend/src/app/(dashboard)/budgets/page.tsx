"use client";

import { Fragment, useState, useRef } from "react";
import { useTranslation } from "react-i18next";
import { startOfMonth, format, parseISO } from "date-fns";
import type { BudgetGroup } from "@/types";
import { Dialog, DialogContent } from "@/components/ui/dialog";
import { useBudgetsForDisplay, useBudgetSuggestions, useCopyBudget, useCreateBudget, useUpdateBudget, useClearBudgets, useMoveBudget } from "@/hooks/use-budgets";
import { useSettings } from "@/providers/user-settings-provider";
import { usePermissions } from "@/hooks/use-permissions";

import { TableSkeleton, QueryError } from "@/components/shared/page-skeleton";
import { EmptyState } from "@/components/shared/empty-state";
import { formatCurrency } from "@/lib/currency";
import { cn } from "@/lib/utils";
import { toast } from "sonner";
import { MonthNavigator } from "@/components/shared/month-navigator";
import { MonthPicker } from "@/components/shared/month-picker";
import { useBudgetPeriodsWindow } from "@/hooks/use-budget-periods";
import { findCurrentPeriod, getAdjacentPeriod, formatPeriodLabel } from "@/lib/period-utils";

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

/* ─── Period Picker (for non-monthly copy dialog) ─── */
function PeriodPicker({ periods, value, onChange, periodType, placeholder }: {
  periods: import("@/lib/period-utils").BudgetPeriod[];
  value: string | null;
  onChange: (v: string) => void;
  periodType: string;
  placeholder: string;
}) {
  const [open, setOpen] = useState(false);
  const selectedLabel = value
    ? formatPeriodLabel(
        periods.find((p) => p.periodStart === value) ?? { periodStart: value, periodEnd: value },
        periodType as import("@/types").BudgetPeriodType,
      )
    : null;

  return (
    <div className="relative">
      <button
        type="button"
        onClick={() => setOpen(!open)}
        className={cn(
          "w-full flex items-center justify-between px-4 py-3 rounded-lg text-sm font-medium transition-all",
          "bg-surface-container-low hover:bg-surface-container-high",
          value ? "text-on-surface" : "text-on-surface-variant/60",
        )}
      >
        <span>{selectedLabel ?? placeholder}</span>
        <span className="material-symbols-outlined text-[16px] text-on-surface-variant">expand_more</span>
      </button>
      {open && (
        <>
          <div className="fixed inset-0 z-40" onClick={() => setOpen(false)} />
          <div className="absolute top-full left-0 right-0 mt-1 z-50 bg-surface-container-lowest rounded-xl shadow-[0px_12px_32px_rgba(11,28,48,0.15)] border border-outline-variant/10 max-h-64 overflow-y-auto p-2">
            {periods.map((p) => (
              <button
                key={p.periodStart}
                onClick={() => { onChange(p.periodStart); setOpen(false); }}
                className={cn(
                  "w-full text-left px-3 py-2 rounded-lg text-sm font-medium transition-all duration-150",
                  p.periodStart === value
                    ? "bg-primary-container text-on-primary shadow-sm"
                    : "text-on-surface hover:bg-surface-container-high",
                )}
              >
                {formatPeriodLabel(p, periodType as import("@/types").BudgetPeriodType)}
              </button>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

/* ─── Copy Budget Dialog ─── */
function CopyBudgetDialog({ open, onOpenChange, currentMonth, periods, isMonthly, periodType }: {
  open: boolean;
  onOpenChange: (v: boolean) => void;
  currentMonth: Date;
  periods: import("@/lib/period-utils").BudgetPeriod[];
  isMonthly: boolean;
  periodType: string;
}) {
  const { t } = useTranslation();
  const copyBudget = useCopyBudget();
  const [sourceMonth, setSourceMonth] = useState<Date | null>(null);
  const [sourcePeriodStart, setSourcePeriodStart] = useState<string | null>(null);
  const [overwriteAll, setOverwriteAll] = useState(false);

  const sourceLabel = !isMonthly && sourcePeriodStart
    ? formatPeriodLabel(
        periods.find((p) => p.periodStart === sourcePeriodStart) ?? { periodStart: sourcePeriodStart, periodEnd: sourcePeriodStart },
        periodType as import("@/types").BudgetPeriodType,
      )
    : sourceMonth
      ? format(sourceMonth, "MMMM yyyy")
      : null;

  function handleCopy() {
    const sourceDate = !isMonthly ? sourcePeriodStart : sourceMonth ? format(sourceMonth, "yyyy-MM-dd") : null;
    if (!sourceDate) return;
    copyBudget.mutate(
      {
        source_month: sourceDate,
        target_month: format(currentMonth, "yyyy-MM-dd"),
        overwrite: overwriteAll,
      },
      {
        onSuccess: () => {
          onOpenChange(false);
          showSuccessToast(t("budgets.copied"), t("budgets.copiedFrom", { month: sourceLabel ?? "" }));
          setSourceMonth(null);
          setSourcePeriodStart(null);
          setOverwriteAll(false);
        },
      },
    );
  }

  const hasSource = isMonthly ? sourceMonth !== null : sourcePeriodStart !== null;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="bg-surface-container-lowest rounded-xl max-w-md p-0 border-none shadow-ambient">
        <div className="p-8 space-y-6">
          <label className="block text-sm font-semibold text-on-surface tracking-tight">
            {t("budgets.copyFrom")}
          </label>

          {/* Period or Month Picker */}
          {isMonthly ? (
            <MonthPicker
              value={sourceMonth}
              onChange={setSourceMonth}
              placeholder={t("budgets.selectPeriod")}
            />
          ) : (
            <PeriodPicker
              periods={periods}
              value={sourcePeriodStart}
              onChange={setSourcePeriodStart}
              periodType={periodType}
              placeholder={t("budgets.selectPeriod")}
            />
          )}

          {/* Overwrite Toggle */}
          <div className="flex items-center justify-between py-1">
            <div className="flex items-center gap-2">
              <span className="text-sm font-medium text-on-surface-variant">{t("budgets.overwriteAll")}</span>
              <div className="relative group/tip">
                <span className="material-symbols-outlined text-[12px] text-on-surface-variant/40 cursor-help">info</span>
                <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 px-3 py-2 bg-primary-container text-on-primary text-[11px] rounded-lg leading-relaxed w-48 opacity-0 invisible group-hover/tip:opacity-100 group-hover/tip:visible transition-all duration-200 shadow-ambient pointer-events-none">
                  {t("budgets.overwriteHelp")}
                  <div className="absolute top-full left-1/2 -translate-x-1/2 border-4 border-transparent border-t-primary-container" />
                </div>
              </div>
            </div>
            <button
              onClick={() => setOverwriteAll(!overwriteAll)}
              className={cn("w-11 h-6 rounded-full relative transition-colors duration-200", overwriteAll ? "bg-tertiary-fixed" : "bg-surface-dim")}
            >
              <div className={cn("absolute top-1 left-1 w-4 h-4 rounded-full transition-transform duration-200 ease-in-out", overwriteAll ? "translate-x-[18px] bg-on-tertiary-fixed" : "translate-x-0 bg-on-surface-variant")} />
            </button>
          </div>

          <button
            onClick={handleCopy}
            disabled={!hasSource}
            className={cn(
              "w-full py-3 text-sm font-bold rounded-lg transition-all active:scale-[0.98]",
              hasSource
                ? "bg-primary-container text-on-primary hover:opacity-90 shadow-sm"
                : "bg-surface-dim text-on-surface-variant/40 cursor-not-allowed"
            )}
          >
            {t("budgets.copyValues")}
          </button>
        </div>
      </DialogContent>
    </Dialog>
  );
}

/* ─── Clear Period Dialog ─── */
function ClearPeriodDialog({ open, onOpenChange, currentMonth, activePeriod, periodType, periodInterval }: {
  open: boolean;
  onOpenChange: (v: boolean) => void;
  currentMonth: Date;
  activePeriod?: import("@/lib/period-utils").BudgetPeriod;
  periodType?: string;
  periodInterval?: number;
}) {
  const { t } = useTranslation();
  const clearBudgets = useClearBudgets();
  const usesSingleMonth = !periodType || (periodType === "monthly" && (periodInterval ?? 1) === 1);
  const monthLabel = !usesSingleMonth && activePeriod
    ? formatPeriodLabel(activePeriod, periodType as import("@/types").BudgetPeriodType, periodInterval)
    : format(currentMonth, "MMMM yyyy");
  const monthStr = format(currentMonth, "yyyy-MM-dd");

  function handleClear() {
    clearBudgets.mutate(monthStr, {
      onSuccess: () => {
        onOpenChange(false);
        showSuccessToast(t("budgets.cleared"), t("budgets.clearedMessage", { month: monthLabel }));
      },
    });
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="bg-surface-container-lowest rounded-xl max-w-md p-0 border-none shadow-ambient">
        <div className="p-8 flex flex-col items-center text-center">
          <div className="w-16 h-16 bg-error-container flex items-center justify-center mb-6 rounded-lg">
            <span className="material-symbols-outlined text-error text-4xl">warning</span>
          </div>
          <h2 className="text-2xl font-bold text-on-surface mb-3">{t("budgets.clearTitle")}</h2>
          <p className="text-on-surface-variant leading-relaxed mb-8 px-2">
            {t("budgets.clearMessage", { month: monthLabel })}
          </p>
          <div className="w-full grid grid-cols-2 gap-3">
            <button
              onClick={() => onOpenChange(false)}
              className="w-full py-3 px-6 rounded-lg text-sm font-semibold text-on-surface-variant bg-surface-container-low hover:bg-surface-container-high transition-colors"
            >
              {t("common.cancel")}
            </button>
            <button
              onClick={handleClear}
              className="w-full py-3 px-6 rounded-lg text-sm font-semibold text-on-primary bg-error hover:opacity-90 transition-opacity"
            >
              {t("budgets.clearPeriod")}
            </button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}

/* ─── Move Money Dialog ─── */
function MoveMoneyDialog({
  open,
  onOpenChange,
  currentMonth,
  outflowGroups,
}: {
  open: boolean;
  onOpenChange: (v: boolean) => void;
  currentMonth: Date;
  outflowGroups: BudgetGroup[];
}) {
  const { t } = useTranslation();
  const moveBudget = useMoveBudget();
  const [fromCatId, setFromCatId] = useState("");
  const [toCatId, setToCatId] = useState("");
  const [amount, setAmount] = useState("");

  const allRows = outflowGroups.flatMap((g) => g.rows);
  const fromRow = allRows.find((r) => String(r.categoryId) === fromCatId);
  const toRow = allRows.find((r) => String(r.categoryId) === toCatId);
  const parsedAmount = parseFloat(amount) || 0;
  const canSubmit = fromCatId && toCatId && fromCatId !== toCatId && parsedAmount > 0;

  function resetForm() {
    setFromCatId("");
    setToCatId("");
    setAmount("");
  }

  function handleOpenChange(v: boolean) {
    if (!v) resetForm();
    onOpenChange(v);
  }

  function handleMove() {
    if (!canSubmit) return;
    moveBudget.mutate(
      {
        month: format(currentMonth, "yyyy-MM-dd"),
        from_category_id: Number(fromCatId),
        to_category_id: Number(toCatId),
        amount: parsedAmount,
      },
      {
        onSuccess: () => {
          handleOpenChange(false);
          showSuccessToast(
            t("budgets.moneyMoved"),
            t("budgets.movedAmount", { amount: formatCurrency(parsedAmount) }),
          );
        },
        onError: (err: unknown) => {
          const message = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ?? t("common.error");
          toast.error(message);
        },
      },
    );
  }

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogContent className="bg-surface-container-lowest rounded-xl max-w-md p-0 border-none shadow-ambient">
        <div className="p-8 space-y-6">
          <div>
            <h2 className="text-xl font-bold text-on-surface mb-1">{t("budgets.moveMoneyTitle")}</h2>
            <p className="text-sm text-on-surface-variant">{t("budgets.moveMoneyDescription")}</p>
          </div>

          <div className="space-y-2">
            <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">{t("budgets.moveFrom")}</label>
            <div className="relative">
              <select
                value={fromCatId}
                onChange={(e) => setFromCatId(e.target.value)}
                className="w-full bg-surface-container-low border-none rounded-lg p-4 text-sm text-on-surface focus:ring-2 focus:ring-primary-container/10 outline-none appearance-none cursor-pointer"
              >
                <option value="">{t("budgets.selectCategory")}</option>
                {allRows.filter((r) => r.available > 0).map((r) => (
                  <option key={r.categoryId} value={String(r.categoryId)}>
                    {r.category} ({formatCurrency(r.available)} {t("budgets.available").toLowerCase()})
                  </option>
                ))}
              </select>
              <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-on-surface-variant text-sm">expand_more</span>
            </div>
          </div>

          <div className="space-y-2">
            <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">{t("budgets.moveTo")}</label>
            <div className="relative">
              <select
                value={toCatId}
                onChange={(e) => setToCatId(e.target.value)}
                className="w-full bg-surface-container-low border-none rounded-lg p-4 text-sm text-on-surface focus:ring-2 focus:ring-primary-container/10 outline-none appearance-none cursor-pointer"
              >
                <option value="">{t("budgets.selectCategory")}</option>
                {allRows.filter((r) => String(r.categoryId) !== fromCatId).map((r) => (
                  <option key={r.categoryId} value={String(r.categoryId)}>
                    {r.category} ({formatCurrency(r.available)} {t("budgets.available").toLowerCase()})
                  </option>
                ))}
              </select>
              <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-on-surface-variant text-sm">expand_more</span>
            </div>
          </div>

          <div className="space-y-2">
            <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">{t("budgets.amount")}</label>
            <input
              type="text"
              value={amount}
              onChange={(e) => {
                const val = e.target.value.replace(/[^0-9.]/g, "");
                const parts = val.split(".");
                setAmount(parts.length > 2 ? parts[0] + "." + parts.slice(1).join("") : val);
              }}
              placeholder="0.00"
              className="w-full bg-surface-container-low border-none rounded-lg p-4 text-sm text-on-surface focus:ring-2 focus:ring-primary-container/10 outline-none"
            />
          </div>

          {fromRow && toRow && parsedAmount > 0 && (
            <div className="bg-surface-container-low rounded-lg p-4 space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-on-surface-variant">{fromRow.category}</span>
                <span className="font-bold text-on-surface">{formatCurrency(fromRow.available)} → {formatCurrency(fromRow.available - parsedAmount)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-on-surface-variant">{toRow.category}</span>
                <span className="font-bold text-on-surface">{formatCurrency(toRow.available)} → {formatCurrency(toRow.available + parsedAmount)}</span>
              </div>
            </div>
          )}

          <button
            onClick={handleMove}
            disabled={!canSubmit}
            className={cn(
              "w-full py-3 text-sm font-bold rounded-lg transition-all active:scale-[0.98]",
              canSubmit
                ? "bg-primary-container text-on-primary hover:opacity-90 shadow-sm"
                : "bg-surface-dim text-on-surface-variant/40 cursor-not-allowed"
            )}
          >
            {t("budgets.moveMoneyAction")}
          </button>
        </div>
      </DialogContent>
    </Dialog>
  );
}

/* ─── Suggestion Chips ─── */
function SuggestionChips({
  month,
  categoryId,
  onSelect,
}: {
  month: string;
  categoryId: number;
  onSelect: (value: number) => void;
}) {
  const { t } = useTranslation();
  const { data: suggestions } = useBudgetSuggestions(month, categoryId);
  if (!suggestions) return null;

  const chips: { label: string; value: number }[] = [];
  if (suggestions.previous_budgeted != null)
    chips.push({ label: t("budgets.suggPrev"), value: suggestions.previous_budgeted });
  if (suggestions.previous_activity != null)
    chips.push({ label: t("budgets.suggSpent"), value: suggestions.previous_activity });
  if (suggestions.average_activity_3m != null)
    chips.push({ label: t("budgets.suggAvg"), value: suggestions.average_activity_3m });
  if (suggestions.recurring_total != null)
    chips.push({ label: t("budgets.suggRecur"), value: suggestions.recurring_total });
  if (suggestions.left_to_budget > 0)
    chips.push({ label: t("budgets.suggLeft"), value: suggestions.left_to_budget });

  if (chips.length === 0) return null;

  return (
    <div className="absolute top-full left-0 right-0 mt-1 z-20 bg-surface-container-lowest shadow-ambient rounded-lg p-2 flex flex-wrap gap-1.5">
      {chips.map((chip) => (
        <button
          key={chip.label}
          type="button"
          onMouseDown={(e) => { e.preventDefault(); onSelect(chip.value); }}
          className="px-2 py-1 text-[10px] font-bold rounded bg-surface-container-low hover:bg-surface-container-high text-on-surface-variant transition-colors whitespace-nowrap"
        >
          {formatCurrency(chip.value)} <span className="text-on-surface-variant/50">{chip.label}</span>
        </button>
      ))}
    </div>
  );
}

/* ─── Budget Group Row ─── */
function BudgetGroupRow({
  group,
  editable,
  month,
}: {
  group: BudgetGroup;
  editable?: boolean;
  month: string;
}) {
  const createBudget = useCreateBudget();
  const updateBudget = useUpdateBudget();

  const [expanded, setExpanded] = useState(true);

  // Only track the field being actively edited — everything else derived from props
  const [editingCatId, setEditingCatId] = useState<number | null>(null);
  const [editingValue, setEditingValue] = useState("");
  const pendingCreates = useRef(new Set<number>());

  // Derived from props (always fresh after query refetch)
  const childSum = group.rows.reduce((s, r) => s + r.budgeted, 0);
  const groupActivity = group.rows.reduce((s, r) => s + r.activity, 0);
  const groupBudgeted = childSum;
  const groupAvailable = group.rows.reduce((s, r) => s + r.available, 0);

  function handleChildFocus(catId: number) {
    const row = group.rows.find((r) => r.categoryId === catId);
    setEditingCatId(catId);
    setEditingValue(String(row?.budgeted ?? 0));
  }

  function handleChildChange(val: string) {
    setEditingValue(val.replace(/[^0-9.]/g, ""));
  }

  function handleChildBlur(catId: number) {
    const parsed = parseFloat(editingValue) || 0;
    const row = group.rows.find((r) => r.categoryId === catId);
    const oldValue = row?.budgeted ?? 0;
    setEditingCatId(null);
    setEditingValue("");

    if (parsed === oldValue) return;

    // In-flight guard: skip if a create is already pending for this category
    if (!row?.id && pendingCreates.current.has(catId)) return;

    if (row?.id) {
      updateBudget.mutate({ id: row.id, budgeted: parsed });
    } else {
      pendingCreates.current.add(catId);
      createBudget.mutate(
        { month, budgeted: parsed, category_id: catId },
        { onSettled: () => pendingCreates.current.delete(catId) },
      );
    }
  }

  const inputClass = "bg-transparent border-b border-dashed border-outline-variant/30 rounded-none py-0.5 px-2 w-28 text-right font-medium text-on-surface hover:border-outline-variant hover:bg-surface-container-high/20 focus:border-solid focus:border-on-surface-variant focus:bg-surface-container-lowest focus:rounded focus:shadow-[0_0_0_2px_rgba(86,94,116,0.1)] outline-none transition-all";

  return (
    <Fragment>
      <tr onClick={() => setExpanded(!expanded)} className="bg-surface-container-low/50 cursor-pointer hover:bg-surface-container-low transition-colors">
        <td className="py-3 pl-4" colSpan={1}>
          <div className="flex items-center gap-3">
            <span
              className="material-symbols-outlined text-on-surface-variant transition-transform duration-200"
              style={{ transform: expanded ? "rotate(0deg)" : "rotate(-90deg)" }}
            >expand_more</span>
            <span className="font-bold text-on-surface uppercase tracking-wider text-xs">
              {group.label}
            </span>
            <span className="text-[10px] text-on-surface-variant/60 ml-1">
              {group.rows.length} categories
            </span>
          </div>
        </td>
        <td className="py-3 text-right font-bold text-on-surface">
          {formatCurrency(groupBudgeted)}
        </td>
        <td className="py-3 text-right font-bold text-on-surface">
          {formatCurrency(groupActivity)}
        </td>
        <td className={cn("py-3 pr-4 text-right font-bold", groupAvailable > 0 ? "text-on-tertiary-fixed-variant" : "text-on-surface-variant")}>
          {formatCurrency(groupAvailable)}
        </td>
      </tr>
      {expanded && group.rows.map((row) => (
        <tr key={row.categoryId} className="hover:bg-surface-container-high transition-all cursor-default">
          <td className="py-4 pl-12">
            <span className="font-semibold truncate">{row.category}</span>
          </td>
          <td className="py-4 text-right">
            {editable ? (
              <div className="relative inline-block">
                <input
                  type="text"
                  value={editingCatId === row.categoryId ? editingValue : formatCurrency(row.budgeted)}
                  onFocus={() => handleChildFocus(row.categoryId)}
                  onChange={(e) => handleChildChange(e.target.value)}
                  onBlur={() => handleChildBlur(row.categoryId)}
                  className={inputClass}
                />
                {editingCatId === row.categoryId && (
                  <SuggestionChips
                    month={month}
                    categoryId={row.categoryId}
                    onSelect={(val) => setEditingValue(String(val))}
                  />
                )}
              </div>
            ) : (
              <span className="text-on-surface-variant">{formatCurrency(row.budgeted)}</span>
            )}
          </td>
          <td className="py-4 text-right">
            {formatCurrency(row.activity)}
          </td>
          <td className={`py-4 pr-4 text-right font-bold ${row.available > 0 ? "text-on-tertiary-fixed-variant" : row.available < 0 ? "text-error" : "text-on-surface-variant"}`}>
            <div className="flex items-center justify-end gap-1.5">
              {row.carryover !== 0 && (
                <span className={cn(
                  "text-[10px] font-bold px-1.5 py-0.5 rounded",
                  row.carryover > 0
                    ? "bg-tertiary-fixed/10 text-on-tertiary-fixed-variant"
                    : "bg-error-container text-on-error-container"
                )}>
                  {row.carryover > 0 ? "+" : ""}{formatCurrency(row.carryover)}
                </span>
              )}
              <span>
                {row.available > 0 ? "+" : ""}
                {formatCurrency(row.available)}
              </span>
            </div>
          </td>
        </tr>
      ))}
    </Fragment>
  );
}

/* ─── Budget Table Section ─── */
function BudgetSection({
  title,
  groups,
  columnLabels,
  availableTooltip,
  editable,
  month,
}: {
  title: string;
  groups: BudgetGroup[];
  columnLabels: { budgeted: string; activity: string; available: string };
  availableTooltip?: string;
  editable?: boolean;
  month: string;
}) {
  const { t } = useTranslation();
  return (
    <section className="bg-surface-container-lowest rounded-xl shadow-ambient">
      <div className="p-6 border-b border-outline-variant/10 flex justify-between items-center">
        <h2 className="text-xl font-bold">{title}</h2>
      </div>
      <table className="w-full text-left border-separate border-spacing-y-0 px-6 pb-6 tabular-nums">
        <thead className="text-on-surface-variant text-xs font-semibold uppercase tracking-widest">
          <tr>
            <th className="py-4 pl-4 w-[40%]">{t("common.category")}</th>
            <th className="py-4 w-[20%] text-right">
              <span className="inline-flex items-center gap-1">
                {columnLabels.budgeted}
                {editable && <span className="material-symbols-outlined text-[14px] text-on-surface-variant/50">edit</span>}
              </span>
            </th>
            <th className="py-4 w-[20%] text-right pr-4">{columnLabels.activity}</th>
            <th className="py-4 pr-4 w-[20%] text-right">
              {availableTooltip ? (
                <span className="inline-flex items-center justify-end gap-1">
                  {columnLabels.available}
                  <div className="relative group/tip">
                    <span className="material-symbols-outlined text-[12px] text-on-surface-variant/40 cursor-help">info</span>
                    <div className="absolute bottom-full right-0 mb-2 px-3 py-2 bg-primary-container text-on-primary text-[11px] font-normal normal-case tracking-normal rounded-lg leading-relaxed w-56 opacity-0 invisible group-hover/tip:opacity-100 group-hover/tip:visible transition-all duration-200 shadow-ambient pointer-events-none z-10">
                      {availableTooltip}
                      <div className="absolute top-full right-4 border-4 border-transparent border-t-primary-container" />
                    </div>
                  </div>
                </span>
              ) : columnLabels.available}
            </th>
          </tr>
        </thead>
        <tbody className="text-sm">
          {groups.map((group) => (
            <BudgetGroupRow key={group.label} group={group} editable={editable} month={month} />
          ))}
        </tbody>
      </table>
    </section>
  );
}

/* ─── Main Page ─── */
export default function BudgetsPage() {
  const { t } = useTranslation();
  const { canCreateBudget, canUpdateBudget, canDeleteBudget } = usePermissions();
  const canEditBudget = canCreateBudget || canUpdateBudget;
  const { settings } = useSettings();
  const isMonthly = settings.budgetPeriodType === "monthly" && (settings.budgetPeriodInterval ?? 1) === 1;

  // Period-aware state: periodStart is user-selected; null means "use current"
  const [activeYear, setActiveYear] = useState(() => new Date().getFullYear());
  const periods = useBudgetPeriodsWindow(activeYear);
  const [selectedPeriodStart, setSelectedPeriodStart] = useState<string | null>(null);

  // Derive active period: user selection > current period > first period
  const activePeriod = (selectedPeriodStart ? periods.find((p) => p.periodStart === selectedPeriodStart) : undefined)
    ?? findCurrentPeriod(periods)
    ?? (periods.length > 0 ? periods[0] : undefined);

  // For MonthNavigator and fallback: derive a Date object
  const month = activePeriod ? parseISO(activePeriod.periodStart) : startOfMonth(new Date());
  const monthStr = activePeriod?.periodStart ?? format(startOfMonth(new Date()), "yyyy-MM-dd");

  const [copyOpen, setCopyOpen] = useState(false);
  const [clearOpen, setClearOpen] = useState(false);
  const [moveOpen, setMoveOpen] = useState(false);

  const { budgetInflow, budgetOutflow, generalPoolCarryover, isLoading, isError, refetch } = useBudgetsForDisplay(monthStr, settings.baseIncome);
  const hasCategories = budgetInflow.length > 0 || budgetOutflow.length > 0;

  function navigatePeriod(periodStart: string) {
    setSelectedPeriodStart(periodStart);
    const yr = parseInt(periodStart.slice(0, 4), 10);
    if (yr !== activeYear) setActiveYear(yr);
  }

  function prevPeriod() {
    if (periods.length === 0 || !activePeriod) return;
    const prev = getAdjacentPeriod(periods, activePeriod.periodStart, -1);
    if (prev) navigatePeriod(prev.periodStart);
  }

  function nextPeriod() {
    if (periods.length === 0 || !activePeriod) return;
    const next = getAdjacentPeriod(periods, activePeriod.periodStart, 1);
    if (next) navigatePeriod(next.periodStart);
  }

  function handlePeriodSelect(m: Date) {
    const selected = format(m, "yyyy-MM-dd");
    const match = periods.find((p) => p.periodStart <= selected && p.periodEnd >= selected);
    if (match) { navigatePeriod(match.periodStart); return; }
    navigatePeriod(format(startOfMonth(m), "yyyy-MM-dd"));
  }

  const totalInflowActivity = budgetInflow.reduce(
    (s, g) => s + g.rows.reduce((r, row) => r + row.activity, 0), 0
  );
  const totalInflowAvailable = budgetInflow.reduce(
    (s, g) => s + g.rows.reduce((r, row) => r + row.available, 0), 0
  );
  const totalOutflow = budgetOutflow.reduce(
    (s, g) => s + g.rows.reduce((r, row) => r + row.activity, 0), 0
  );
  const totalBudgetedInflow = budgetInflow.reduce(
    (s, g) => s + g.rows.reduce((r, row) => r + row.budgeted, 0), 0
  );
  const totalBudgetedOutflow = budgetOutflow.reduce(
    (s, g) => s + g.rows.reduce((r, row) => r + row.budgeted, 0), 0
  );
  const remaining = totalInflowAvailable + generalPoolCarryover - totalBudgetedOutflow;
  const utilization = totalBudgetedInflow > 0 ? Math.round((totalBudgetedOutflow / totalBudgetedInflow) * 100) : 0;

  if (isLoading) return <div className="max-w-[1440px] mx-auto"><div className="flex flex-col gap-4 mb-10"><h1 className="text-[3.5rem] font-bold tracking-tight leading-none text-on-surface">{t("budgets.title")}</h1></div><TableSkeleton rows={8} /></div>;
  if (isError) return <div className="max-w-[1440px] mx-auto"><div className="flex flex-col gap-4 mb-10"><h1 className="text-[3.5rem] font-bold tracking-tight leading-none text-on-surface">{t("budgets.title")}</h1></div><QueryError message="Failed to load budgets." onRetry={() => refetch()} /></div>;

  if (!hasCategories) {
    return (
      <div className="max-w-[1440px] mx-auto">
        <div className="flex flex-col gap-4 mb-10">
          <h1 className="text-[3.5rem] font-bold tracking-tight leading-none text-on-surface">
            {t("budgets.title")}
          </h1>
          <p className="text-on-surface-variant text-lg max-w-2xl">
            {t("budgets.subtitle")}
          </p>
        </div>
        <EmptyState
          icon="savings"
          title={t("budgets.noCategoriesTitle")}
          description={t("budgets.noCategoriesDescription")}
          action={{ label: t("budgets.setupCategories"), href: "/categories" }}
        />
      </div>
    );
  }

  return (
    <div className="max-w-[1440px] mx-auto">
      {/* Header */}
      <div className="flex flex-col gap-4 mb-10">
        <h1 className="text-[3.5rem] font-bold tracking-tight leading-none text-on-surface">
          {t("budgets.title")}
        </h1>
        <p className="text-on-surface-variant text-lg max-w-2xl">
          {t("budgets.subtitle")}
        </p>
      </div>

      <div className="grid grid-cols-12 gap-8 items-start">
        {/* Main Tables */}
        <div className="col-span-12 lg:col-span-8 flex flex-col gap-8">
          <BudgetSection
            title={t("budgets.inflow")}
            groups={budgetInflow}
            columnLabels={{ budgeted: t("budgets.expected"), activity: t("budgets.activity"), available: t("budgets.budgetable") }}
            availableTooltip={t(`budgets.budgetableTooltip${settings.baseIncome === "expected" ? "Expected" : settings.baseIncome === "current" ? "Current" : "Larger"}`)}
            editable={canEditBudget}
            month={monthStr}
          />
          <BudgetSection
            title={t("budgets.outflow")}
            groups={budgetOutflow}
            columnLabels={{ budgeted: t("budgets.budgeted"), activity: t("budgets.activity"), available: t("budgets.available") }}
            editable={canEditBudget}
            month={monthStr}
          />
        </div>

        {/* Sidebar */}
        <aside className="col-span-12 lg:col-span-4 flex flex-col gap-6">
          {/* Period Selector */}
          <MonthNavigator
            month={month}
            onPrev={prevPeriod}
            onNext={nextPeriod}
            onSelect={handlePeriodSelect}
            label={!isMonthly && activePeriod ? formatPeriodLabel(activePeriod, settings.budgetPeriodType, settings.budgetPeriodInterval) : undefined}
            periods={!isMonthly && periods.length > 0 ? periods : undefined}
            periodType={settings.budgetPeriodType}
          />

          {/* Budget Overview Card */}
          <div className="bg-primary-container p-8 rounded-xl text-on-primary shadow-ambient relative overflow-hidden">
            <div className="relative z-10 flex flex-col gap-6">
              <div>
                <p className="text-on-primary/50 text-xs font-bold uppercase tracking-widest mb-1">
                  {t("budgets.remainingToAssign")}
                </p>
                <h3 className="text-4xl font-bold tracking-tighter">
                  {formatCurrency(remaining)}
                </h3>
              </div>
              <div className="grid grid-cols-2 gap-4 pt-2">
                <div className="flex flex-col">
                  <span className="text-[10px] uppercase tracking-wider text-on-primary/60">
                    {t("budgets.totalInflow")}
                  </span>
                  <span className="text-lg font-bold">{formatCurrency(totalInflowActivity)}</span>
                  <span className="text-[10px] text-on-primary/50">{t("budgets.budgeted")}: {formatCurrency(totalBudgetedInflow)}</span>
                </div>
                <div className="flex flex-col border-l border-on-primary/10 pl-4">
                  <span className="text-[10px] uppercase tracking-wider text-on-primary/60">
                    {t("budgets.totalOutflow")}
                  </span>
                  <span className="text-lg font-bold">{formatCurrency(totalOutflow)}</span>
                  <span className="text-[10px] text-on-primary/50">{t("budgets.budgeted")}: {formatCurrency(totalBudgetedOutflow)}</span>
                </div>
              </div>
              <div className="flex flex-col gap-3">
                <div className="flex justify-between text-xs">
                  <span className="text-on-primary/80">{t("budgets.budgetUtilization")}</span>
                  <span className="font-semibold">{utilization}%</span>
                </div>
                <div className="w-full h-2 bg-on-primary/10 rounded-full overflow-hidden">
                  <div className="h-full bg-tertiary-fixed" style={{ width: `${utilization}%` }} />
                </div>
              </div>
            </div>
            <div className="absolute -bottom-10 -right-10 w-40 h-40 bg-on-primary/5 rounded-full blur-3xl" />
          </div>

          {/* Action Buttons */}
          {(canCreateBudget || canUpdateBudget || canDeleteBudget) && (
            <div className="flex flex-col gap-3">
              {canUpdateBudget && (
                <button
                  onClick={() => setMoveOpen(true)}
                  className="flex items-center justify-center gap-2 px-4 py-3 rounded-lg bg-surface-container-lowest text-on-surface font-semibold text-sm hover:bg-surface-container-low transition-colors shadow-ambient"
                >
                  <span className="material-symbols-outlined text-lg">swap_horiz</span>
                  {t("budgets.moveMoney")}
                </button>
              )}
              {canCreateBudget && (
                <button
                  onClick={() => setCopyOpen(true)}
                  className="flex items-center justify-center gap-2 px-4 py-3 rounded-lg bg-surface-container-lowest text-on-surface font-semibold text-sm hover:bg-surface-container-low transition-colors shadow-ambient"
                >
                  <span className="material-symbols-outlined text-lg">content_copy</span>
                  {t("budgets.copyBudget")}
                </button>
              )}
              {canDeleteBudget && (
                <button
                  onClick={() => setClearOpen(true)}
                  className="flex items-center justify-center gap-2 px-4 py-3 rounded-lg bg-surface-container-lowest text-error font-semibold text-sm hover:bg-error-container/20 transition-colors shadow-ambient"
                >
                  <span className="material-symbols-outlined text-lg">layers_clear</span>
                  {t("budgets.clearPeriod")}
                </button>
              )}
            </div>
          )}
        </aside>
      </div>

      {/* Modals */}
      <CopyBudgetDialog open={copyOpen} onOpenChange={setCopyOpen} currentMonth={month} periods={periods} isMonthly={isMonthly} periodType={settings.budgetPeriodType} />
      <ClearPeriodDialog open={clearOpen} onOpenChange={setClearOpen} currentMonth={month} activePeriod={activePeriod} periodType={settings.budgetPeriodType} periodInterval={settings.budgetPeriodInterval} />
      <MoveMoneyDialog open={moveOpen} onOpenChange={setMoveOpen} currentMonth={month} outflowGroups={budgetOutflow} />
    </div>
  );
}
