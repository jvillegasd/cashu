"use client";

import { useState, Fragment } from "react";
import { useTranslation } from "react-i18next";
import { PageHeader } from "@/components/layout/page-header";
import { useRecurrentForDisplay, useDeleteRecurrent, useRecurrentBurn } from "@/hooks/use-recurrent";
import { usePermissions } from "@/hooks/use-permissions";
import { TableSkeleton, QueryError } from "@/components/shared/page-skeleton";
import { EmptyState } from "@/components/shared/empty-state";
import { formatCurrency } from "@/lib/currency";
import { cn } from "@/lib/utils";
import { RecurrentItemSheet } from "@/components/recurrent/recurrent-item-sheet";
import { RecurrentFilterSheet } from "@/components/recurrent/recurrent-filter-sheet";
import { Dialog, DialogContent } from "@/components/ui/dialog";
import { toast } from "sonner";
import { TrendBadge } from "@/components/shared/trend-badge";
import type { RecurrentTransaction } from "@/types";

const PAGE_SIZE_OPTIONS = [10, 20, 50];

function BurnIndicator({ monthlyBurn, totalRecurrentIncome, currentMonthPaid, previousMonthPaid }: { monthlyBurn: number; totalRecurrentIncome: number; currentMonthPaid: number; previousMonthPaid: number }) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);

  const totalIncome = totalRecurrentIncome;
  const net = totalIncome - monthlyBurn;

  const currentRecurringExpenses = currentMonthPaid;
  const prevRecurringExpenses = previousMonthPaid;

  return (
    <div className="relative">
      <button
        onClick={() => setOpen(!open)}
        className={cn(
          "w-10 h-10 rounded-xl bg-error-container flex items-center justify-center hover:scale-105 active:scale-95 transition-all duration-200",
          open && "scale-110 ring-2 ring-error/20"
        )}
      >
        <span className="material-symbols-outlined text-on-error-container text-xl">local_fire_department</span>
      </button>

      {open && (
        <>
          <div className="fixed inset-0 z-40" onClick={() => setOpen(false)} />
          <div className="absolute top-full right-0 mt-2 z-50 w-72 bg-surface-container-lowest rounded-xl shadow-[0px_12px_32px_rgba(11,28,48,0.15)] border border-outline-variant/10 overflow-hidden font-normal tracking-normal animate-in fade-in slide-in-from-top-2 duration-200">
            <div className="p-5 space-y-4">
              <div className="flex items-center gap-2">
                <div className="w-7 h-7 rounded-lg bg-error-container flex items-center justify-center">
                  <span className="material-symbols-outlined text-on-error-container text-sm">local_fire_department</span>
                </div>
                <span className="text-xs font-bold uppercase tracking-widest text-on-surface">{t("recurrent.monthlyBurn")}</span>
              </div>

              <div className="space-y-3">
                <div className="flex justify-between items-baseline">
                  <span className="text-xs text-on-surface-variant">{t("common.expenses")}</span>
                  <span className="text-lg font-black text-error">{formatCurrency(monthlyBurn)}</span>
                </div>
                <div className="flex justify-between items-baseline">
                  <span className="text-xs text-on-surface-variant">{t("common.income")}</span>
                  <span className="text-lg font-black text-on-tertiary-fixed-variant">+{formatCurrency(totalIncome)}</span>
                </div>
                <div className="border-t border-outline-variant/15 pt-3 flex justify-between items-baseline">
                  <span className="text-xs font-bold text-on-surface">{t("recurrent.net")}</span>
                  <span className={cn("text-lg font-black", net >= 0 ? "text-on-tertiary-fixed-variant" : "text-error")}>
                    {net >= 0 ? "+" : ""}{formatCurrency(net)}
                  </span>
                </div>
              </div>

              <div className="flex items-center gap-1.5">
                <TrendBadge
                  current={currentRecurringExpenses}
                  previous={prevRecurringExpenses}
                  variant="dark"
                />
                <span className="text-[10px] text-on-surface-variant">{t("recurrent.vsLastMonth")}</span>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}

export default function RecurrentPage() {
  const { t } = useTranslation();
  const { canCreateRecurrent, canUpdateRecurrent, canDeleteRecurrent } = usePermissions();
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [addOpen, setAddOpen] = useState(false);
  const [filterOpen, setFilterOpen] = useState(false);
  const [editItem, setEditItem] = useState<RecurrentTransaction | null>(null);
  const [deleteItem, setDeleteItem] = useState<RecurrentTransaction | null>(null);

  // Filter state
  const [filterMerchant, setFilterMerchant] = useState("");
  const [filterCadence, setFilterCadence] = useState<string | null>(null);
  const [filterCurrentMonth, setFilterCurrentMonth] = useState(false);

  // Build API filters
  const apiFilters: Record<string, string | number | boolean | undefined> = {
    page,
    page_size: pageSize,
  };
  if (filterMerchant) apiFilters["merchant[ilike]"] = filterMerchant;
  if (filterCadence) apiFilters["cadence[eq]"] = filterCadence.toLowerCase();

  const {
    recurrentTransactions,
    total,
    totalPages,
    hasNext,
    hasPrev,
    isLoading,
    isError,
    refetch,
  } = useRecurrentForDisplay(apiFilters);
  const { data: burn } = useRecurrentBurn();
  const deleteRecurrent = useDeleteRecurrent();

  const [expandedGroups, setExpandedGroups] = useState<Set<string>>(new Set());

  const toggleGroup = (name: string) => {
    setExpandedGroups((prev) => {
      const next = new Set(prev);
      if (next.has(name)) next.delete(name);
      else next.add(name);
      return next;
    });
  };

  // Expand all groups when data first loads
  if (recurrentTransactions.length > 0 && expandedGroups.size === 0) {
    const allGroups = new Set<string>(recurrentTransactions.map((tx: RecurrentTransaction) => tx.categoryGroup).filter(Boolean));
    if (allGroups.size > 0) setExpandedGroups(allGroups);
  }

  // Group visible transactions (already paginated by server)
  const grouped: Record<string, RecurrentTransaction[]> = {};
  for (const tx of recurrentTransactions) {
    if (!grouped[tx.categoryGroup]) grouped[tx.categoryGroup] = [];
    grouped[tx.categoryGroup].push(tx);
  }

  const monthlyBurn = burn?.total_expenses ?? 0;
  const totalRecurrentIncome = burn?.total_income ?? 0;

  // Month overview: expected vs received (from burn endpoint)
  const expectedExpenses = monthlyBurn;
  const expectedIncome = totalRecurrentIncome;

  // Linked transactions tracking — these are placeholders until a dashboard endpoint exists
  const receivedIncome = 0;
  const receivedExpenses = 0;

  const start = (page - 1) * pageSize;
  const end = Math.min(start + pageSize, total);

  const hasActiveFilters = !!filterMerchant || !!filterCadence || filterCurrentMonth;

  function handlePageSizeChange(newSize: number) {
    setPageSize(newSize);
    setPage(1);
  }

  if (isLoading) return <div className="max-w-7xl mx-auto"><PageHeader title={t("recurrent.title")} subtitle={t("recurrent.subtitle")} /><TableSkeleton rows={8} /></div>;
  if (isError) return <div className="max-w-7xl mx-auto"><PageHeader title={t("recurrent.title")} subtitle={t("recurrent.subtitle")} /><QueryError message="Failed to load recurrent transactions." onRetry={() => refetch()} /></div>;

  if (total === 0) {
    return (
      <div className="max-w-7xl mx-auto">
        <PageHeader
          title={t("recurrent.title")}
          subtitle={t("recurrent.subtitle")}
        />
        <EmptyState
          icon={hasActiveFilters ? "filter_list_off" : "autorenew"}
          title={hasActiveFilters ? t("recurrent.emptyFilterTitle") : t("recurrent.emptyTitle")}
          description={hasActiveFilters
            ? t("recurrent.emptyFilterDescription")
            : t("recurrent.emptyDescription")
          }
          action={hasActiveFilters
            ? { label: t("recurrent.clearFilters"), onClick: () => { setFilterMerchant(""); setFilterCadence(null); setFilterCurrentMonth(false); } }
            : canCreateRecurrent
              ? { label: t("recurrent.newItem"), onClick: () => setAddOpen(true) }
              : undefined
          }
        />
        <RecurrentItemSheet key="add" open={addOpen} onOpenChange={setAddOpen} />
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto">
      <PageHeader
        title={
          <span className="flex items-center gap-3">
            {t("recurrent.title")}
            <BurnIndicator monthlyBurn={monthlyBurn} totalRecurrentIncome={totalRecurrentIncome} currentMonthPaid={burn?.current_month_paid ?? 0} previousMonthPaid={burn?.previous_month_paid ?? 0} />
          </span>
        }
        subtitle={t("recurrent.subtitle")}
      />

      {/* Actions */}
      <div className="flex flex-wrap items-center gap-4 mb-6 justify-end">
        <button
          onClick={() => setFilterOpen(true)}
          className={cn(
            "flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors shadow-ambient",
            hasActiveFilters
              ? "bg-primary-container text-on-primary"
              : "text-on-surface-variant bg-surface-container-lowest hover:bg-surface-container-high"
          )}
        >
          <span className="material-symbols-outlined text-sm">filter_list</span>
          {t("common.filter")}
          {hasActiveFilters && <span className="w-1.5 h-1.5 rounded-full bg-tertiary-fixed" />}
        </button>
        {canCreateRecurrent && (
          <button
            onClick={() => setAddOpen(true)}
            className="flex items-center gap-2 px-5 py-2 bg-primary-container text-on-primary rounded-lg text-sm font-semibold shadow-ambient hover:opacity-90 transition-opacity"
          >
            <span className="material-symbols-outlined text-sm">add</span>
            {t("recurrent.newItem")}
          </button>
        )}
      </div>

      <div className="grid grid-cols-12 gap-8 items-start">
      {/* Table */}
      <div className={cn("transition-all duration-300", filterCurrentMonth ? "col-span-12 lg:col-span-9" : "col-span-12")}>
      <div className="bg-surface-container-lowest rounded-xl shadow-ambient overflow-hidden">
        <table className="w-full text-left border-separate border-spacing-y-0 table-fixed">
          <thead>
            <tr className="border-b border-outline-variant/10 text-on-surface-variant text-xs font-semibold uppercase tracking-widest bg-surface-container-low/30">
              <th className="px-6 py-4 w-[22%]">{t("recurrent.tableHeaders.merchant")}</th>
              <th className="px-6 py-4 w-[18%]">{t("recurrent.tableHeaders.description")}</th>
              <th className="px-6 py-4 w-[14%]">{t("recurrent.tableHeaders.repeats")}</th>
              <th className="px-6 py-4 w-[18%]">{t("recurrent.tableHeaders.nextBillingDate")}</th>
              <th className="px-6 py-4 w-[16%]">{t("recurrent.tableHeaders.amount")}</th>
              <th className="px-6 py-4 w-[12%]">{t("recurrent.tableHeaders.paid")}</th>
            </tr>
          </thead>
          <tbody className="text-sm">
            {(Object.entries(grouped) as [string, RecurrentTransaction[]][]).map(([groupName, items]) => {
              const isExpanded = expandedGroups.has(groupName);

              return (
                <Fragment key={groupName}>
                  {/* Group Header */}
                  <tr
                    onClick={() => toggleGroup(groupName)}
                    className="bg-surface-container-low/50 cursor-pointer hover:bg-surface-container-low transition-colors"
                  >
                    <td className="px-6 py-3" colSpan={4}>
                      <div className="flex items-center gap-3">
                        <span
                          className="material-symbols-outlined text-on-surface-variant transition-transform duration-200"
                          style={{ transform: isExpanded ? "rotate(0deg)" : "rotate(-90deg)" }}
                        >
                          expand_more
                        </span>
                        <span className="font-bold text-sm uppercase tracking-wider text-on-surface">
                          {groupName}
                        </span>
                        <span className="px-2 py-0.5 bg-surface-container-high rounded-full text-[10px] text-on-surface-variant font-bold">
                          {items.length} {t("recurrent.items")}
                        </span>
                      </div>
                    </td>
                    <td colSpan={2} />

                  </tr>
                  {/* Group Items */}
                  {isExpanded && items.map((tx) => (
                    <tr
                      key={tx.id}
                      onClick={() => setEditItem(tx)}
                      className="hover:bg-surface-container-high/30 transition-colors cursor-pointer group"
                    >
                      <td className="px-6 py-5 font-semibold text-on-surface pl-14">
                        {tx.merchant}
                      </td>
                      <td className="px-6 py-5 text-on-surface-variant">
                        {tx.category}
                      </td>
                      <td className="px-6 py-5">
                        <span className="px-2 py-1 bg-surface-container text-on-surface-variant text-[11px] font-bold rounded uppercase">
                          {tx.cadence}
                        </span>
                      </td>
                      <td className="px-6 py-5 text-on-surface-variant">
                        {tx.cycles[0]?.billingDate ?? "—"}
                      </td>
                      <td className={cn("px-6 py-5 font-semibold", tx.isIncome ? "text-on-tertiary-fixed-variant" : "text-on-surface")}>
                        {formatCurrency(tx.amount)}
                      </td>
                      <td className="px-6 py-5">
                        <div className="flex items-center justify-between">
                          {(() => {
                            const paidCount = tx.cycles.filter((c) => c.isPaid).length;
                            const totalCycles = tx.cycles.length;
                            if (totalCycles <= 1) {
                              const paid = paidCount > 0;
                              return (
                                <span
                                  className="material-symbols-outlined"
                                  style={{ fontVariationSettings: "'FILL' 1", color: paid ? "#4edea3" : "#c6c6cd" }}
                                  title={paid ? t("recurrent.paidThisCycle") : t("recurrent.notPaidYet")}
                                >
                                  {paid ? "check_circle" : "radio_button_unchecked"}
                                </span>
                              );
                            }
                            return (
                              <span className="text-xs font-bold text-on-surface-variant" title={`${paidCount} of ${totalCycles} cycles paid`}>
                                {paidCount}/{totalCycles}
                              </span>
                            );
                          })()}
                          {canDeleteRecurrent && (
                            <button
                              onClick={(e) => { e.stopPropagation(); setDeleteItem(tx); }}
                              className="p-1.5 rounded-lg text-on-surface-variant opacity-0 group-hover:opacity-100 hover:bg-error-container/30 hover:text-error transition-all"
                            >
                              <span className="material-symbols-outlined text-[18px]">delete</span>
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </Fragment>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      <div className="mt-6 flex items-center justify-between text-on-surface-variant">
        <div className="flex items-center gap-4">
          <span className="text-xs font-medium">
            {t("common.showing")} {start + 1}-{end} {t("common.of")} {total}
          </span>
          <div className="flex items-center gap-2">
            <span className="text-xs text-on-surface-variant">{t("common.rows")}</span>
            <div className="flex items-center bg-surface-container-lowest rounded-lg shadow-ambient">
              {PAGE_SIZE_OPTIONS.map((size) => (
                <button
                  key={size}
                  onClick={() => handlePageSizeChange(size)}
                  className={cn(
                    "px-3 py-1.5 text-xs font-medium rounded-lg transition-all",
                    pageSize === size
                      ? "bg-primary-container text-on-primary"
                      : "text-on-surface-variant hover:text-on-surface"
                  )}
                >
                  {size}
                </button>
              ))}
            </div>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-xs font-medium">
            {t("common.page")} {page} {t("common.of")} {totalPages}
          </span>
          <div className="flex gap-2">
            <button
              onClick={() => setPage((p) => p - 1)}
              disabled={!hasPrev}
              className="p-2 bg-surface-container-lowest rounded-lg hover:bg-surface-container-high transition-all shadow-ambient disabled:bg-surface-dim disabled:text-on-surface-variant/40 disabled:shadow-none"
            >
              <span className="material-symbols-outlined text-[18px]">chevron_left</span>
            </button>
            <button
              onClick={() => setPage((p) => p + 1)}
              disabled={!hasNext}
              className="p-2 bg-surface-container-lowest rounded-lg hover:bg-surface-container-high transition-all shadow-ambient disabled:bg-surface-dim disabled:text-on-surface-variant/40 disabled:shadow-none"
            >
              <span className="material-symbols-outlined text-[18px]">chevron_right</span>
            </button>
          </div>
        </div>
      </div>
      </div>

      {/* Sidebar */}
      <div className="col-span-12 lg:col-span-3 sticky top-24">
        {filterCurrentMonth && (
          <div className="bg-surface-container-lowest rounded-xl shadow-ambient flex flex-col overflow-hidden animate-in fade-in slide-in-from-right-4 duration-300">
            {/* Income (dark section) */}
            <div className="bg-primary-container p-5 text-on-primary relative overflow-hidden">
              <div className="relative z-10">
                <div className="flex items-center gap-2 mb-3">
                  <span className="material-symbols-outlined text-on-primary/70 text-sm">trending_up</span>
                  <span className="text-[10px] font-bold uppercase tracking-widest text-on-primary/50">{t("common.income")}</span>
                </div>
                <div className="space-y-2">
                  <div className="flex justify-between items-baseline">
                    <div className="flex items-center gap-1">
                      <span className="text-[11px] text-on-primary/60">{t("recurrent.sidebar.expected")}</span>
                      <div className="relative group/tip">
                        <span className="material-symbols-outlined text-on-primary/40 text-[12px] cursor-help">info</span>
                        <div className="absolute bottom-full right-0 mb-2 px-3 py-2 bg-surface-container-lowest text-on-surface text-[11px] rounded-lg leading-relaxed w-48 opacity-0 invisible group-hover/tip:opacity-100 group-hover/tip:visible transition-all duration-200 shadow-ambient pointer-events-none z-10">
                          {t("recurrent.sidebar.incomeTooltip")}
                        </div>
                      </div>
                    </div>
                    <span className="text-sm font-bold tabular-nums">{formatCurrency(expectedIncome)}</span>
                  </div>
                  <div className="flex justify-between items-baseline">
                    <span className="text-[11px] text-on-primary/60">{t("recurrent.sidebar.received")}</span>
                    <span className="text-sm font-bold text-[#34d399] tabular-nums">{formatCurrency(receivedIncome)}</span>
                  </div>
                  <div className="h-1 w-full bg-on-primary/10 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-tertiary-fixed rounded-full transition-all"
                      style={{ width: `${expectedIncome > 0 ? Math.min((receivedIncome / expectedIncome) * 100, 100) : 0}%` }}
                    />
                  </div>
                </div>
              </div>
              <div className="absolute -bottom-6 -right-6 w-20 h-20 bg-on-primary/5 rounded-full blur-2xl" />
            </div>

            {/* Expenses (white section) */}
            <div className="p-5 space-y-3">
              <div className="flex items-center gap-2">
                <span className="material-symbols-outlined text-error text-sm">trending_down</span>
                <span className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">{t("common.expenses")}</span>
              </div>
              <div className="space-y-2">
                <div className="flex justify-between items-baseline">
                  <div className="flex items-center gap-1">
                    <span className="text-[11px] text-on-surface-variant">{t("recurrent.sidebar.expected")}</span>
                    <div className="relative group/tip2">
                      <span className="material-symbols-outlined text-on-surface-variant/40 text-[12px] cursor-help">info</span>
                      <div className="absolute bottom-full right-0 mb-2 px-3 py-2 bg-primary-container text-on-primary text-[11px] rounded-lg leading-relaxed w-48 opacity-0 invisible group-hover/tip2:opacity-100 group-hover/tip2:visible transition-all duration-200 shadow-ambient pointer-events-none z-10">
                        {t("recurrent.sidebar.expenseTooltip")}
                      </div>
                    </div>
                  </div>
                  <span className="text-sm font-bold text-error tabular-nums">-{formatCurrency(expectedExpenses)}</span>
                </div>
                <div className="flex justify-between items-baseline">
                  <span className="text-[11px] text-on-surface-variant">{t("recurrent.sidebar.paid")}</span>
                  <span className="text-sm font-bold text-on-surface tabular-nums">-{formatCurrency(receivedExpenses)}</span>
                </div>
                <div className="h-1 w-full bg-surface-container-low rounded-full overflow-hidden">
                  <div
                    className="h-full bg-error/60 rounded-full transition-all"
                    style={{ width: `${expectedExpenses > 0 ? Math.min((receivedExpenses / expectedExpenses) * 100, 100) : 0}%` }}
                  />
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
      </div>

      {/* Modals */}
      <RecurrentItemSheet key="add" open={addOpen} onOpenChange={setAddOpen} />
      <RecurrentItemSheet
        key={editItem?.id ?? "edit"}
        open={!!editItem}
        onOpenChange={(v) => { if (!v) setEditItem(null); }}
        item={editItem}
        readOnly={!canUpdateRecurrent}
      />
      <RecurrentFilterSheet
        open={filterOpen}
        onOpenChange={setFilterOpen}
        onApply={(f) => {
          setFilterMerchant(f.merchant);
          setFilterCadence(f.cadence);
          setFilterCurrentMonth(f.currentMonthOnly);
          setPage(1);
        }}
      />
      <Dialog open={!!deleteItem} onOpenChange={(v) => { if (!v) setDeleteItem(null); }}>
        <DialogContent className="bg-surface-container-lowest rounded-xl max-w-[440px] p-0 border-none shadow-ambient">
          <div className="p-8 flex flex-col items-center text-center">
            <div className="w-14 h-14 bg-error-container flex items-center justify-center mb-6 rounded-lg">
              <span className="material-symbols-outlined text-error text-[28px]">delete</span>
            </div>
            <h2 className="text-2xl font-bold text-on-surface mb-3">{t("recurrent.deleteDialog.title")}</h2>
            <p className="text-on-surface-variant leading-relaxed mb-8">
              {t("recurrent.deleteDialog.message")}
            </p>
            <div className="w-full grid grid-cols-2 gap-3">
              <button
                onClick={() => setDeleteItem(null)}
                className="w-full py-3 rounded-lg text-on-surface font-semibold bg-surface-container-low hover:bg-surface-container-high transition-colors"
              >
                {t("common.cancel")}
              </button>
              <button
                onClick={() => {
                  if (!deleteItem) return;
                  const name = deleteItem.merchant;
                  deleteRecurrent.mutate(deleteItem.id, {
                    onSuccess: () => {
                      setDeleteItem(null);
                      toast.custom(() => (
                        <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-[#4edea3]">
                          <div className="w-10 h-10 bg-tertiary-fixed rounded-lg flex items-center justify-center shrink-0">
                            <span className="material-symbols-outlined text-on-tertiary-fixed font-bold">check</span>
                          </div>
                          <div className="flex flex-col">
                            <p className="text-on-surface font-bold text-sm tracking-tight">{t("recurrent.deleteDialog.deleted")}</p>
                            <p className="text-on-surface-variant text-xs font-medium">{name}</p>
                          </div>
                        </div>
                      ), { position: "bottom-left", duration: 4000 });
                    },
                  });
                }}
                className="w-full py-3 rounded-lg bg-error text-on-primary font-semibold hover:opacity-90 transition-opacity"
              >
                {t("common.delete")}
              </button>
            </div>
          </div>
          {deleteItem && (
            <div className="bg-surface-container-low px-8 py-4 border-t border-outline-variant/10 flex justify-between items-center rounded-b-xl">
              <div className="flex items-center gap-2">
                <span className="material-symbols-outlined text-on-surface-variant text-[18px]">autorenew</span>
                <span className="text-[11px] font-medium text-on-surface-variant uppercase tracking-wider">{deleteItem.merchant}</span>
              </div>
              <span className="text-[11px] font-bold text-on-surface">
                {formatCurrency(Math.abs(deleteItem.amount))}/{deleteItem.cadence}
              </span>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
