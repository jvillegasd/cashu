"use client";

import { useState } from "react";
import { format } from "date-fns";
import { cn } from "@/lib/utils";

const MONTHS = [
  "Jan", "Feb", "Mar", "Apr", "May", "Jun",
  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
];

interface MonthPickerProps {
  value: Date | null;
  onChange: (m: Date) => void;
  placeholder?: string;
}

export function MonthPicker({ value, onChange, placeholder = "Select time period" }: MonthPickerProps) {
  const [open, setOpen] = useState(false);
  const [pickerYear, setPickerYear] = useState(() => value?.getFullYear() ?? new Date().getFullYear());

  const selectedMonth = value?.getMonth() ?? -1;
  const selectedYear = value?.getFullYear() ?? -1;
  const currentMonth = new Date().getMonth();
  const currentYear = new Date().getFullYear();

  function handleOpen() {
    if (value) setPickerYear(value.getFullYear());
    setOpen(!open);
  }

  function selectMonth(m: number) {
    onChange(new Date(pickerYear, m, 1));
    setOpen(false);
  }

  return (
    <div className="relative">
      {/* Trigger */}
      <button
        onClick={handleOpen}
        className="w-full flex items-center gap-3 bg-surface-container-low rounded-lg py-3 px-4 text-left transition-all hover:bg-surface-container-high/50 cursor-pointer"
      >
        <span className="material-symbols-outlined text-on-surface-variant text-lg">calendar_month</span>
        <span className={cn("flex-1 text-sm font-medium", value ? "text-on-surface" : "text-on-surface-variant")}>
          {value ? format(value, "MMMM yyyy") : placeholder}
        </span>
        <span
          className="material-symbols-outlined text-on-surface-variant text-lg transition-transform duration-200"
          style={{ transform: open ? "rotate(180deg)" : "rotate(0deg)" }}
        >
          expand_more
        </span>
      </button>

      {/* Picker Dropdown */}
      {open && (
        <>
          <div className="fixed inset-0 z-40" onClick={() => setOpen(false)} />
          <div className="absolute top-full left-0 right-0 mt-1 z-50 bg-surface-container-lowest rounded-xl shadow-[0px_12px_32px_rgba(11,28,48,0.15)] border border-outline-variant/10 overflow-hidden animate-in fade-in slide-in-from-top-1 duration-150">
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
              {MONTHS.map((label, i) => {
                const isActive = i === selectedMonth && pickerYear === selectedYear;
                const isCurrent = i === currentMonth && pickerYear === currentYear;
                return (
                  <button
                    key={label}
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
                    {label}
                  </button>
                );
              })}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
