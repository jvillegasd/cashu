"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { cn } from "@/lib/utils";
import { useAdminUserGrowth } from "@/hooks/use-admin";

const PERIOD_OPTIONS = [
  { days: 30, labelKey: "admin.metrics.last30days" },
  { days: 60, labelKey: "admin.metrics.last60days" },
  { days: 90, labelKey: "admin.metrics.last90days" },
];

export function UserGrowthChart() {
  const { t } = useTranslation();
  const [days, setDays] = useState(30);
  const { data, isLoading } = useAdminUserGrowth(days);

  const chartData = data?.map((p) => ({
    date: p.date.slice(5), // MM-DD
    count: p.count,
  })) ?? [];

  return (
    <div className="bg-surface-container-lowest rounded-xl shadow-ambient p-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h3 className="text-sm font-bold text-on-surface">
            {t("admin.metrics.userGrowth")}
          </h3>
          <p className="text-xs text-on-surface-variant mt-0.5">
            {t("admin.metrics.userGrowthSubtitle")}
          </p>
        </div>
        <div className="flex gap-1">
          {PERIOD_OPTIONS.map((opt) => (
            <button
              key={opt.days}
              onClick={() => setDays(opt.days)}
              className={cn(
                "text-[10px] font-bold px-2.5 py-1 rounded-lg transition-colors",
                days === opt.days
                  ? "bg-primary-container text-on-primary"
                  : "text-on-surface-variant hover:bg-surface-container-high"
              )}
            >
              {t(opt.labelKey)}
            </button>
          ))}
        </div>
      </div>

      {isLoading ? (
        <div className="h-48 bg-surface-container-high/40 rounded-lg animate-pulse" />
      ) : chartData.length === 0 ? (
        <div className="h-48 flex items-center justify-center">
          <p className="text-xs text-on-surface-variant">No data available</p>
        </div>
      ) : (
        <ResponsiveContainer width="100%" height={192}>
          <AreaChart data={chartData} margin={{ top: 4, right: 4, left: -20, bottom: 0 }}>
            <defs>
              <linearGradient id="adminGrowthGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#131b2e" stopOpacity={0.15} />
                <stop offset="95%" stopColor="#131b2e" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#c6c6cd" strokeOpacity={0.3} />
            <XAxis
              dataKey="date"
              tick={{ fontSize: 10, fill: "#45464d" }}
              axisLine={false}
              tickLine={false}
            />
            <YAxis
              tick={{ fontSize: 10, fill: "#45464d" }}
              axisLine={false}
              tickLine={false}
              allowDecimals={false}
            />
            <Tooltip
              contentStyle={{
                background: "#ffffff",
                border: "none",
                borderRadius: "0.75rem",
                boxShadow: "0px 12px 32px rgba(11,28,48,0.10)",
                fontSize: 12,
              }}
              labelStyle={{ fontWeight: 700, color: "#0b1c30" }}
            />
            <Area
              type="monotone"
              dataKey="count"
              stroke="#131b2e"
              strokeWidth={2}
              fill="url(#adminGrowthGradient)"
              dot={false}
              activeDot={{ r: 4, fill: "#131b2e" }}
            />
          </AreaChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}
