"use client";

import { useState } from "react";
import { format, parseISO } from "date-fns";
import { cn } from "@/lib/utils";
import type { BudgetPeriod } from "@/lib/period-utils";
import { formatPeriodLabel } from "@/lib/period-utils";

const MONTHS = [
  "Jan", "Feb", "Mar", "Apr", "May", "Jun",
  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
];

interface MonthNavigatorProps {
  month: Date;
  onPrev: () => void;
  onNext: () => void;
  onSelect: (m: Date) => void;
  /** Override the label displayed between the arrows. If omitted, shows "MMMM yyyy". */
  label?: string;
  /** When provided, the dropdown shows a period list instead of the month grid. */
  periods?: BudgetPeriod[];
  /** Required when periods are provided so labels are formatted correctly. */
  periodType?: string;
}

export function MonthNavigator({ month, onPrev, onNext, onSelect, label, periods, periodType }: MonthNavigatorProps) {
  const [open, setOpen] = useState(false);
  const [pickerYear, setPickerYear] = useState(month.getFullYear());
  const selectedMonth = month.getMonth();
  const selectedYear = month.getFullYear();
  const currentMonth = new Date().getMonth();
  const currentYear = new Date().getFullYear();
  const showPeriodList = periods && periods.length > 0 && periodType && !(periodType === "monthly" && periods.length === 12);

  // Currently selected period start (for highlighting in period list)
  const selectedPeriodStart = format(month, "yyyy-MM-dd");

  function handleOpen() {
    setPickerYear(month.getFullYear());
    setOpen(!open);
  }

  function selectMonth(m: number) {
    onSelect(new Date(pickerYear, m, 1));
    setOpen(false);
  }

  function selectPeriod(period: BudgetPeriod) {
    onSelect(parseISO(period.periodStart));
    setOpen(false);
  }

  return (
    <div className="relative flex items-center justify-between bg-surface-container-lowest rounded-lg p-1 shadow-ambient">
      <button
        onClick={onPrev}
        className="w-8 h-8 flex items-center justify-center text-on-surface-variant hover:bg-surface-container-high rounded-lg transition-all"
      >
        <span className="material-symbols-outlined text-[18px]">chevron_left</span>
      </button>
      <button
        onClick={handleOpen}
        className="flex items-center gap-2 px-4 py-1.5 font-bold text-xs uppercase tracking-[0.15em] text-on-surface hover:bg-surface-container-high rounded-lg transition-all cursor-pointer"
      >
        <span className="material-symbols-outlined text-[18px]">calendar_month</span>
        {label ?? format(month, "MMMM yyyy")}
        <span
          className="material-symbols-outlined text-on-surface-variant text-[16px] transition-transform duration-200"
          style={{ transform: open ? "rotate(180deg)" : "rotate(0deg)" }}
        >
          expand_more
        </span>
      </button>
      <button
        onClick={onNext}
        className="w-8 h-8 flex items-center justify-center text-on-surface-variant hover:bg-surface-container-high rounded-lg transition-all"
      >
        <span className="material-symbols-outlined text-[18px]">chevron_right</span>
      </button>

      {/* Picker dropdown */}
      {open && (
        <>
          <div className="fixed inset-0 z-40" onClick={() => setOpen(false)} />
          <div className="absolute top-full left-0 right-0 mt-1 z-50 bg-surface-container-lowest rounded-xl shadow-[0px_12px_32px_rgba(11,28,48,0.15)] border border-outline-variant/10 overflow-hidden">
            {showPeriodList ? (
              /* Period list mode */
              <div className="max-h-64 overflow-y-auto p-2">
                {periods.map((p) => {
                  const isActive = p.periodStart === selectedPeriodStart;
                  const todayStr = format(new Date(), "yyyy-MM-dd");
                  const isCurrent = p.periodStart <= todayStr && p.periodEnd >= todayStr;
                  return (
                    <button
                      key={p.periodStart}
                      onClick={() => selectPeriod(p)}
                      className={cn(
                        "w-full text-left px-3 py-2 rounded-lg text-sm font-medium transition-all duration-150",
                        isActive
                          ? "bg-primary-container text-on-primary shadow-sm"
                          : isCurrent
                            ? "bg-surface-container-high text-on-surface"
                            : "text-on-surface hover:bg-surface-container-high"
                      )}
                    >
                      {formatPeriodLabel(p, periodType as import("@/types").BudgetPeriodType)}
                    </button>
                  );
                })}
              </div>
            ) : (
              /* Month grid mode (default) */
              <>
                {/* Year selector */}
                <div className="flex items-center justify-between px-4 py-3 border-b border-outline-variant/10">
                  <button
                    onClick={() => setPickerYear((y) => y - 1)}
                    className="w-7 h-7 flex items-center justify-center text-on-surface-variant hover:bg-surface-container-high rounded-lg transition-all"
                  >
                    <span className="material-symbols-outlined text-[16px]">chevron_left</span>
                  </button>
                  <span className="text-sm font-bold text-on-surface">{pickerYear}</span>
                  <button
                    onClick={() => setPickerYear((y) => y + 1)}
                    className="w-7 h-7 flex items-center justify-center text-on-surface-variant hover:bg-surface-container-high rounded-lg transition-all"
                  >
                    <span className="material-symbols-outlined text-[16px]">chevron_right</span>
                  </button>
                </div>
                {/* Month grid */}
                <div className="grid grid-cols-3 gap-1 p-3">
                  {MONTHS.map((ml, i) => {
                    const isActive = i === selectedMonth && pickerYear === selectedYear;
                    const isCurrent = i === currentMonth && pickerYear === currentYear;
                    return (
                      <button
                        key={ml}
                        onClick={() => selectMonth(i)}
                        className={cn(
                          "py-2.5 rounded-lg text-sm font-medium transition-all duration-150",
                          isActive
                            ? "bg-primary-container text-on-primary shadow-sm"
                            : isCurrent
                              ? "bg-surface-container-high text-on-surface"
                              : "text-on-surface hover:bg-surface-container-high"
                        )}
                      >
                        {ml}
                      </button>
                    );
                  })}
                </div>
              </>
            )}
          </div>
        </>
      )}
    </div>
  );
}
