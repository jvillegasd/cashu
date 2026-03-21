"use client";

import { useState } from "react";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { toast } from "sonner";
import { cn } from "@/lib/utils";

interface FilterSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

const cadenceOptions = ["Weekly", "Monthly", "Quarterly", "Yearly"];

export function FilterSheet({ open, onOpenChange }: FilterSheetProps) {
  const [selectedCadence, setSelectedCadence] = useState("Weekly");
  const [currentMonthOnly, setCurrentMonthOnly] = useState(true);
  const [paidOnly, setPaidOnly] = useState(true);

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent side="right" showCloseButton={false} className="w-full max-w-sm bg-surface-container-lowest p-0 flex flex-col border-l border-outline-variant/15">
        {/* Header */}
        <SheetHeader className="p-8 border-b border-outline-variant/10 flex flex-row justify-between items-center space-y-0">
          <div>
            <SheetTitle className="text-xl font-bold text-on-surface">
              Filter Results
            </SheetTitle>
            <p className="text-on-surface-variant text-sm">Refine your transaction views</p>
          </div>
          <button
            onClick={() => onOpenChange(false)}
            className="w-10 h-10 rounded-full hover:bg-surface-container-low flex items-center justify-center transition-colors"
          >
            <span className="material-symbols-outlined">close</span>
          </button>
        </SheetHeader>

        {/* Filters */}
        <div className="flex-1 overflow-y-auto p-8 space-y-8">
          {/* Merchant */}
          <div className="space-y-2">
            <label className="block text-sm font-semibold text-on-surface uppercase tracking-wider">
              Merchant
            </label>
            <div className="relative">
              <input
                className="w-full bg-surface-container-low border-none rounded-xl px-4 py-3 focus:ring-1 focus:ring-primary-container outline-none transition-all"
                placeholder="e.g. Netflix, Amazon"
                type="text"
              />
              <span className="material-symbols-outlined absolute right-4 top-3.5 text-on-surface-variant text-sm">
                search
              </span>
            </div>
          </div>

          {/* Repetition */}
          <div className="space-y-2">
            <label className="block text-sm font-semibold text-on-surface uppercase tracking-wider">
              Repetition
            </label>
            <div className="grid grid-cols-2 gap-3">
              {cadenceOptions.map((opt) => (
                <button
                  key={opt}
                  onClick={() => setSelectedCadence(opt)}
                  className={cn(
                    "px-4 py-2.5 rounded-lg text-sm font-medium transition-colors",
                    selectedCadence === opt
                      ? "bg-primary-container text-on-primary"
                      : "bg-surface-container text-on-secondary-container hover:bg-surface-container-high"
                  )}
                >
                  {opt}
                </button>
              ))}
            </div>
          </div>

          {/* Description */}
          <div className="space-y-2">
            <label className="block text-sm font-semibold text-on-surface uppercase tracking-wider">
              Description
            </label>
            <textarea
              className="w-full bg-surface-container-low border-none rounded-xl px-4 py-3 focus:ring-1 focus:ring-primary-container outline-none resize-none"
              placeholder="Keywords in notes..."
              rows={3}
            />
          </div>

          {/* Toggle: Current month only */}
          <div className="flex items-center justify-between p-4 bg-surface-container-low rounded-xl">
            <div>
              <span className="block text-sm font-semibold text-on-surface">
                Show only current month
              </span>
              <span className="text-xs text-on-surface-variant">
                Limit visibility to Oct 2023
              </span>
            </div>
            <button
              onClick={() => setCurrentMonthOnly(!currentMonthOnly)}
              className={cn(
                "w-12 h-6 rounded-full relative transition-colors duration-200",
                currentMonthOnly ? "bg-tertiary-fixed" : "bg-surface-dim"
              )}
            >
              <div
                className={cn(
                  "absolute top-1 left-1 w-4 h-4 rounded-full transition-transform duration-200 ease-in-out",
                  currentMonthOnly
                    ? "translate-x-6 bg-on-tertiary-fixed"
                    : "translate-x-0 bg-on-surface-variant"
                )}
              />
            </button>
          </div>

          {/* Toggle: Paid status */}
          <div className="flex items-center justify-between p-4 bg-surface-container-low rounded-xl">
            <div>
              <span className="block text-sm font-semibold text-on-surface uppercase tracking-wider">
                Paid Status
              </span>
              <span className="text-xs text-on-surface-variant">
                Show only completed payments
              </span>
            </div>
            <button
              onClick={() => setPaidOnly(!paidOnly)}
              className={cn(
                "w-12 h-6 rounded-full relative transition-colors duration-200",
                paidOnly ? "bg-tertiary-fixed" : "bg-surface-dim"
              )}
            >
              <div
                className={cn(
                  "absolute top-1 left-1 w-4 h-4 rounded-full transition-transform duration-200 ease-in-out",
                  paidOnly
                    ? "translate-x-6 bg-on-tertiary-fixed"
                    : "translate-x-0 bg-on-surface-variant"
                )}
              />
            </button>
          </div>
        </div>

        {/* Footer */}
        <div className="p-8 border-t border-outline-variant/10 grid grid-cols-2 gap-4">
          <button
            onClick={() => onOpenChange(false)}
            className="py-3 px-4 rounded-lg bg-secondary-container text-on-secondary-container font-semibold text-sm hover:opacity-80 transition-opacity"
          >
            Reset
          </button>
          <button
            onClick={() => {
              onOpenChange(false);
              toast.custom(() => (
                <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-[#4edea3]">
                  <div className="w-10 h-10 bg-tertiary-fixed rounded-lg flex items-center justify-center shrink-0">
                    <span className="material-symbols-outlined text-on-tertiary-fixed font-bold">check</span>
                  </div>
                  <div className="flex flex-col">
                    <p className="text-on-surface font-bold text-sm tracking-tight">Filters Applied</p>
                    <p className="text-on-surface-variant text-xs font-medium">Results updated</p>
                  </div>
                </div>
              ), { position: "bottom-left", duration: 4000 });
            }}
            className="py-3 px-4 rounded-lg bg-primary-container text-on-primary font-semibold text-sm shadow-lg shadow-primary-container/20 hover:scale-[1.02] transition-transform"
          >
            Apply Filters
          </button>
        </div>
      </SheetContent>
    </Sheet>
  );
}
