"use client";

import { useState, useCallback } from "react";
import { addMonths, subMonths, startOfMonth, endOfMonth } from "date-fns";
import { PageHeader } from "@/components/layout/page-header";
import { MonthNavigator } from "@/components/shared/month-navigator";
import { FinancialCalendar } from "@/components/transactions/financial-calendar";
import { AddTransactionSheet } from "@/components/transactions/add-transaction-sheet";
import { FilterSheet, type TransactionFilterValues } from "@/components/transactions/filter-sheet";
import { ImportDialog } from "@/components/transactions/import-dialog";
import { ExportDialog } from "@/components/transactions/export-dialog";
import { UpdateTransactionSheet } from "@/components/transactions/update-transaction-sheet";
import { DeleteTransactionDialog } from "@/components/transactions/delete-transaction-dialog";
import { useTransactionsForDisplay } from "@/hooks/use-transactions";
import { TableSkeleton, QueryError } from "@/components/shared/page-skeleton";
import { EmptyState } from "@/components/shared/empty-state";
import { upcomingPayments } from "@/lib/mock-data"; // Dashboard endpoint doesn't exist yet
import type { Transaction } from "@/types";
import { formatCurrency } from "@/lib/currency";
import { format } from "date-fns";
import { cn } from "@/lib/utils";

type View = "table" | "calendar";

function ViewToggle({ view, onChange }: { view: View; onChange: (v: View) => void }) {
  return (
    <div className="relative grid grid-cols-2 bg-surface-container-low rounded-lg p-1 shadow-ambient">
      {/* Sliding indicator */}
      <div
        className={cn(
          "absolute top-1 bottom-1 left-1 w-[calc(50%-4px)] bg-primary-container rounded-lg shadow-sm transition-all duration-300 ease-in-out",
          view === "calendar" && "translate-x-[calc(100%+4px)]"
        )}
      />
      <button
        onClick={() => onChange("table")}
        className={cn(
          "relative z-10 flex items-center justify-center gap-1.5 px-4 py-2 rounded-lg text-xs font-bold uppercase tracking-wider transition-colors duration-200",
          view === "table"
            ? "text-on-primary-container"
            : "text-on-surface-variant hover:text-on-surface"
        )}
      >
        <span className="material-symbols-outlined text-[16px]">table_rows</span>
        Table
      </button>
      <button
        onClick={() => onChange("calendar")}
        className={cn(
          "relative z-10 flex items-center justify-center gap-1.5 px-4 py-2 rounded-lg text-xs font-bold uppercase tracking-wider transition-colors duration-200",
          view === "calendar"
            ? "text-on-primary-container"
            : "text-on-surface-variant hover:text-on-surface"
        )}
      >
        <span className="material-symbols-outlined text-[16px]">calendar_month</span>
        Calendar
      </button>
    </div>
  );
}


function TableControls({
  onAdd,
  onImport,
  onFilter,
  onExport,
  hasActiveFilters,
}: {
  onAdd: () => void;
  onImport: () => void;
  onFilter: () => void;
  onExport: () => void;
  hasActiveFilters?: boolean;
}) {
  return (
    <div className="flex items-center justify-between mb-4">
      <div className="flex items-center gap-3">
        <button
          onClick={onAdd}
          className="px-5 py-2.5 bg-primary-container text-on-primary-container rounded-lg text-xs font-bold uppercase tracking-wider hover:opacity-95 active:scale-[0.98] transition-all flex items-center gap-2 shadow-ambient"
        >
          <span className="material-symbols-outlined text-sm">add</span>
          Add Transaction
        </button>
        <button
          onClick={onImport}
          className="px-5 py-2.5 bg-secondary-container text-on-secondary-container rounded-lg text-xs font-bold uppercase tracking-wider hover:opacity-90 transition-all flex items-center gap-2"
        >
          <span className="material-symbols-outlined text-sm">upload</span>
          Import
        </button>
      </div>
      <div className="flex items-center gap-3">
        <button
          onClick={onFilter}
          className={cn(
            "px-5 py-2.5 rounded-lg text-xs font-bold uppercase tracking-wider transition-all flex items-center gap-2 shadow-ambient",
            hasActiveFilters
              ? "bg-primary-container text-on-primary"
              : "bg-surface-container-lowest text-on-surface-variant hover:bg-surface-container-high"
          )}
        >
          <span className="material-symbols-outlined text-lg">filter_list</span>
          Filter
          {hasActiveFilters && <span className="w-1.5 h-1.5 rounded-full bg-tertiary-fixed" />}
        </button>
        <button
          onClick={onExport}
          className="p-2.5 bg-surface-container-lowest rounded-lg text-on-surface-variant hover:bg-surface-container-high transition-all flex items-center justify-center shadow-ambient"
          title="Export"
        >
          <span className="material-symbols-outlined text-lg">download</span>
        </button>
      </div>
    </div>
  );
}

