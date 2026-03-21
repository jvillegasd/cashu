import Link from "next/link";
import { upcomingPayments } from "@/lib/mock-data";
import { formatCurrency } from "@/lib/currency";
import { format } from "date-fns";

export function UpcomingPayments() {
  return (
    <section className="bg-surface-container-lowest shadow-ambient rounded-xl p-6">
      <div className="flex items-center justify-between mb-8">
        <h2 className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">
          Upcoming
        </h2>
        <span className="material-symbols-outlined text-on-surface-variant">
          calendar_month
        </span>
      </div>
      <div className="space-y-8">
        {upcomingPayments.map((payment) => {
          const date = new Date(payment.date);
          return (
            <div
              key={payment.id}
              className="flex gap-4 group cursor-pointer"
            >
              <div
                className={`flex flex-col items-center justify-center w-12 h-12 rounded ${
                  payment.isIncome
                    ? "bg-tertiary-fixed text-on-tertiary-fixed"
                    : "border border-outline-variant/30 bg-surface-container-low"
                }`}
              >
                <span
                  className={`text-[9px] font-black uppercase ${
                    payment.isIncome ? "opacity-80" : "text-on-surface-variant"
                  }`}
                >
                  {format(date, "MMM")}
                </span>
                <span className="text-sm font-black">
                  {format(date, "dd")}
                </span>
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-bold truncate">{payment.name}</p>
                <div className="flex justify-between items-baseline mt-0.5">
                  <span className="text-[10px] font-bold text-on-surface-variant uppercase">
                    {payment.label}
                  </span>
                  <span
                    className={`text-sm font-black ${
                      payment.isIncome ? "text-on-tertiary-fixed-variant" : "text-error"
                    }`}
                  >
                    {payment.isIncome ? "" : "-"}
                    {formatCurrency(payment.amount)}
                  </span>
                </div>
              </div>
            </div>
          );
        })}
      </div>
      <Link
        href="/transactions"
        className="block w-full mt-10 py-3 text-[10px] font-black uppercase tracking-widest border border-primary text-primary hover:bg-primary hover:text-on-primary transition-all rounded text-center"
      >
        Full Schedule
      </Link>
    </section>
  );
}
