"use client";

import { PageHeader } from "@/components/layout/page-header";
import { budgetInflow, budgetOutflow } from "@/lib/mock-data";
import { formatCurrency } from "@/lib/currency";

function BudgetTable({
  title,
  groups,
  colorClass,
}: {
  title: string;
  groups: typeof budgetInflow;
  colorClass: string;
}) {
  return (
    <div>
      <h3
        className={`text-xs font-black uppercase tracking-widest mb-4 ${colorClass}`}
      >
        {title}
      </h3>
      <div className="space-y-6">
        {groups.map((group) => {
          const groupBudgeted = group.rows.reduce(
            (s, r) => s + r.budgeted,
            0
          );
          const groupActivity = group.rows.reduce(
            (s, r) => s + r.activity,
            0
          );
          const groupAvailable = group.rows.reduce(
            (s, r) => s + r.available,
            0
          );

          return (
            <div key={group.label}>
              {/* Group header */}
              <div className="grid grid-cols-12 gap-4 px-4 py-3 bg-surface-container-low rounded text-[10px] font-black uppercase tracking-widest text-on-surface-variant mb-2">
                <div className="col-span-4">{group.label}</div>
                <div className="col-span-2 text-right">Budgeted</div>
                <div className="col-span-2 text-right">Activity</div>
                <div className="col-span-2 text-right">Available</div>
                <div className="col-span-2 text-right">Utilization</div>
              </div>
              {/* Rows */}
              {group.rows.map((row) => {
                const utilization =
                  row.budgeted > 0
                    ? Math.round((row.activity / row.budgeted) * 100)
                    : 0;
                return (
                  <div
                    key={row.id}
                    className="grid grid-cols-12 gap-4 px-4 py-3 items-center hover:bg-surface-container-high rounded-xl cursor-pointer transition-colors"
                  >
                    <div className="col-span-4 text-sm font-medium">
                      {row.category}
                    </div>
                    <div className="col-span-2 text-sm text-right text-on-surface-variant">
                      {formatCurrency(row.budgeted)}
                    </div>
                    <div className="col-span-2 text-sm font-bold text-right">
                      {formatCurrency(row.activity)}
                    </div>
                    <div
                      className={`col-span-2 text-sm font-bold text-right ${
                        row.available > 0
                          ? "text-on-tertiary-fixed-variant"
                          : ""
                      }`}
                    >
                      {formatCurrency(row.available)}
                    </div>
                    <div className="col-span-2 flex items-center gap-2 justify-end">
                      <div className="flex-1 max-w-[80px] h-1.5 bg-surface-container-low rounded-full overflow-hidden">
                        <div
                          className={`h-full rounded-full ${
                            utilization >= 100 ? "bg-error" : "bg-primary"
                          }`}
                          style={{
                            width: `${Math.min(utilization, 100)}%`,
                          }}
                        />
                      </div>
                      <span className="text-xs text-on-surface-variant w-8 text-right">
                        {utilization}%
                      </span>
                    </div>
                  </div>
                );
              })}
              {/* Group total */}
              <div className="grid grid-cols-12 gap-4 px-4 py-2 mt-1 border-t border-outline-variant/15">
                <div className="col-span-4 text-xs font-bold text-on-surface-variant">
                  Total
                </div>
                <div className="col-span-2 text-xs font-bold text-right">
                  {formatCurrency(groupBudgeted)}
                </div>
                <div className="col-span-2 text-xs font-bold text-right">
                  {formatCurrency(groupActivity)}
                </div>
                <div className="col-span-2 text-xs font-bold text-right">
                  {formatCurrency(groupAvailable)}
                </div>
                <div className="col-span-2" />
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default function BudgetsPage() {
  return (
    <div className="max-w-[1400px] mx-auto">
      <PageHeader title="Budget" subtitle="October 2023" />
      <div className="bg-surface-container-lowest shadow-ambient rounded p-8 space-y-12">
        <BudgetTable
          title="Inflow"
          groups={budgetInflow}
          colorClass="text-on-tertiary-fixed-variant"
        />
        <BudgetTable
          title="Outflow"
          groups={budgetOutflow}
          colorClass="text-error"
        />
      </div>
    </div>
  );
}
