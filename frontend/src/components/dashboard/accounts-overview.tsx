import { accountGroups } from "@/lib/mock-data";
import { formatCurrency } from "@/lib/currency";

export function AccountsOverview() {
  const netWorth = accountGroups.reduce(
    (sum, group) => sum + group.accounts.reduce((s, a) => s + a.balance, 0),
    0
  );

  const groupTotals = accountGroups.map((group) => ({
    label: group.label,
    total: group.accounts.reduce((s, a) => s + a.balance, 0),
  }));

  return (
    <section className="bg-surface-container-lowest shadow-ambient rounded overflow-hidden">
      <div className="p-6">
        <div className="flex justify-between items-center mb-6">
          <h2 className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">
            Accounts
          </h2>
          <button className="text-[10px] font-bold uppercase text-primary">
            Manage
          </button>
        </div>
        <div className="space-y-1">
          {groupTotals.map((group, i) => (
            <div
              key={group.label}
              className={`flex justify-between items-center py-2.5 ${
                i < groupTotals.length - 1
                  ? "border-b border-outline-variant/15"
                  : ""
              }`}
            >
              <div className="flex items-center gap-2">
                <span className="material-symbols-outlined text-on-surface-variant text-sm">
                  arrow_right
                </span>
                <span className="text-sm font-medium">{group.label}</span>
              </div>
              <span
                className={`text-sm font-bold ${
                  group.total < 0 ? "text-error" : ""
                }`}
              >
                {formatCurrency(group.total)}
              </span>
            </div>
          ))}
        </div>
      </div>
      {/* Net Worth footer */}
      <div className="bg-primary p-6 text-on-primary">
        <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-on-primary/60 mb-1">
          Est. Net Worth
        </p>
        <div className="flex items-baseline justify-between">
          <span className="text-2xl font-black tracking-tight">
            {formatCurrency(netWorth)}
          </span>
          <span className="text-[10px] font-bold text-tertiary-fixed">
            +2.4%
          </span>
        </div>
      </div>
    </section>
  );
}
