"use client";

export function HeroPreview() {
  return (
    <div className="relative w-full h-[420px] lg:h-[480px]">
      {/* Card 1 (back): Budget table */}
      <div className="absolute top-0 left-0 w-[85%] bg-surface-container-lowest rounded-xl shadow-ambient p-5 rotate-[-2deg] origin-bottom-left">
        <div className="flex items-center gap-2 mb-4">
          <div className="w-7 h-7 rounded-lg bg-primary flex items-center justify-center">
            <span className="material-symbols-outlined text-primary-foreground text-sm">
              account_balance_wallet
            </span>
          </div>
          <span className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">
            Budget
          </span>
        </div>
        <div className="space-y-3">
          {[
            { name: "Housing", spent: 1200, total: 1500, pct: 80 },
            { name: "Food", spent: 380, total: 400, pct: 95 },
            { name: "Transport", spent: 120, total: 150, pct: 80 },
          ].map((row) => (
            <div key={row.name} className="space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-on-surface">
                  {row.name}
                </span>
                <span className="text-xs text-on-surface-variant">
                  ${row.spent} / ${row.total}
                </span>
              </div>
              <div className="h-1.5 bg-surface-container-low rounded-full overflow-hidden">
                <div
                  className="h-full bg-primary rounded-full transition-all"
                  style={{ width: `${row.pct}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Card 2 (middle): Transaction list */}
      <div className="absolute top-16 right-0 w-[80%] bg-surface-container-lowest rounded-xl shadow-ambient p-5 rotate-[1.5deg] origin-top-right">
        <div className="flex items-center gap-2 mb-4">
          <div className="w-7 h-7 rounded-lg bg-primary flex items-center justify-center">
            <span className="material-symbols-outlined text-primary-foreground text-sm">
              receipt_long
            </span>
          </div>
          <span className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">
            Transactions
          </span>
        </div>
        <div className="space-y-3">
          {[
            { payee: "Grocery Store", cat: "Food", amount: -82.50, income: false },
            { payee: "Monthly Salary", cat: "Income", amount: 3200, income: true },
            { payee: "Electric Bill", cat: "Utilities", amount: -145.00, income: false },
          ].map((tx) => (
            <div
              key={tx.payee}
              className="flex items-center justify-between py-1.5"
            >
              <div className="flex items-center gap-3 min-w-0">
                <div className="w-8 h-8 rounded-lg bg-surface-container-low flex items-center justify-center shrink-0">
                  <span className="material-symbols-outlined text-on-surface-variant text-sm">
                    {tx.income ? "arrow_downward" : "arrow_upward"}
                  </span>
                </div>
                <div className="min-w-0">
                  <p className="text-xs font-medium text-on-surface truncate">
                    {tx.payee}
                  </p>
                  <p className="text-[10px] text-on-surface-variant">{tx.cat}</p>
                </div>
              </div>
              <span
                className={`text-xs font-semibold shrink-0 ${
                  tx.income
                    ? "text-on-tertiary-fixed-variant"
                    : "text-on-surface"
                }`}
              >
                {tx.income ? "+" : ""}${Math.abs(tx.amount).toFixed(2)}
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* Card 3 (front): Period summary */}
      <div className="absolute bottom-0 left-[8%] w-[75%] bg-surface-container-lowest rounded-xl shadow-xl shadow-primary/10 p-5 rotate-[2deg]">
        <div className="flex items-center gap-2 mb-4">
          <div className="w-7 h-7 rounded-lg bg-primary flex items-center justify-center">
            <span className="material-symbols-outlined text-primary-foreground text-sm">
              bar_chart
            </span>
          </div>
          <span className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">
            Summary
          </span>
        </div>
        <div className="grid grid-cols-3 gap-4">
          <div>
            <p className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant mb-1">
              Income
            </p>
            <p className="text-lg font-extrabold tracking-tighter text-on-tertiary-fixed-variant">
              $3,200
            </p>
          </div>
          <div>
            <p className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant mb-1">
              Expenses
            </p>
            <p className="text-lg font-extrabold tracking-tighter text-on-surface">
              $1,800
            </p>
          </div>
          <div>
            <p className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant mb-1">
              Net
            </p>
            <p className="text-lg font-extrabold tracking-tighter text-on-tertiary-fixed-variant">
              +$1,400
            </p>
          </div>
        </div>
        <div className="flex gap-1 mt-4">
          <div className="h-2 rounded-full bg-primary" style={{ width: "45%" }} />
          <div className="h-2 rounded-full bg-tertiary-fixed" style={{ width: "30%" }} />
          <div className="h-2 rounded-full bg-secondary-container" style={{ width: "25%" }} />
        </div>
      </div>
    </div>
  );
}
