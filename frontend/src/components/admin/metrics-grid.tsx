"use client";

import { useTranslation } from "react-i18next";
import { useAdminMetrics } from "@/hooks/use-admin";

interface MetricCardProps {
  icon: string;
  label: string;
  value: number | undefined;
  isLoading: boolean;
  iconColor?: string;
}

function MetricCard({ icon, label, value, isLoading, iconColor = "text-on-surface-variant" }: MetricCardProps) {
  return (
    <div className="bg-surface-container-lowest rounded-xl shadow-ambient p-6 flex flex-col gap-3">
      <div className="flex items-center gap-2">
        <span className={`material-symbols-outlined text-lg ${iconColor}`}>{icon}</span>
        <span className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">
          {label}
        </span>
      </div>
      {isLoading ? (
        <div className="h-10 w-24 bg-surface-container-high rounded animate-pulse" />
      ) : (
        <span className="text-4xl font-extrabold tracking-tighter text-on-surface">
          {(value ?? 0).toLocaleString()}
        </span>
      )}
    </div>
  );
}

export function MetricsGrid() {
  const { t } = useTranslation();
  const { data: metrics, isLoading } = useAdminMetrics();

  const cards = [
    {
      icon: "group",
      label: t("admin.metrics.totalUsers"),
      value: metrics?.total_users,
      iconColor: "text-primary",
    },
    {
      icon: "person_check",
      label: t("admin.metrics.activeUsers"),
      value: metrics?.active_users,
      iconColor: "text-on-tertiary-fixed-variant",
    },
    {
      icon: "domain",
      label: t("admin.metrics.totalTenants"),
      value: metrics?.total_tenants,
      iconColor: "text-secondary",
    },
    {
      icon: "receipt_long",
      label: t("admin.metrics.totalTransactions"),
      value: metrics?.total_transactions,
      iconColor: "text-on-surface-variant",
    },
    {
      icon: "account_balance",
      label: t("admin.metrics.totalAccounts"),
      value: metrics?.total_accounts,
      iconColor: "text-on-surface-variant",
    },
    {
      icon: "savings",
      label: t("admin.metrics.totalBudgets"),
      value: metrics?.total_budget_allocations,
      iconColor: "text-on-surface-variant",
    },
  ];

  return (
    <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
      {cards.map((card) => (
        <MetricCard
          key={card.label}
          icon={card.icon}
          label={card.label}
          value={card.value}
          isLoading={isLoading}
          iconColor={card.iconColor}
        />
      ))}
    </div>
  );
}
