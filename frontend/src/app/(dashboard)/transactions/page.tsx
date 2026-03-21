"use client";

import { useState } from "react";
import { PageHeader } from "@/components/layout/page-header";
import { FinancialCalendar } from "@/components/transactions/financial-calendar";
import { transactions, upcomingPayments } from "@/lib/mock-data";
import { formatCurrency } from "@/lib/currency";
import { format } from "date-fns";
import { cn } from "@/lib/utils";

type View = "table" | "calendar";

function ViewToggle({ view, onChange }: { view: View; onChange: (v: View) => void }) {
  return (
    <div className="flex items-center bg-surface-container-low rounded-lg p-1 shadow-ambient">
      <button
        onClick={() => onChange("table")}
        className={cn(
          "flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs font-bold uppercase tracking-wider transition-all duration-200",
          view === "table"
            ? "bg-primary-container text-on-primary-container shadow-sm"
            : "text-on-surface-variant hover:text-on-surface hover:bg-surface-container-high"
        )}
      >
        <span className="material-symbols-outlined text-[16px]">table_rows</span>
        Table
      </button>
      <button
        onClick={() => onChange("calendar")}
        className={cn(
          "flex items-center gap-1.5 px-4 py-2 rounded-lg text-xs font-bold uppercase tracking-wider transition-all duration-200",
          view === "calendar"
            ? "bg-primary-container text-on-primary-container shadow-sm"
            : "text-on-surface-variant hover:text-on-surface hover:bg-surface-container-high"
        )}
      >
        <span className="material-symbols-outlined text-[16px]">calendar_month</span>
        Calendar
      </button>
    </div>
  );
}

function MonthNavigator() {
  return (
    <div className="flex items-center justify-between bg-surface-container-lowest rounded-lg p-1 shadow-ambient">
      <button className="w-8 h-8 flex items-center justify-center text-on-surface-variant hover:bg-surface-container-high rounded-lg transition-all">
        <span className="material-symbols-outlined text-[18px]">chevron_left</span>
      </button>
      <div className="flex items-center gap-2 px-4 py-1.5 font-bold text-xs uppercase tracking-[0.15em] text-on-surface">
        <span className="material-symbols-outlined text-[18px]">calendar_month</span>
        October 2023
      </div>
      <button className="w-8 h-8 flex items-center justify-center text-on-surface-variant hover:bg-surface-container-high rounded-lg transition-all">
        <span className="material-symbols-outlined text-[18px]">chevron_right</span>
      </button>
    </div>
  );
}

function TableControls() {
  return (
    <div className="flex items-center justify-between mb-4">
      <div className="flex items-center gap-3">
        <button className="px-5 py-2.5 bg-primary-container text-on-primary-container rounded-lg text-xs font-bold uppercase tracking-wider hover:opacity-95 active:scale-[0.98] transition-all flex items-center gap-2 shadow-ambient">
          <span className="material-symbols-outlined text-sm">add</span>
          Add Transaction
        </button>
        <button className="px-5 py-2.5 bg-secondary-container text-on-secondary-container rounded-lg text-xs font-bold uppercase tracking-wider hover:opacity-90 transition-all flex items-center gap-2">
          <span className="material-symbols-outlined text-sm">upload</span>
          Import
        </button>
      </div>
      <div className="flex items-center gap-3">
        <button className="px-5 py-2.5 bg-surface-container-lowest rounded-lg text-xs font-bold uppercase tracking-wider text-on-surface-variant hover:bg-surface-container-high transition-all flex items-center gap-2 shadow-ambient">
          <span className="material-symbols-outlined text-lg">filter_list</span>
          Filter
        </button>
        <button className="p-2.5 bg-surface-container-lowest rounded-lg text-on-surface-variant hover:bg-surface-container-high transition-all flex items-center justify-center shadow-ambient" title="Export">
          <span className="material-symbols-outlined text-lg">download</span>
        </button>
      </div>
    </div>
  );
}

