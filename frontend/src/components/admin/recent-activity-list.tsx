"use client";

import { formatDistanceToNow } from "date-fns";
import { useTranslation } from "react-i18next";
import { useAdminRecentActivity } from "@/hooks/use-admin";

const ACTIVITY_ICONS: Record<string, string> = {
  user_registered: "person_add",
  transaction_created: "receipt_long",
};

export function RecentActivityList() {
  const { t } = useTranslation();
  const { data, isLoading } = useAdminRecentActivity(15);

  return (
    <div className="bg-surface-container-lowest rounded-xl shadow-ambient p-6 h-full">
      <div className="mb-4">
        <h3 className="text-sm font-bold text-on-surface">
          {t("admin.metrics.recentActivity")}
        </h3>
        <p className="text-xs text-on-surface-variant mt-0.5">
          {t("admin.metrics.recentActivitySubtitle")}
        </p>
      </div>

      {isLoading ? (
        <div className="space-y-3">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="flex gap-3 items-center">
              <div className="w-8 h-8 rounded-lg bg-surface-container-high animate-pulse shrink-0" />
              <div className="flex-1 space-y-1.5">
                <div className="h-3 bg-surface-container-high rounded animate-pulse w-3/4" />
                <div className="h-2.5 bg-surface-container-high rounded animate-pulse w-1/2" />
              </div>
            </div>
          ))}
        </div>
      ) : !data || data.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-8">
          <span className="material-symbols-outlined text-3xl text-on-surface-variant/30 mb-2">
            history
          </span>
          <p className="text-xs text-on-surface-variant">No recent activity</p>
        </div>
      ) : (
        <div className="space-y-1 max-h-96 overflow-y-auto">
          {data.map((event) => (
            <div
              key={`${event.type}-${event.id}`}
              className="flex items-start gap-3 p-2.5 rounded-lg hover:bg-surface-container-high/40 transition-colors"
            >
              <div className="w-7 h-7 rounded-lg bg-surface-container flex items-center justify-center shrink-0 mt-0.5">
                <span className="material-symbols-outlined text-sm text-on-surface-variant">
                  {ACTIVITY_ICONS[event.type] ?? "event"}
                </span>
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-xs font-medium text-on-surface truncate">
                  {event.user_name}
                </p>
                <p className="text-[10px] text-on-surface-variant truncate">
                  {event.tenant_name}
                </p>
              </div>
              <span className="text-[10px] text-on-surface-variant/60 shrink-0 mt-0.5">
                {formatDistanceToNow(new Date(event.created_at), { addSuffix: true })}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
