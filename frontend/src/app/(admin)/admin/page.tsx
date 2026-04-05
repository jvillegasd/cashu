"use client";

import { useTranslation } from "react-i18next";
import { PageHeader } from "@/components/layout/page-header";
import { MetricsGrid } from "@/components/admin/metrics-grid";
import { UserGrowthChart } from "@/components/admin/user-growth-chart";
import { RecentActivityList } from "@/components/admin/recent-activity-list";

export default function AdminDashboardPage() {
  const { t } = useTranslation();

  return (
    <div>
      <PageHeader
        title={t("admin.metrics.title")}
        subtitle={t("admin.metrics.subtitle")}
      />

      <div className="grid grid-cols-12 gap-6">
        {/* Left — metrics + chart (8 cols) */}
        <div className="col-span-12 lg:col-span-8 flex flex-col gap-6">
          <MetricsGrid />
          <UserGrowthChart />
        </div>

        {/* Right — recent activity (4 cols) */}
        <div className="col-span-12 lg:col-span-4">
          <RecentActivityList />
        </div>
      </div>
    </div>
  );
}
