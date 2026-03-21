import { PageHeader } from "@/components/layout/page-header";
import { accountGroups } from "@/lib/mock-data";
import { formatCurrency } from "@/lib/currency";

export default function AccountsPage() {
  const netWorth = accountGroups.reduce(
    (sum, group) => sum + group.accounts.reduce((s, a) => s + a.balance, 0),
    0
  );

  return (
    <div className="max-w-[1200px] mx-auto">
      <PageHeader title="Accounts" />
      <div className="grid grid-cols-12 gap-8">
        {/* Main table */}
        <div className="col-span-12 lg:col-span-8">
          <div className="space-y-8">
            {accountGroups.map((group) => (
              <section key={group.label}>
                <h3 className="text-xs font-bold uppercase tracking-widest text-on-surface-variant mb-4">
                  {group.label}
                </h3>
                <div className="bg-surface-container-lowest shadow-ambient overflow-hidden">
                  {/* Header */}
                  <div className="grid grid-cols-12 gap-4 px-6 py-3 text-[10px] font-bold uppercase tracking-widest text-on-surface-variant border-b border-outline-variant/10 bg-surface-container-low/30">
                    <div className="col-span-4">Account Name</div>
                    <div className="col-span-3 text-right">Balance</div>
                    <div className="col-span-3">Last Updated</div>
                    <div className="col-span-2 text-right">Status</div>
                  </div>
                  {/* Rows */}
                  {group.accounts.map((account) => (
                    <div
                      key={account.id}
                      className="grid grid-cols-12 gap-4 px-6 py-5 items-center hover:bg-surface-container-high/30 cursor-pointer transition-colors"
                    >
                      <div className="col-span-4 text-sm font-semibold text-on-surface">
                        {account.name}
                      </div>
                      <div
                        className={`col-span-3 text-sm font-bold text-right ${
                          account.balance < 0 ? "text-error" : ""
                        }`}
                      >
                        {formatCurrency(account.balance)}
                      </div>
                      <div className="col-span-3 text-sm text-on-surface-variant">
                        {account.lastUpdated}
                      </div>
                      <div className="col-span-2 text-right">
                        <span
                          className="material-symbols-outlined"
                          style={{
                            fontVariationSettings: "'FILL' 1",
                            color: account.status === "active" ? "#4edea3" : "#c6c6cd",
                          }}
                        >
                          {account.status === "active" ? "check_circle" : "cancel"}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </section>
            ))}
          </div>
        </div>

        {/* Sidebar: Net Worth */}
        <div className="col-span-12 lg:col-span-4">
          <div className="bg-primary rounded-lg p-6 text-on-primary sticky top-24 shadow-ambient">
            <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-on-primary/60 mb-2">
              Est. Net Worth
            </p>
            <p className="text-3xl font-black tracking-tight">
              {formatCurrency(netWorth)}
            </p>
            <p className="text-[10px] font-bold text-tertiary-fixed mt-1">
              +2.4% this month
            </p>
            <div className="mt-6 space-y-3">
              {accountGroups.map((group) => {
                const total = group.accounts.reduce(
                  (s, a) => s + a.balance,
                  0
                );
                return (
                  <div
                    key={group.label}
                    className="flex justify-between text-xs"
                  >
                    <span className="text-on-primary/70">{group.label}</span>
                    <span className="font-bold">{formatCurrency(total)}</span>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
