"use client";

import { cn } from "@/lib/utils";

interface TrendBadgeProps {
  current: number;
  previous: number;
  /** "light" for dark backgrounds (on-primary), "dark" for light backgrounds */
  variant?: "light" | "dark";
}

function computeTrend(current: number, previous: number) {
  if (previous === 0) return null;
  return ((current - previous) / Math.abs(previous)) * 100;
}

export function TrendBadge({ current, previous, variant = "dark" }: TrendBadgeProps) {
  const pct = computeTrend(current, previous);

  if (pct === null) {
    // No previous data — show placeholder
    const placeholderClass = variant === "light"
      ? "bg-on-primary/10 text-on-primary/40"
      : "bg-surface-container-low text-on-surface-variant/40";
    return (
      <div className={cn("px-2 py-1 text-[10px] font-bold flex items-center gap-1 rounded", placeholderClass)}>
        <span className="material-symbols-outlined text-xs">trending_flat</span>
        --%
      </div>
    );
  }

  const isUp = pct > 0;
  const isFlat = Math.abs(pct) < 0.5;
  const icon = isFlat ? "trending_flat" : isUp ? "trending_up" : "trending_down";
  const formatted = `${isUp ? "+" : ""}${pct.toFixed(1)}%`;

  if (variant === "light") {
    // On dark backgrounds (bg-primary)
    const colorClass = isFlat
      ? "bg-on-primary/10 text-on-primary/40"
      : isUp
        ? "bg-[#059669]/20 text-[#34d399]"
        : "bg-error/20 text-error";
    return (
      <div className={cn("px-2 py-1 text-[10px] font-bold flex items-center gap-1 rounded", colorClass)}>
        <span className="material-symbols-outlined text-xs">{icon}</span>
        {formatted}
      </div>
    );
  }

  // On light backgrounds
  const colorClass = isFlat
    ? "bg-surface-container-low text-on-surface-variant/40"
    : isUp
      ? "bg-[#059669]/20 text-[#34d399]"
      : "bg-error/10 text-error";
  return (
    <div className={cn("px-2 py-1 text-[10px] font-bold flex items-center gap-1 rounded", colorClass)}>
      <span className="material-symbols-outlined text-xs">{icon}</span>
      {formatted}
    </div>
  );
}
