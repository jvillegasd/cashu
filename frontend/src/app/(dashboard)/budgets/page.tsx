"use client";

import { Fragment, useState, useCallback } from "react";
import { useTranslation } from "react-i18next";
import { addMonths, subMonths, startOfMonth, format } from "date-fns";
import type { BudgetGroup } from "@/types";
import { Dialog, DialogContent } from "@/components/ui/dialog";
import { useBudgetsForDisplay, useCopyBudget, useCreateBudget, useUpdateBudget } from "@/hooks/use-budgets";
import { useAllCategories } from "@/hooks/use-categories";
import { TableSkeleton, QueryError } from "@/components/shared/page-skeleton";
import { EmptyState } from "@/components/shared/empty-state";
import { formatCurrency } from "@/lib/currency";
import { cn } from "@/lib/utils";
import { toast } from "sonner";
import { MonthNavigator } from "@/components/shared/month-navigator";
import { MonthPicker } from "@/components/shared/month-picker";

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

/* ─── Copy Budget Dialog ─── */
function CopyBudgetDialog({ open, onOpenChange, currentMonth }: { open: boolean; onOpenChange: (v: boolean) => void; currentMonth: Date }) {
  const { t } = useTranslation();
  const copyBudget = useCopyBudget();
  const [sourceMonth, setSourceMonth] = useState<Date | null>(null);
  const [overwriteAll, setOverwriteAll] = useState(false);

  function handleCopy() {
    if (!sourceMonth) return;
    copyBudget.mutate(
      {
        source_month: format(sourceMonth, "yyyy-MM-dd"),
        target_month: format(currentMonth, "yyyy-MM-dd"),
        overwrite: overwriteAll,
      },
      {
        onSuccess: () => {
          onOpenChange(false);
          showSuccessToast(t("budgets.copied"), t("budgets.copiedFrom", { month: format(sourceMonth, "MMMM yyyy") }));
          setSourceMonth(null);
          setOverwriteAll(false);
        },
      },
    );
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="bg-surface-container-lowest rounded-xl max-w-md p-0 border-none shadow-ambient">
        <div className="p-8 space-y-6">
          <div className="flex justify-between items-start">
            <label className="block text-sm font-semibold text-on-surface tracking-tight">
              {t("budgets.copyFrom")}
            </label>
            <button onClick={() => onOpenChange(false)} className="p-1 hover:bg-surface-container-low rounded-md transition-colors text-on-surface-variant">
              <span className="material-symbols-outlined text-[18px]">close</span>
            </button>
          </div>

          {/* Month Picker */}
          <MonthPicker
            value={sourceMonth}
            onChange={setSourceMonth}
            placeholder={t("budgets.selectPeriod")}
          />

          {/* Overwrite Toggle */}
          <div className="flex items-center justify-between py-1">
            <div className="flex items-center gap-2">
              <span className="text-sm font-medium text-on-surface-variant">{t("budgets.overwriteAll")}</span>
              <div className="relative group/tip">
                <span className="material-symbols-outlined text-on-surface-variant/60 text-[16px] cursor-help">info</span>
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
            disabled={!sourceMonth}
            className={cn(
              "w-full py-3 text-sm font-bold rounded-lg transition-all active:scale-[0.98]",
              sourceMonth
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
function ClearPeriodDialog({ open, onOpenChange, currentMonth }: { open: boolean; onOpenChange: (v: boolean) => void; currentMonth: Date }) {
  const { t } = useTranslation();
  const monthLabel = format(currentMonth, "MMMM yyyy");

  function handleClear() {
    onOpenChange(false);
    showSuccessToast(t("budgets.cleared"), t("budgets.clearedMessage", { month: monthLabel }));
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
  const { t } = useTranslation();
  const createBudget = useCreateBudget();
  const updateBudget = useUpdateBudget();

  // Key by categoryId since id can be null for new rows
  const initialChildBudgets = Object.fromEntries(group.rows.map((r) => [r.categoryId, r.budgeted]));
  const [childBudgets, setChildBudgets] = useState<Record<number, number>>(initialChildBudgets);
  const [childStrs, setChildStrs] = useState<Record<number, string>>(
    Object.fromEntries(group.rows.map((r) => [r.categoryId, formatCurrency(r.budgeted)]))
  );
  const [childFocused, setChildFocused] = useState<number | null>(null);
  const childSum = Object.values(childBudgets).reduce((s, v) => s + v, 0);

  const [groupBudgetStr, setGroupBudgetStr] = useState(String(childSum));
  const [groupFocused, setGroupFocused] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const groupBudgeted = parseFloat(groupBudgetStr) || 0;
  const groupActivity = group.rows.reduce((s, r) => s + r.activity, 0);
  const groupAvailable = groupBudgeted - groupActivity;

  function handleGroupFocus() {
    setGroupFocused(true);
    const parsed = parseFloat(groupBudgetStr);
    if (!isNaN(parsed)) setGroupBudgetStr(String(parsed));
  }

  function handleGroupBudgetChange(val: string) {
    const clean = val.replace(/[^0-9.]/g, "");
    setGroupBudgetStr(clean);
    const parsed = parseFloat(clean);
    if (!clean || isNaN(parsed)) {
      setError(null);
    } else if (parsed < childSum) {
      setError(`${t("budgets.mustBeGte")} ${formatCurrency(childSum)} ${t("budgets.sumOfCategories")}`);
    } else {
      setError(null);
    }
  }

  function handleGroupBudgetBlur() {
    setGroupFocused(false);
    const parsed = parseFloat(groupBudgetStr);
    if (isNaN(parsed) || parsed < childSum) {
      setGroupBudgetStr(String(childSum));
      setError(null);
    } else {
      setGroupBudgetStr(String(parsed));
    }
  }

  function handleChildFocus(catId: number) {
    setChildFocused(catId);
    setChildStrs((prev) => ({ ...prev, [catId]: String(childBudgets[catId]) }));
  }

  function handleChildChange(catId: number, val: string) {
    const clean = val.replace(/[^0-9.]/g, "");
    setChildStrs((prev) => ({ ...prev, [catId]: clean }));
  }

  function handleChildBlur(catId: number) {
    setChildFocused(null);
    const parsed = parseFloat(childStrs[catId]) || 0;
    const oldValue = childBudgets[catId] ?? 0;
    const newChildBudgets = { ...childBudgets, [catId]: parsed };
    setChildBudgets(newChildBudgets);
    setChildStrs((prev) => ({ ...prev, [catId]: formatCurrency(parsed) }));

    const newChildSum = Object.values(newChildBudgets).reduce((s, v) => s + v, 0);
    const currentGroup = parseFloat(groupBudgetStr) || 0;

    if (newChildSum > currentGroup) {
      setGroupBudgetStr(String(newChildSum));
      setError(null);
    }

    // Save to API if value changed
    if (parsed !== oldValue) {
      const row = group.rows.find((r) => r.categoryId === catId);
      if (row?.id) {
        updateBudget.mutate({ id: row.id, budgeted: parsed, available: parsed - row.activity });
      } else {
        createBudget.mutate({ month, budgeted: parsed, activity: 0, available: parsed, category_id: catId });
      }
    }
  }

  const inputClass = "bg-transparent border-b border-dashed border-outline-variant/30 rounded-none py-0.5 px-2 w-28 text-right font-medium text-on-surface hover:border-outline-variant hover:bg-surface-container-high/20 focus:border-solid focus:border-on-surface-variant focus:bg-surface-container-lowest focus:rounded focus:shadow-[0_0_0_2px_rgba(86,94,116,0.1)] outline-none transition-all";

  return (
    <Fragment>
      <tr className="bg-surface-container-low/50 cursor-pointer hover:bg-surface-container-low transition-colors">
        <td className="py-3 pl-4" colSpan={1}>
          <div className="flex items-center gap-3">
            <span className="material-symbols-outlined text-on-surface-variant">expand_more</span>
            <span className="font-bold text-on-surface uppercase tracking-wider text-xs">
              {group.label}
            </span>
            <span className="text-[10px] text-on-surface-variant/60 ml-1">
              {group.rows.length} categories
            </span>
          </div>
        </td>
        <td className="py-3 text-right font-bold text-on-surface">
          {editable ? (
            <div className="flex items-center justify-end gap-2">
              <div className="relative group/tip">
                <span className="material-symbols-outlined text-[16px] text-on-surface-variant/40 cursor-help">info</span>
                <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 px-3 py-2 bg-primary-container text-on-primary text-[11px] rounded-lg leading-relaxed w-48 opacity-0 invisible group-hover/tip:opacity-100 group-hover/tip:visible transition-all duration-200 shadow-ambient pointer-events-none z-10">
                  {t("budgets.groupBudgetTooltip")} ({formatCurrency(childSum)})
                  <div className="absolute top-full left-1/2 -translate-x-1/2 border-4 border-transparent border-t-primary-container" />
                </div>
              </div>
              <input
                type="text"
                value={groupFocused ? groupBudgetStr : formatCurrency(groupBudgeted)}
                onFocus={handleGroupFocus}
                onChange={(e) => handleGroupBudgetChange(e.target.value)}
                onBlur={handleGroupBudgetBlur}
                className={cn(inputClass, "font-bold", error && "!border-error text-error")}
              />
            </div>
          ) : (
            formatCurrency(groupBudgeted)
          )}
        </td>
        <td className="py-3 text-right font-bold text-on-surface">
          {formatCurrency(groupActivity)}
        </td>
        <td className={cn("py-3 pr-4 text-right font-bold", groupAvailable > 0 ? "text-on-tertiary-fixed-variant" : error ? "text-error" : "text-on-surface-variant")}>
          {formatCurrency(groupAvailable)}
        </td>
      </tr>
      {error && (
        <tr>
          <td colSpan={4} className="px-4 pb-1">
            <div className="flex items-center gap-1.5 justify-end">
              <span className="material-symbols-outlined text-error text-[14px]">warning</span>
              <span className="text-[11px] font-medium text-error">{error}</span>
            </div>
          </td>
        </tr>
      )}
      {group.rows.map((row) => (
        <tr key={row.categoryId} className="hover:bg-surface-container-high transition-all cursor-default">
          <td className="py-4 pl-12">
            <span className="font-semibold truncate">{row.category}</span>
          </td>
          <td className="py-4 text-right">
            {editable ? (
              <input
                type="text"
                value={childFocused === row.categoryId ? childStrs[row.categoryId] : formatCurrency(childBudgets[row.categoryId])}
                onFocus={() => handleChildFocus(row.categoryId)}
                onChange={(e) => handleChildChange(row.categoryId, e.target.value)}
                onBlur={() => handleChildBlur(row.categoryId)}
                className={inputClass}
              />
            ) : (
              <span className="text-on-surface-variant">{formatCurrency(row.budgeted)}</span>
            )}
          </td>
          <td className="py-4 text-right">
            {formatCurrency(row.activity)}
          </td>
          <td className={`py-4 pr-4 text-right font-bold ${row.available > 0 ? "text-on-tertiary-fixed-variant" : "text-on-surface-variant"}`}>
            {row.available > 0 ? "+" : ""}
            {formatCurrency(row.available)}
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
  editable,
  month,
}: {
  title: string;
  groups: BudgetGroup[];
  columnLabels: { budgeted: string; activity: string; available: string };
  editable?: boolean;
  month: string;
}) {
  const { t } = useTranslation();
  return (
    <section className="bg-surface-container-lowest rounded-xl shadow-ambient overflow-hidden">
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
            <th className="py-4 w-[20%] text-right">{columnLabels.activity}</th>
            <th className="py-4 pr-4 w-[20%] text-right">{columnLabels.available}</th>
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
  const [month, setMonth] = useState(() => startOfMonth(new Date()));
  const [copyOpen, setCopyOpen] = useState(false);
  const [clearOpen, setClearOpen] = useState(false);

  const monthStr = format(month, "yyyy-MM-dd");
  const { budgetInflow, budgetOutflow, isLoading, isError, refetch } = useBudgetsForDisplay(monthStr);
  const { data: categories } = useAllCategories();
  const hasCategories = (categories?.length ?? 0) > 0;

  const prevMonth = useCallback(() => setMonth((m) => subMonths(m, 1)), []);
  const nextMonth = useCallback(() => setMonth((m) => addMonths(m, 1)), []);

  const totalInflow = budgetInflow.reduce(
    (s, g) => s + g.rows.reduce((r, row) => r + row.activity, 0), 0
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
  const remaining = totalInflow - totalOutflow;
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
            month={monthStr}
          />
          <BudgetSection
            title={t("budgets.outflow")}
            groups={budgetOutflow}
            columnLabels={{ budgeted: t("budgets.budgeted"), activity: t("budgets.activity"), available: t("budgets.available") }}
            editable
            month={monthStr}
          />
        </div>

        {/* Sidebar */}
        <aside className="col-span-12 lg:col-span-4 flex flex-col gap-6">
          {/* Period Selector */}
          <MonthNavigator month={month} onPrev={prevMonth} onNext={nextMonth} onSelect={setMonth} />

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
                  <span className="text-lg font-bold">{formatCurrency(totalInflow)}</span>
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
          <div className="flex flex-col gap-3">
            <button
              onClick={() => setCopyOpen(true)}
              className="flex items-center justify-center gap-2 px-4 py-3 rounded-lg bg-surface-container-lowest text-on-surface font-semibold text-sm hover:bg-surface-container-low transition-colors shadow-ambient"
            >
              <span className="material-symbols-outlined text-lg">content_copy</span>
              {t("budgets.copyBudget")}
            </button>
            <button
              onClick={() => setClearOpen(true)}
              className="flex items-center justify-center gap-2 px-4 py-3 rounded-lg bg-surface-container-lowest text-error font-semibold text-sm hover:bg-error-container/20 transition-colors shadow-ambient"
            >
              <span className="material-symbols-outlined text-lg">layers_clear</span>
              {t("budgets.clearPeriod")}
            </button>
          </div>
        </aside>
      </div>

      {/* Modals */}
      <CopyBudgetDialog open={copyOpen} onOpenChange={setCopyOpen} currentMonth={month} />
      <ClearPeriodDialog open={clearOpen} onOpenChange={setClearOpen} currentMonth={month} />
    </div>
  );
}
