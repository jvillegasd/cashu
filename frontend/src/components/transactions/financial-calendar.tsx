"use client";

import { formatCurrency } from "@/lib/currency";
import {
  startOfMonth,
  endOfMonth,
  startOfWeek,
  endOfWeek,
  eachDayOfInterval,
  format,
  isToday,
  isWeekend,
  isSameMonth,
} from "date-fns";
import type { Transaction } from "@/types";

interface CalendarEntry {
  label: string;
  amount: number;
  isIncome: boolean;
}

// Map transactions to calendar entries by date
function groupByDate(transactions: Transaction[]): Record<string, CalendarEntry[]> {
  const map: Record<string, CalendarEntry[]> = {};
  for (const tx of transactions) {
    const key = tx.date;
    if (!map[key]) map[key] = [];
    map[key].push({
      label: tx.payee,
      amount: tx.amount,
      isIncome: tx.isIncome,
    });
  }
  return map;
}

interface FinancialCalendarProps {
  transactions: Transaction[];
  month: Date;
}

export function FinancialCalendar({ transactions, month }: FinancialCalendarProps) {
  const monthStart = startOfMonth(month);
  const monthEnd = endOfMonth(month);
  const calendarStart = startOfWeek(monthStart, { weekStartsOn: 1 });
  const calendarEnd = endOfWeek(monthEnd, { weekStartsOn: 1 });
  const days = eachDayOfInterval({ start: calendarStart, end: calendarEnd });
  const entriesByDate = groupByDate(transactions);

  const dayHeaders = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

  return (
    <div className="bg-surface-container-lowest shadow-ambient rounded overflow-hidden">
      {/* Day headers */}
      <div className="grid grid-cols-7 border-b border-outline-variant/15 bg-surface-container-low/50">
        {dayHeaders.map((day) => (
          <div
            key={day}
            className="py-3 text-center text-[10px] font-bold uppercase tracking-wider text-on-surface-variant"
          >
            {day}
          </div>
        ))}
      </div>

      {/* Calendar grid */}
      <div className="grid grid-cols-7">
        {days.map((day) => {
          const dateKey = format(day, "yyyy-MM-dd");
          const entries = entriesByDate[dateKey] || [];
          const inMonth = isSameMonth(day, month);
          const today = isToday(day);
          const weekend = isWeekend(day);

          return (
            <div
              key={dateKey}
              className={`
                min-h-[140px] p-3 flex flex-col
                border-r border-b border-outline-variant/15
                transition-colors
                ${!inMonth ? "bg-surface-container-low/20" : ""}
                ${today ? "bg-primary/5 border-l-2 !border-l-primary relative" : ""}
                ${!today && weekend && inMonth ? "bg-surface-container-low/10" : ""}
                ${inMonth && !today ? "hover:bg-surface-container-low/30" : ""}
              `}
            >
              {today && (
                <div className="absolute top-2 right-2 w-1.5 h-1.5 rounded-full bg-primary" />
              )}
              {inMonth && (
                <>
                  <span
                    className={`text-xs font-bold mb-2 ${
                      today
                        ? "text-primary"
                        : weekend
                          ? "text-on-surface-variant/70"
                          : "text-on-surface"
                    }`}
                  >
                    {format(day, "dd")}
                    {today && (
                      <span className="ml-1 text-[9px] font-bold">TODAY</span>
                    )}
                  </span>
                  <div className="space-y-1">
                    {entries.map((entry, i) => (
                      <div
                        key={i}
                        className={`px-2 py-0.5 rounded text-[10px] font-medium truncate ${
                          entry.isIncome
                            ? "bg-tertiary-fixed/10 text-on-tertiary-fixed-variant font-bold"
                            : Math.abs(entry.amount) >= 500
                              ? "bg-error/10 text-error font-bold"
                              : "bg-surface-container-low text-on-surface-variant"
                        }`}
                      >
                        {entry.label}{" "}
                        {entry.isIncome ? "+" : "-"}
                        {formatCurrency(Math.abs(entry.amount))}
                      </div>
                    ))}
                  </div>
                </>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
