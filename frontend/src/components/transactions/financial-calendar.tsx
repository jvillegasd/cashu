"use client";

import { useState, useRef, useEffect, useCallback } from "react";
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

function DayPopover({
  dateKey,
  entries,
  cellRefs,
  onClose,
}: {
  dateKey: string;
  entries: CalendarEntry[];
  cellRefs: React.RefObject<Record<string, HTMLDivElement | null>>;
  onClose: () => void;
}) {
  const popoverRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function handleClick(e: MouseEvent) {
      const anchorEl = cellRefs.current[dateKey] ?? null;
      if (
        popoverRef.current &&
        !popoverRef.current.contains(e.target as Node) &&
        anchorEl &&
        !anchorEl.contains(e.target as Node)
      ) {
        onClose();
      }
    }
    document.addEventListener("mousedown", handleClick);
    return () => document.removeEventListener("mousedown", handleClick);
  }, [onClose, cellRefs, dateKey]);

  const dayTotal = entries.reduce((s, e) => s + e.amount, 0);
  const date = new Date(dateKey + "T12:00:00");

  return (
    <div
      ref={popoverRef}
      className="absolute z-50 top-full left-0 mt-1 w-72 bg-surface-container-lowest rounded-xl shadow-[0px_12px_32px_rgba(11,28,48,0.15)] border border-outline-variant/10 overflow-hidden animate-in fade-in slide-in-from-top-1 duration-150"
    >
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 bg-surface-container-low/50">
        <span className="text-xs font-bold uppercase tracking-widest text-on-surface">
          {format(date, "EEEE, MMM dd")}
        </span>
        <button
          onClick={onClose}
          className="w-6 h-6 rounded-full hover:bg-surface-container-high flex items-center justify-center transition-colors"
        >
          <span className="material-symbols-outlined text-on-surface-variant text-[16px]">close</span>
        </button>
      </div>

      {/* Transactions */}
      <div className="p-3 space-y-1 max-h-60 overflow-y-auto">
        {entries.map((entry, i) => (
          <div
            key={i}
            className="flex items-center justify-between px-3 py-2.5 rounded-lg hover:bg-surface-container-high/30 transition-colors cursor-pointer"
          >
            <div className="flex items-center gap-2.5 min-w-0">
              <div
                className={`w-2 h-2 rounded-full shrink-0 ${
                  entry.isIncome
                    ? "bg-tertiary-fixed"
                    : Math.abs(entry.amount) >= 500
                      ? "bg-error"
                      : "bg-on-surface-variant/40"
                }`}
              />
              <span className="text-sm font-medium text-on-surface truncate">
                {entry.label}
              </span>
            </div>
            <span
              className={`text-sm font-bold shrink-0 ml-3 ${
                entry.isIncome ? "text-on-tertiary-fixed-variant" : "text-on-surface"
              }`}
            >
              {entry.isIncome ? "+" : "-"}{formatCurrency(Math.abs(entry.amount))}
            </span>
          </div>
        ))}
      </div>

      {/* Footer */}
      <div className="px-4 py-3 border-t border-outline-variant/10 flex justify-between items-center">
        <span className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">
          Day Total
        </span>
        <span className={`text-sm font-bold ${dayTotal >= 0 ? "text-on-tertiary-fixed-variant" : "text-on-surface"}`}>
          {dayTotal >= 0 ? "+" : ""}{formatCurrency(dayTotal)}
        </span>
      </div>
    </div>
  );
}

interface FinancialCalendarProps {
  transactions: Transaction[];
  month: Date;
}

export function FinancialCalendar({ transactions, month }: FinancialCalendarProps) {
  const [selectedDay, setSelectedDay] = useState<string | null>(null);
  const cellRefs = useRef<Record<string, HTMLDivElement | null>>({});

  const setCellRef = useCallback((dateKey: string) => (el: HTMLDivElement | null) => {
    cellRefs.current[dateKey] = el;
  }, []);

  const monthStart = startOfMonth(month);
  const monthEnd = endOfMonth(month);
  const calendarStart = startOfWeek(monthStart, { weekStartsOn: 1 });
  const calendarEnd = endOfWeek(monthEnd, { weekStartsOn: 1 });
  const days = eachDayOfInterval({ start: calendarStart, end: calendarEnd });
  const entriesByDate = groupByDate(transactions);

  const dayHeaders = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

  return (
    <div className="bg-surface-container-lowest shadow-ambient rounded-xl overflow-visible">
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
          const hasEntries = entries.length > 0 && inMonth;
          const isSelected = selectedDay === dateKey;

          return (
            <div
              key={dateKey}
              ref={setCellRef(dateKey)}
              onClick={() => {
                if (hasEntries) setSelectedDay(isSelected ? null : dateKey);
              }}
              className={`
                min-h-[140px] p-3 flex flex-col relative
                border-r border-b border-outline-variant/15
                transition-colors
                ${!inMonth ? "bg-surface-container-low/20" : ""}
                ${today ? "bg-primary/5 border-l-2 !border-l-primary" : ""}
                ${!today && weekend && inMonth ? "bg-surface-container-low/10" : ""}
                ${hasEntries ? "cursor-pointer" : ""}
                ${hasEntries && !today ? "hover:bg-surface-container-low/30" : ""}
                ${isSelected ? "ring-2 ring-primary/20 bg-surface-container-low/40" : ""}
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

              {/* Popover */}
              {isSelected && (
                <DayPopover
                  dateKey={dateKey}
                  entries={entries}
                  cellRefs={cellRefs}
                  onClose={() => setSelectedDay(null)}
                />
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
