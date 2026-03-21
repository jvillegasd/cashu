import { periodSummary } from "@/lib/mock-data";
import { formatCurrency } from "@/lib/currency";

export function PeriodSummaryCard() {
  const data = periodSummary;

  return (
    <section className="bg-surface-container-lowest shadow-ambient rounded-xl p-6">
      <h2 className="text-xs font-bold uppercase tracking-widest text-on-surface-variant mb-6 pb-2 border-b border-outline-variant/50">
        Period Summary
      </h2>
      <div className="space-y-6">
        {/* Income */}
        <div>
          <div className="flex justify-between items-center mb-4">
            <span className="text-xs font-bold uppercase text-on-surface">
              Income
            </span>
            <span className="text-xs font-bold text-on-tertiary-fixed-variant">
              {formatCurrency(data.incomeProjected)}
            </span>
          </div>
          <ul className="space-y-3">
            <li className="flex justify-between text-sm">
              <span className="text-on-surface-variant">Earned</span>
              <span className="font-medium">
                {formatCurrency(data.incomeEarned)}
              </span>
            </li>
            <li className="flex justify-between text-sm">
              <span className="text-on-surface-variant">Projected</span>
              <span className="font-medium">
                {formatCurrency(data.incomeProjected)}
              </span>
            </li>
            <li className="flex justify-between text-sm">
              <span className="text-on-surface-variant">Remaining</span>
              <span className="font-medium text-on-surface-variant">
                {formatCurrency(data.incomeRemaining)}
              </span>
            </li>
          </ul>
        </div>
        {/* Expenses */}
        <div>
          <div className="flex justify-between items-center mb-4">
            <span className="text-xs font-bold uppercase text-on-surface">
              Expenses
            </span>
            <span className="text-xs font-bold text-error">
              {formatCurrency(data.expensesRecurring + data.expensesOther)}
            </span>
          </div>
          <ul className="space-y-3">
            <li className="flex justify-between text-sm">
              <span className="text-on-surface-variant">Recurring</span>
              <span className="font-medium">
                {formatCurrency(data.expensesRecurring)}
              </span>
            </li>
            <li className="flex justify-between text-sm">
              <span className="text-on-surface-variant">Other</span>
              <span className="font-medium">
                {formatCurrency(data.expensesOther)}
              </span>
            </li>
          </ul>
        </div>
      </div>
      {/* Net */}
      <div className="mt-8 pt-6 border-t border-outline-variant/50 space-y-3">
        <div className="flex justify-between items-center">
          <span className="text-xs font-bold uppercase text-on-surface-variant">
            Current Net
          </span>
          <span className="text-lg font-black text-on-tertiary-fixed-variant">
            +{formatCurrency(data.currentNet)}
          </span>
        </div>
        <div className="flex justify-between items-center">
          <span className="text-xs font-bold uppercase text-on-surface-variant">
            Projected Net
          </span>
          <span className="text-sm font-bold">
            +{formatCurrency(data.projectedNet)}
          </span>
        </div>
      </div>
    </section>
  );
}
