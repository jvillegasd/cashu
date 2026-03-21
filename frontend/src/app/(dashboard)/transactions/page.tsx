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
    <div className="flex items-center bg-surface-container-lowest border border-outline-variant/15 rounded p-1">
      <button
        onClick={() => onChange("table")}
        className={cn(
          "flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-semibold transition-colors",
          view === "table"
            ? "bg-primary text-on-primary"
            : "text-on-surface-variant hover:text-on-surface"
        )}
      >
        <span className="material-symbols-outlined text-[16px]">table_rows</span>
        Table
      </button>
      <button
        onClick={() => onChange("calendar")}
        className={cn(
          "flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-semibold transition-colors",
          view === "calendar"
            ? "bg-primary text-on-primary"
            : "text-on-surface-variant hover:text-on-surface"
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
    <div className="flex items-center bg-surface-container-lowest border border-outline-variant/15 rounded p-1">
      <button className="w-8 h-8 flex items-center justify-center text-on-surface-variant hover:bg-surface-container-low transition-all">
        <span className="material-symbols-outlined text-[18px]">chevron_left</span>
      </button>
      <div className="flex items-center gap-2 px-4 py-1.5 font-semibold text-sm text-on-surface">
        <span className="material-symbols-outlined text-[18px]">calendar_month</span>
        October 2023
      </div>
      <button className="w-8 h-8 flex items-center justify-center text-on-surface-variant hover:bg-surface-container-low transition-all">
        <span className="material-symbols-outlined text-[18px]">chevron_right</span>
      </button>
    </div>
  );
}

function TransactionTable() {
  return (
    <div className="bg-surface-container-lowest shadow-ambient rounded overflow-hidden">
      {/* Table header */}
      <div className="grid grid-cols-12 gap-4 px-6 py-4 text-[10px] font-black uppercase tracking-widest text-on-surface-variant border-b border-outline-variant/15">
        <div className="col-span-2">Date</div>
        <div className="col-span-2">Category</div>
        <div className="col-span-3">Payee</div>
        <div className="col-span-2 text-right">Amount</div>
        <div className="col-span-2">Account</div>
        <div className="col-span-1">Notes</div>
      </div>
      {/* Table rows */}
      <div>
        {transactions.map((tx) => (
          <div
            key={tx.id}
            className="grid grid-cols-12 gap-4 px-6 py-4 items-center hover:bg-surface-container-high rounded-xl cursor-pointer transition-colors"
          >
            <div className="col-span-2 text-sm text-on-surface-variant">
              {format(new Date(tx.date), "MMM dd, yyyy")}
            </div>
            <div className="col-span-2">
              <span
                className={`text-xs font-semibold px-2 py-1 rounded ${
                  tx.isIncome
                    ? "bg-tertiary-fixed/20 text-on-tertiary-fixed-variant"
                    : "bg-surface-container-high text-on-surface-variant"
                }`}
              >
                {tx.category}
              </span>
            </div>
            <div className="col-span-3 text-sm font-medium truncate">
              {tx.payee}
            </div>
            <div
              className={`col-span-2 text-sm font-bold text-right ${
                tx.isIncome
                  ? "text-on-tertiary-fixed-variant"
                  : "text-on-surface"
              }`}
            >
              {tx.isIncome ? "+" : ""}
              {formatCurrency(tx.amount)}
            </div>
            <div className="col-span-2 text-sm text-on-surface-variant">
              {tx.account}
            </div>
            <div className="col-span-1">
              {tx.notes && (
                <span className="material-symbols-outlined text-on-surface-variant text-base">
                  description
                </span>
              )}
            </div>
          </div>
        ))}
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

  return (
    <div className="space-y-6">
      <div className="bg-surface-container-lowest shadow-ambient rounded p-6">
        <h3 className="text-xs font-bold uppercase tracking-widest text-on-surface-variant mb-4">
          Income
        </h3>
        <p className="text-2xl font-black text-on-tertiary-fixed-variant">
          {formatCurrency(totalIncome)}
        </p>
      </div>
      <div className="bg-surface-container-lowest shadow-ambient rounded p-6">
        <h3 className="text-xs font-bold uppercase tracking-widest text-on-surface-variant mb-4">
          Expenses
        </h3>
        <p className="text-2xl font-black text-error">
          {formatCurrency(totalExpenses)}
        </p>
      </div>
      <div className="bg-primary rounded p-6 text-on-primary">
        <h3 className="text-[10px] font-bold uppercase tracking-[0.2em] text-on-primary/60 mb-2">
          Net
        </h3>
        <p className="text-2xl font-black">
          {formatCurrency(totalIncome - totalExpenses)}
        </p>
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
        subtitle={view === "table" ? "October 2023" : "Reviewing activity for October 2023"}
        actions={
          <div className="flex items-center gap-3">
            {view === "calendar" && <MonthNavigator />}
            <ViewToggle view={view} onChange={setView} />
          </div>
        }
      />

      <div className="grid grid-cols-12 gap-8">
        {/* Main content */}
        <div className="col-span-12 lg:col-span-9">
          {view === "table" ? (
            <TransactionTable />
          ) : (
            <FinancialCalendar
              transactions={transactions}
              month={new Date(2023, 9)} // October 2023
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