const PAGE_SIZE_OPTIONS = [10, 20, 50];

function TransactionTable({
  onAdd,
  onImport,
  onFilter,
  onExport,
  onRowClick,
  onDelete,
  transactions: visible,
  pagination,
  isLoading,
  isError,
  onRetry,
  page,
  pageSize,
  onPageChange,
  onPageSizeChange,
  hasActiveFilters,
}: {
  onAdd: () => void;
  onImport: () => void;
  onFilter: () => void;
  onExport: () => void;
  onRowClick: (tx: Transaction) => void;
  onDelete: (tx: Transaction) => void;
  hasActiveFilters?: boolean;
  transactions: Transaction[];
  pagination: { total: number; page: number; pageSize: number; totalPages: number; hasNext: boolean; hasPrev: boolean } | null;
  isLoading: boolean;
  isError: boolean;
  onRetry: () => void;
  page: number;
  pageSize: number;
  onPageChange: (p: number) => void;
  onPageSizeChange: (s: number) => void;
}) {
  const total = pagination?.total ?? 0;
  const totalPages = pagination?.totalPages ?? 0;
  const start = (page - 1) * pageSize;
  const end = Math.min(start + pageSize, total);
  const hasPrev = pagination?.hasPrev ?? false;
  const hasNext = pagination?.hasNext ?? false;

  if (isLoading) return <div><TableControls onAdd={onAdd} onImport={onImport} onFilter={onFilter} onExport={onExport} hasActiveFilters={hasActiveFilters} /><TableSkeleton rows={pageSize} /></div>;
  if (isError) return <div><TableControls onAdd={onAdd} onImport={onImport} onFilter={onFilter} onExport={onExport} hasActiveFilters={hasActiveFilters} /><QueryError message="Failed to load transactions." onRetry={onRetry} /></div>;

  if (total === 0) {
    return (
      <div>
        <TableControls onAdd={onAdd} onImport={onImport} onFilter={onFilter} onExport={onExport} hasActiveFilters={hasActiveFilters} />
        <EmptyState
          icon="receipt_long"
          title="No transactions yet"
          description="Record your first transaction to start tracking your income and expenses."
          action={{ label: "Add Transaction", onClick: onAdd }}
        />
      </div>
    );
  }

  return (
    <div>
      <TableControls onAdd={onAdd} onImport={onImport} onFilter={onFilter} onExport={onExport} hasActiveFilters={hasActiveFilters} />
      <section className="bg-surface-container-lowest rounded-xl shadow-ambient overflow-hidden">
        <table className="w-full text-left border-collapse table-fixed">
          <thead className="text-on-surface-variant text-xs font-semibold uppercase tracking-widest bg-surface-container-low/30">
            <tr>
              <th className="py-4 pl-6 w-[14%]">Date</th>
              <th className="py-4 w-[14%]">Category</th>
              <th className="py-4 w-[22%]">Payee</th>
              <th className="py-4 w-[14%] text-right">Amount</th>
              <th className="py-4 w-[16%] pl-4">Account</th>
              <th className="py-4 pr-6 w-[20%]">Notes</th>
            </tr>
          </thead>
          <tbody className="text-sm">
            {visible.map((tx) => (
              <tr
                key={tx.id}
                onClick={() => onRowClick(tx)}
                className="hover:bg-surface-container-high transition-all cursor-pointer group"
              >
                <td className="py-4 pl-6 text-on-surface-variant">
                  {format(new Date(tx.date), "MMM dd, yyyy")}
                </td>
                <td className="py-4">
                  <span className="px-2 py-1 bg-surface-container-high text-on-surface-variant text-[10px] font-bold uppercase tracking-wider rounded">
                    {tx.categoryGroup}
                  </span>
                </td>
                <td className="py-4 font-semibold text-on-surface">
                  {tx.payee}
                </td>
                <td className="py-4 text-right">
                  <span
                    className={
                      tx.isIncome
                        ? "text-on-tertiary-fixed-variant font-bold"
                        : "text-on-surface font-medium"
                    }
                  >
                    {tx.isIncome ? "+ " : "- "}
                    {formatCurrency(Math.abs(tx.amount))}
                  </span>
                </td>
                <td className="py-4 text-on-surface-variant pl-4">
                  {tx.account}
                </td>
                <td className="py-4 pr-6 text-on-surface-variant">
                  <div className="flex items-center justify-between">
                    <span className="truncate">{tx.notes}</span>
                    <button
                      onClick={(e) => { e.stopPropagation(); onDelete(tx); }}
                      className="p-1.5 rounded-lg text-on-surface-variant opacity-0 group-hover:opacity-100 hover:bg-error-container/30 hover:text-error transition-all shrink-0 ml-2"
                    >
                      <span className="material-symbols-outlined text-[18px]">delete</span>
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
      {/* Pagination */}
      <div className="mt-6 flex items-center justify-between text-on-surface-variant">
        <div className="flex items-center gap-4">
          <span className="text-xs font-medium">
            Showing {start + 1}-{end} of {total}
          </span>
          <div className="flex items-center gap-2">
            <span className="text-xs text-on-surface-variant">Rows</span>
            <div className="flex items-center bg-surface-container-lowest rounded-lg shadow-ambient">
              {PAGE_SIZE_OPTIONS.map((size) => (
                <button
                  key={size}
                  onClick={() => onPageSizeChange(size)}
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
            Page {page} of {totalPages}
          </span>
          <div className="flex gap-2">
            <button
              onClick={() => onPageChange(page - 1)}
              disabled={!hasPrev}
              className="p-2 bg-surface-container-lowest rounded-lg hover:bg-surface-container-high transition-all shadow-ambient disabled:bg-surface-dim disabled:text-on-surface-variant/40 disabled:shadow-none"
            >
              <span className="material-symbols-outlined text-[18px]">chevron_left</span>
            </button>
            <button
              onClick={() => onPageChange(page + 1)}
              disabled={!hasNext}
              className="p-2 bg-surface-container-lowest rounded-lg hover:bg-surface-container-high transition-all shadow-ambient disabled:bg-surface-dim disabled:text-on-surface-variant/40 disabled:shadow-none"
            >
              <span className="material-symbols-outlined text-[18px]">chevron_right</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

function TableSidebarSkeleton({ month, onPrev, onNext, onSelect }: { month: Date; onPrev: () => void; onNext: () => void; onSelect: (m: Date) => void }) {
  return (
    <div className="flex flex-col gap-4">
      <MonthNavigator month={month} onPrev={onPrev} onNext={onNext} onSelect={onSelect} />
      <div className="bg-surface-container-lowest rounded-lg flex flex-col overflow-hidden shadow-ambient animate-pulse">
        <div className="bg-primary p-6">
          <div className="h-3 bg-on-primary/20 rounded w-24 mb-4" />
          <div className="h-7 bg-on-primary/20 rounded w-32 mb-6" />
          <div className="pt-6 border-t border-on-primary/10 space-y-2">
            <div className="h-3 bg-on-primary/20 rounded w-12" />
            <div className="h-5 bg-on-primary/20 rounded w-24" />
          </div>
        </div>
        <div className="p-6 space-y-4">
          <div className="h-3 bg-surface-container-low rounded w-16" />
          {[...Array(3)].map((_, i) => (
            <div key={i} className="flex justify-between">
              <div className="h-4 bg-surface-container-low rounded w-24" />
              <div className="h-4 bg-surface-container-low rounded w-16" />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function TableSidebar({ month, onPrev, onNext, onSelect, transactions: txs, isLoading }: { month: Date; onPrev: () => void; onNext: () => void; onSelect: (m: Date) => void; transactions: Transaction[]; isLoading: boolean }) {
  if (isLoading) return <TableSidebarSkeleton month={month} onPrev={onPrev} onNext={onNext} onSelect={onSelect} />;

  const totalIncome = txs
    .filter((t) => t.isIncome)
    .reduce((sum, t) => sum + t.amount, 0);
  const totalExpenses = txs
    .filter((t) => !t.isIncome)
    .reduce((sum, t) => sum + Math.abs(t.amount), 0);
  const net = totalIncome - totalExpenses;

  // Expense breakdown by category group
  const expensesByGroup: Record<string, number> = {};
  txs
    .filter((t) => !t.isIncome)
    .forEach((t) => {
      expensesByGroup[t.categoryGroup] =
        (expensesByGroup[t.categoryGroup] || 0) + Math.abs(t.amount);
    });

  return (
    <div className="flex flex-col gap-4">
      <MonthNavigator month={month} onPrev={onPrev} onNext={onNext} onSelect={onSelect} />

      {/* Financial Overview Card */}
      <div className="bg-surface-container-lowest rounded-lg flex flex-col overflow-hidden shadow-ambient">
        {/* Monthly Income (dark section) */}
        <div className="bg-primary p-6 text-on-primary">
          <span className="text-[10px] font-bold text-on-primary/50 uppercase tracking-widest">
            Monthly Income
          </span>
          <h2 className="text-2xl font-bold tracking-tighter mt-1">
            {formatCurrency(totalIncome)}
          </h2>
          {/* Net */}
          <div className="mt-6 pt-6 border-t border-on-primary/10 flex justify-between items-center">
            <div>
              <span className="text-[10px] font-bold text-on-primary/40 uppercase tracking-widest">
                Net
              </span>
              <p className={`text-lg font-semibold ${net >= 0 ? "text-[#34d399]" : "text-error"}`}>
                {net >= 0 ? "+" : "-"}{formatCurrency(Math.abs(net))}
              </p>
            </div>
            <div className="bg-on-primary/10 text-on-primary/40 px-2 py-1 text-[10px] font-bold flex items-center gap-1 rounded">
              <span className="material-symbols-outlined text-xs">trending_flat</span>
              --%
            </div>
          </div>
        </div>

        {/* Expenses List (white section) */}
        <div className="p-6">
          <h3 className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant mb-6">
            Expenses
          </h3>
          <div className="space-y-5">
            {Object.entries(expensesByGroup).map(([group, amount]) => {
              const budgetPercent = Math.round(
                (amount / totalExpenses) * 100
              );
              return (
                <div key={group} className="flex justify-between items-center">
                  <div className="flex flex-col">
                    <span className="text-xs font-semibold text-on-surface">
                      {group}
                    </span>
                    <span className="text-[10px] text-on-surface-variant font-medium mt-0.5">
                      {budgetPercent}% of total
                    </span>
                  </div>
                  <span className="text-sm font-bold text-on-surface">
                    {formatCurrency(amount)}
                  </span>
                </div>
              );
            })}
          </div>
          <div className="mt-8 pt-6 border-t border-outline-variant/15 flex justify-between items-baseline">
            <span className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">
              Total
            </span>
            <span className="text-xl font-bold tracking-tight text-on-surface">
              {formatCurrency(totalExpenses)}
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}

function CalendarSidebarSkeleton({ month, onPrev, onNext, onSelect }: { month: Date; onPrev: () => void; onNext: () => void; onSelect: (m: Date) => void }) {
  return (
    <div className="space-y-6">
      <MonthNavigator month={month} onPrev={onPrev} onNext={onNext} onSelect={onSelect} />
      <div className="bg-primary rounded-xl p-6 animate-pulse">
        <div className="h-3 bg-on-primary/20 rounded w-24 mb-3" />
        <div className="h-8 bg-on-primary/20 rounded w-32 mb-6" />
        <div className="h-1 bg-on-primary/20 rounded-full" />
      </div>
      <div className="bg-surface-container-lowest shadow-ambient rounded-xl p-6 animate-pulse">
        <div className="h-4 bg-surface-container-low rounded w-32 mb-6" />
        {[...Array(3)].map((_, i) => (
          <div key={i} className="flex gap-4 mb-4">
            <div className="w-12 h-12 bg-surface-container-low rounded" />
            <div className="flex-1 space-y-2">
              <div className="h-3 bg-surface-container-low rounded w-24" />
              <div className="h-3 bg-surface-container-low rounded w-16" />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function CalendarSidebar({ month, onPrev, onNext, onSelect, transactions: txs, isLoading }: { month: Date; onPrev: () => void; onNext: () => void; onSelect: (m: Date) => void; transactions: Transaction[]; isLoading: boolean }) {
  if (isLoading) return <CalendarSidebarSkeleton month={month} onPrev={onPrev} onNext={onNext} onSelect={onSelect} />;

  const totalIncome = txs
    .filter((t) => t.isIncome)
    .reduce((sum, t) => sum + t.amount, 0);
  const totalExpenses = txs
    .filter((t) => !t.isIncome)
    .reduce((sum, t) => sum + Math.abs(t.amount), 0);
  const savings = totalIncome - totalExpenses;
  const goalPercent = Math.round((savings / 15000) * 100);

  return (
    <div className="space-y-6">
      <MonthNavigator month={month} onPrev={onPrev} onNext={onNext} onSelect={onSelect} />
      {/* Total Savings Card */}
      <div className="bg-primary rounded-xl p-6 text-on-primary">
        <p className="text-on-primary/60 text-[10px] font-bold uppercase tracking-widest mb-1">
          Total Savings
        </p>
        <h2 className="text-3xl font-bold mb-6">
          {formatCurrency(savings)}
        </h2>
        <div className="space-y-2">
          <div className="h-1 w-full bg-on-primary/20 rounded-full overflow-hidden">
            <div
              className="h-full bg-tertiary-fixed"
              style={{ width: `${Math.min(goalPercent, 100)}%` }}
            />
          </div>
          <div className="flex justify-between items-center text-[10px]">
            <span className="text-on-primary/60">{goalPercent}% OF MONTHLY GOAL</span>
            <span className="text-tertiary-fixed font-bold">+12.5%</span>
          </div>
        </div>
      </div>

      {/* Upcoming Payments */}
      <div className="bg-surface-container-lowest shadow-ambient rounded-xl p-6">
        <h3 className="font-bold text-sm text-on-surface mb-6 uppercase tracking-wider">
          Upcoming Payments
        </h3>
        <div className="space-y-4">
          {upcomingPayments.map((payment) => {
            const date = new Date(payment.date);
            return (
              <div key={payment.id} className="flex items-center gap-4 cursor-pointer">
                <div className="w-12 h-12 rounded bg-surface-container-low flex flex-col items-center justify-center shrink-0">
                  <span className="text-[10px] font-bold uppercase text-on-surface-variant leading-none">
                    {format(date, "MMM")}
                  </span>
                  <span className="text-lg font-bold leading-none text-on-surface">
                    {format(date, "dd")}
                  </span>
                </div>
                <div className="flex-1">
                  <p className="text-xs font-bold text-on-surface">{payment.name}</p>
                </div>
                <span className="text-xs font-bold text-on-surface">
                  {formatCurrency(payment.amount)}
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

export default function TransactionsPage() {
  const [view, setView] = useState<View>("table");
  const [month, setMonth] = useState(() => startOfMonth(new Date()));
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [addOpen, setAddOpen] = useState(false);
  const [importOpen, setImportOpen] = useState(false);
  const [filterOpen, setFilterOpen] = useState(false);
  const [exportOpen, setExportOpen] = useState(false);
  const [editTx, setEditTx] = useState<Transaction | null>(null);
  const [deleteTx, setDeleteTx] = useState<Transaction | null>(null);
  const [filters, setFilters] = useState<TransactionFilterValues>({});

  const monthStart = format(startOfMonth(month), "yyyy-MM-dd");
  const monthEnd = format(endOfMonth(month), "yyyy-MM-dd");

  // Build query params from filter state
  const filterParams: Record<string, string | number | boolean | undefined> = {};
  if (filters.payee) filterParams["payee[ilike]"] = `%${filters.payee}%`;
  if (filters.category_id) filterParams["category_id[eq]"] = filters.category_id;
  if (filters.account_id) filterParams["account_id[eq]"] = filters.account_id;
  if (filters.is_income !== undefined && filters.is_income !== null) filterParams["is_income[eq]"] = filters.is_income;
  if (filters.amount_min !== undefined) filterParams["amount[ge]"] = filters.amount_min;
  if (filters.amount_max !== undefined) filterParams["amount[le]"] = filters.amount_max;

  const { transactions, pagination, isLoading, isError, refetch } = useTransactionsForDisplay({
    "date[ge]": monthStart,
    "date[le]": monthEnd,
    sort_by: "date",
    sort_order: "desc",
    ...filterParams,
    page: view === "table" ? page : 1,
    page_size: view === "table" ? pageSize : 100,
  });

  const prevMonth = useCallback(() => { setMonth((m) => subMonths(m, 1)); setPage(1); }, []);
  const nextMonth = useCallback(() => { setMonth((m) => addMonths(m, 1)); setPage(1); }, []);
  const handleMonthSelect = useCallback((m: Date) => { setMonth(m); setPage(1); }, []);
  const monthLabel = format(month, "MMMM yyyy");

  function handlePageSizeChange(newSize: number) {
    setPageSize(newSize);
    setPage(1);
  }

  return (
    <div className="max-w-[1600px] mx-auto">
      <PageHeader
        title={view === "table" ? "Transactions" : "Financial Calendar"}
        subtitle={
          view === "table"
            ? "Manage and audit your financial movement records."
            : `Reviewing activity for ${monthLabel}`
        }
        actions={
          <ViewToggle view={view} onChange={setView} />
        }
      />

      <div className="grid grid-cols-12 gap-8 items-start">
        {/* Main content */}
        <div className="col-span-12 lg:col-span-9">
          {view === "table" ? (
            <TransactionTable
              onAdd={() => setAddOpen(true)}
              onImport={() => setImportOpen(true)}
              onFilter={() => setFilterOpen(true)}
              onExport={() => setExportOpen(true)}
              onRowClick={(tx) => setEditTx(tx)}
              onDelete={(tx) => setDeleteTx(tx)}
              transactions={transactions}
              pagination={pagination}
              isLoading={isLoading}
              isError={isError}
              onRetry={() => refetch()}
              page={page}
              pageSize={pageSize}
              onPageChange={setPage}
              onPageSizeChange={handlePageSizeChange}
              hasActiveFilters={Object.keys(filters).length > 0}
            />
          ) : (
            <FinancialCalendar
              transactions={transactions}
              month={month}
            />
          )}
        </div>

        {/* Sidebar */}
        <div className="col-span-12 lg:col-span-3">
          {view === "table"
            ? <TableSidebar month={month} onPrev={prevMonth} onNext={nextMonth} onSelect={handleMonthSelect} transactions={transactions} isLoading={isLoading} />
            : <CalendarSidebar month={month} onPrev={prevMonth} onNext={nextMonth} onSelect={handleMonthSelect} transactions={transactions} isLoading={isLoading} />
          }
        </div>
      </div>

      {/* Modals */}
      <AddTransactionSheet open={addOpen} onOpenChange={setAddOpen} />
      <UpdateTransactionSheet key={editTx?.id ?? "edit"} open={!!editTx} onOpenChange={(v) => { if (!v) setEditTx(null); }} transaction={editTx} />
      <ImportDialog open={importOpen} onOpenChange={setImportOpen} />
      <FilterSheet open={filterOpen} onOpenChange={setFilterOpen} current={filters} onApply={(f) => { setFilters(f); setPage(1); }} />
      <ExportDialog open={exportOpen} onOpenChange={setExportOpen} />
      <DeleteTransactionDialog open={!!deleteTx} onOpenChange={(v) => { if (!v) setDeleteTx(null); }} transaction={deleteTx} />
    </div>
  );
}