function TransactionTable() {
  return (
    <div>
      <TableControls />
      <div className="bg-surface-container-lowest shadow-ambient rounded overflow-hidden border border-outline-variant/10">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="text-on-surface-variant/60 uppercase tracking-widest border-b border-outline-variant/15 bg-surface-container-low/30">
                <th className="px-6 py-4 font-bold text-[10px]">Date</th>
                <th className="px-6 py-4 font-bold text-[10px]">Category</th>
                <th className="px-6 py-4 font-bold text-[10px]">Payee</th>
                <th className="px-6 py-4 font-bold text-[10px] text-right">Amount</th>
                <th className="px-6 py-4 font-bold text-[10px]">Account</th>
                <th className="px-6 py-4 font-bold text-[10px]">Notes</th>
              </tr>
            </thead>
            <tbody className="text-sm">
              {transactions.map((tx) => (
                <tr
                  key={tx.id}
                  className="group hover:bg-surface-container-high transition-all duration-200 cursor-pointer"
                >
                  <td className="px-6 py-6 text-on-surface-variant">
                    {format(new Date(tx.date), "MMM dd, yyyy")}
                  </td>
                  <td className="px-6 py-6">
                    <span className="px-2 py-1 bg-surface-container-high text-on-surface-variant text-[10px] font-bold uppercase tracking-wider">
                      {tx.categoryGroup}
                    </span>
                  </td>
                  <td className="px-6 py-6 font-semibold text-on-surface">
                    {tx.payee}
                  </td>
                  <td className="px-6 py-6 text-right">
                    <span
                      className={
                        tx.isIncome
                          ? "text-[#059669] font-bold"
                          : "text-on-surface font-medium"
                      }
                    >
                      {tx.isIncome ? "+ " : "- "}
                      {formatCurrency(Math.abs(tx.amount))}
                    </span>
                  </td>
                  <td className="px-6 py-6 text-on-surface-variant">
                    {tx.account}
                  </td>
                  <td className="px-6 py-6 text-on-surface-variant">
                    {tx.notes}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      {/* Pagination */}
      <div className="mt-6 flex items-center justify-between text-sm text-on-surface-variant">
        <span className="text-xs font-medium">
          Showing 1-{transactions.length} of {transactions.length} transactions
        </span>
        <div className="flex gap-2">
          <button className="p-2 bg-surface-container-lowest rounded-lg hover:bg-surface-container-high transition-all shadow-ambient disabled:bg-surface-dim disabled:text-on-surface-variant/40 disabled:shadow-none" disabled>
            <span className="material-symbols-outlined text-[18px]">chevron_left</span>
          </button>
          <button className="p-2 bg-surface-container-lowest rounded-lg hover:bg-surface-container-high transition-all shadow-ambient disabled:bg-surface-dim disabled:text-on-surface-variant/40 disabled:shadow-none" disabled>
            <span className="material-symbols-outlined text-[18px]">chevron_right</span>
          </button>
        </div>
      </div>
    </div>
  );
}

function TableSidebar() {
  const totalIncome = transactions
    .filter((t) => t.isIncome)
    .reduce((sum, t) => sum + t.amount, 0);
  const totalExpenses = transactions
    .filter((t) => !t.isIncome)
    .reduce((sum, t) => sum + Math.abs(t.amount), 0);
  const net = totalIncome - totalExpenses;

  // Expense breakdown by category group
  const expensesByGroup: Record<string, number> = {};
  transactions
    .filter((t) => !t.isIncome)
    .forEach((t) => {
      expensesByGroup[t.categoryGroup] =
        (expensesByGroup[t.categoryGroup] || 0) + Math.abs(t.amount);
    });

  return (
    <div className="flex flex-col gap-4">
      <MonthNavigator />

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
              <p className="text-lg font-semibold text-[#34d399]">
                +{formatCurrency(net)}
              </p>
            </div>
            <div className="bg-[#059669]/20 text-[#34d399] px-2 py-1 text-[10px] font-bold flex items-center gap-1">
              <span className="material-symbols-outlined text-xs">trending_up</span>
              14%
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
          {/* Total Expenses */}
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

function CalendarSidebar() {
  const totalIncome = transactions
    .filter((t) => t.isIncome)
    .reduce((sum, t) => sum + t.amount, 0);
  const totalExpenses = transactions
    .filter((t) => !t.isIncome)
    .reduce((sum, t) => sum + Math.abs(t.amount), 0);
  const savings = totalIncome - totalExpenses;
  const goalPercent = Math.round((savings / 15000) * 100);

  return (
    <div className="space-y-6">
      {/* Total Savings Card */}
      <div className="bg-primary rounded p-6 text-on-primary">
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
      <div className="bg-surface-container-lowest shadow-ambient rounded p-6">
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

  return (
    <div className="max-w-[1600px] mx-auto">
      <PageHeader
        title={view === "table" ? "Transactions" : "Financial Calendar"}
        subtitle={
          view === "table"
            ? "Manage and audit your financial movement records."
            : "Reviewing activity for October 2023"
        }
        actions={
          <div className="flex items-center gap-3">
            {view === "calendar" && <MonthNavigator />}
            <ViewToggle view={view} onChange={setView} />
          </div>
        }
      />

      <div className="grid grid-cols-12 gap-8 items-start">
        {/* Main content */}
        <div className="col-span-12 lg:col-span-9">
          {view === "table" ? (
            <TransactionTable />
          ) : (
            <FinancialCalendar
              transactions={transactions}
              month={new Date(2023, 9)}
            />
          )}
        </div>

        {/* Sidebar */}
        <div className="col-span-12 lg:col-span-3">
          {view === "table" ? <TableSidebar /> : <CalendarSidebar />}
        </div>
      </div>
    </div>
  );
}
