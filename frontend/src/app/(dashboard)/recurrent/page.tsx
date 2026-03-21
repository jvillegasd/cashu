import { PageHeader } from "@/components/layout/page-header";
import { recurrentTransactions } from "@/lib/mock-data";
import { formatCurrency } from "@/lib/currency";

export default function RecurrentPage() {
  // Group by categoryGroup
  const grouped = recurrentTransactions.reduce(
    (acc, tx) => {
      if (!acc[tx.categoryGroup]) acc[tx.categoryGroup] = [];
      acc[tx.categoryGroup].push(tx);
      return acc;
    },
    {} as Record<string, typeof recurrentTransactions>
  );

  return (
    <div className="max-w-[1200px] mx-auto">
      <PageHeader title="Recurrent Transactions" />
      <div className="space-y-8">
        {Object.entries(grouped).map(([groupName, items]) => {
          const groupTotal = items.reduce((s, t) => s + t.amount, 0);
          return (
            <section key={groupName}>
              <div className="flex justify-between items-center mb-4">
                <h3 className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">
                  {groupName}
                </h3>
                <span className="text-xs font-bold text-on-surface-variant">
                  {formatCurrency(groupTotal)}/mo
                </span>
              </div>
              <div className="bg-surface-container-lowest shadow-ambient rounded overflow-hidden">
                {/* Header */}
                <div className="grid grid-cols-12 gap-4 px-6 py-3 text-[10px] font-black uppercase tracking-widest text-on-surface-variant border-b border-outline-variant/15">
                  <div className="col-span-3">Merchant</div>
                  <div className="col-span-2">Cadence</div>
                  <div className="col-span-3">Next Billing</div>
                  <div className="col-span-2 text-right">Amount</div>
                  <div className="col-span-2 text-center">Status</div>
                </div>
                {/* Rows */}
                {items.map((tx) => (
                  <div
                    key={tx.id}
                    className="grid grid-cols-12 gap-4 px-6 py-4 items-center hover:bg-surface-container-high rounded-xl cursor-pointer transition-colors"
                  >
                    <div className="col-span-3 text-sm font-medium">
                      {tx.merchant}
                    </div>
                    <div className="col-span-2">
                      <span className="text-xs font-semibold px-2 py-1 rounded bg-surface-container-high text-on-surface-variant capitalize">
                        {tx.cadence}
                      </span>
                    </div>
                    <div className="col-span-3 text-sm text-on-surface-variant">
                      {tx.nextBillingDate}
                    </div>
                    <div className="col-span-2 text-sm font-bold text-right">
                      {formatCurrency(tx.amount)}
                    </div>
                    <div className="col-span-2 text-center">
                      <span
                        className={`text-[10px] font-bold uppercase px-2 py-1 rounded ${
                          tx.status === "active"
                            ? "bg-tertiary-fixed/20 text-on-tertiary-fixed-variant"
                            : "bg-surface-dim text-on-surface-variant"
                        }`}
                      >
                        {tx.status}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </section>
          );
        })}
      </div>
    </div>
  );
}
