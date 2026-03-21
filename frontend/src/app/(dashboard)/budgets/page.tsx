"use client";

import { Fragment } from "react";
import { budgetInflow, budgetOutflow } from "@/lib/mock-data";
import { formatCurrency } from "@/lib/currency";

function BudgetSection({
  title,
  groups,
  columnLabels,
}: {
  title: string;
  groups: typeof budgetInflow;
  columnLabels: { budgeted: string; activity: string; available: string };
}) {
  return (
    <section className="bg-surface-container-lowest rounded-xl shadow-ambient overflow-hidden">
      <div className="p-6 border-b border-outline-variant/10 flex justify-between items-center">
        <h2 className="text-xl font-bold">{title}</h2>
      </div>
      <table className="w-full text-left border-separate border-spacing-y-0 px-6 pb-6">
        <thead className="text-on-surface-variant text-xs font-semibold uppercase tracking-widest">
          <tr>
            <th className="py-4 pl-4 w-1/2">Category</th>
            <th className="py-4 w-1/6 text-right">{columnLabels.budgeted}</th>
            <th className="py-4 w-1/6 text-right">{columnLabels.activity}</th>
            <th className="py-4 pr-4 w-1/6 text-right">{columnLabels.available}</th>
          </tr>
        </thead>
        <tbody className="text-sm">
          {groups.map((group) => {
            const groupBudgeted = group.rows.reduce((s, r) => s + r.budgeted, 0);
            const groupActivity = group.rows.reduce((s, r) => s + r.activity, 0);
            const groupAvailable = group.rows.reduce((s, r) => s + r.available, 0);

            return (
              <Fragment key={group.label}>
                {/* Group header */}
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
                    {formatCurrency(groupBudgeted)}
                  </td>
                  <td className="py-3 text-right font-bold text-on-surface">
                    {formatCurrency(groupActivity)}
                  </td>
                  <td className="py-3 pr-4 text-right font-bold text-on-tertiary-fixed-variant">
                    {formatCurrency(groupAvailable)}
                  </td>
                </tr>
                {/* Rows */}
                {group.rows.map((row) => (
                  <tr
                    key={row.id}
                    className="hover:bg-surface-container-high transition-all cursor-default"
                  >
                    <td className="py-4 pl-12">
                      <span className="font-semibold truncate">{row.category}</span>
                    </td>
                    <td className="py-4 text-right text-on-surface-variant">
                      {formatCurrency(row.budgeted)}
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
          })}
        </tbody>
      </table>
    </section>
  );
}

export default function BudgetsPage() {
  const totalInflow = budgetInflow.reduce(
    (s, g) => s + g.rows.reduce((r, row) => r + row.activity, 0), 0
  );
  const totalOutflow = budgetOutflow.reduce(
    (s, g) => s + g.rows.reduce((r, row) => r + row.activity, 0), 0
  );
  const totalBudgetedOutflow = budgetOutflow.reduce(
    (s, g) => s + g.rows.reduce((r, row) => r + row.budgeted, 0), 0
  );
  const remaining = totalInflow - totalOutflow;
  const utilization = totalInflow > 0 ? Math.round((totalBudgetedOutflow / totalInflow) * 100) : 0;

  return (
    <div className="max-w-[1440px] mx-auto">
      {/* Header */}
      <div className="flex flex-col gap-4 mb-10">
        <h1 className="text-[3.5rem] font-bold tracking-tight leading-none text-on-surface">
          Budget Overview
        </h1>
        <p className="text-on-surface-variant text-lg max-w-2xl">
          Manage your financial allocations and monitor real-time spending versus targets.
        </p>
      </div>

      <div className="grid grid-cols-12 gap-8 items-start">
        {/* Main Tables */}
        <div className="col-span-12 lg:col-span-8 flex flex-col gap-8">
          <BudgetSection
            title="Inflow"
            groups={budgetInflow}
            columnLabels={{ budgeted: "Expected", activity: "Activity", available: "Budgetable" }}
          />
          <BudgetSection
            title="Outflow"
            groups={budgetOutflow}
            columnLabels={{ budgeted: "Budgeted", activity: "Activity", available: "Available" }}
          />
        </div>

        {/* Sidebar */}
        <aside className="col-span-12 lg:col-span-4 flex flex-col gap-6">
          {/* Period Selector */}
          <div className="flex items-center justify-between bg-surface-container-low rounded-xl p-1.5 shadow-sm">
            <button className="w-10 h-10 flex items-center justify-center hover:bg-surface-container-high rounded-lg transition-colors text-on-surface-variant">
              <span className="material-symbols-outlined text-[20px]">chevron_left</span>
            </button>
            <div className="flex items-center gap-2 cursor-pointer hover:bg-surface-container-high rounded-lg py-2 px-5 transition-colors">
              <span className="material-symbols-outlined text-base text-primary-container">calendar_today</span>
              <span className="text-base font-bold text-on-surface">October 2023</span>
            </div>
            <button className="w-10 h-10 flex items-center justify-center hover:bg-surface-container-high rounded-lg transition-colors text-on-surface-variant">
              <span className="material-symbols-outlined text-[20px]">chevron_right</span>
            </button>
          </div>

          {/* Budget Overview Card */}
          <div className="bg-primary-container p-8 rounded-xl text-on-primary shadow-ambient relative overflow-hidden">
            <div className="relative z-10 flex flex-col gap-6">
              <div className="flex justify-between items-start">
                <div>
                  <p className="text-on-primary/50 text-xs font-bold uppercase tracking-widest mb-1">
                    Remaining to Assign
                  </p>
                  <h3 className="text-4xl font-bold tracking-tighter">
                    {formatCurrency(remaining)}
                  </h3>
                </div>
                <span className="material-symbols-outlined text-on-primary/30">
                  account_balance_wallet
                </span>
              </div>
              <div className="grid grid-cols-2 gap-4 pt-2">
                <div className="flex flex-col">
                  <span className="text-[10px] uppercase tracking-wider text-on-primary/60">
                    Total Inflow
                  </span>
                  <span className="text-lg font-bold">{formatCurrency(totalInflow)}</span>
                </div>
                <div className="flex flex-col border-l border-on-primary/10 pl-4">
                  <span className="text-[10px] uppercase tracking-wider text-on-primary/60">
                    Total Outflow
                  </span>
                  <span className="text-lg font-bold">{formatCurrency(totalOutflow)}</span>
                </div>
              </div>
              <div className="flex flex-col gap-3">
                <div className="flex justify-between text-xs">
                  <span className="text-on-primary/80">Budget Utilization</span>
                  <span className="font-semibold">{utilization}%</span>
                </div>
                <div className="w-full h-2 bg-on-primary/10 rounded-full overflow-hidden">
                  <div className="h-full bg-tertiary-fixed" style={{ width: `${utilization}%` }} />
                </div>
              </div>
            </div>
          </div>

          {/* Action Buttons */}
          <div className="flex flex-col gap-3">
            <button className="flex items-center justify-center gap-2 px-4 py-3 rounded-lg bg-surface-container-lowest text-on-surface-variant font-semibold text-sm hover:bg-surface-container-low transition-colors shadow-ambient">
              <span className="material-symbols-outlined text-lg">content_copy</span>
              Copy budget
            </button>
            <button className="flex items-center justify-center gap-2 px-4 py-3 rounded-lg bg-surface-container-lowest text-error font-semibold text-sm hover:bg-error-container/20 transition-colors shadow-ambient">
              <span className="material-symbols-outlined text-lg">layers_clear</span>
              Clear this period
            </button>
          </div>
        </aside>
      </div>
    </div>
  );
}
