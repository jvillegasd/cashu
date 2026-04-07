"use client";

import { formatDistanceToNow } from "date-fns";
import { useTranslation } from "react-i18next";
import { useAdminRecentActivity } from "@/hooks/use-admin";

const ACTIVITY_ICONS: Record<string, string> = {
  // Account
  account_created: "account_balance",
  account_updated: "edit",
  account_closed: "lock",
  account_reopened: "lock_open",
  account_deleted: "delete",
  // Category
  category_created: "new_label",
  category_updated: "edit",
  category_deleted: "delete",
  category_group_created: "folder",
  category_group_updated: "edit",
  category_group_deleted: "delete",
  // Transaction
  transaction_created: "receipt_long",
  transaction_updated: "edit",
  transaction_deleted: "delete",
  transaction_imported: "upload_file",
  // Budget
  budget_created: "savings",
  budget_updated: "edit",
  budget_deleted: "delete",
  budget_copied: "content_copy",
  budget_cleared: "delete_sweep",
  // Recurrent
  recurrent_created: "repeat",
  recurrent_updated: "edit",
  recurrent_deleted: "delete",
  // Admin — users / roles / permissions
  user_created: "person_add",
  user_updated: "manage_accounts",
  user_deleted: "person_remove",
  role_created: "admin_panel_settings",
  role_updated: "admin_panel_settings",
  role_deleted: "admin_panel_settings",
  permission_created: "key",
  permission_updated: "key",
  permission_deleted: "key_off",
  permission_assigned: "check",
  permission_revoked: "block",
  // Auth
  login: "login",
  logout: "logout",
  registration: "person_add",
  password_change: "lock_reset",
  data_export: "download",
  data_erasure: "delete_forever",
};

function activityLabel(
  t: (key: string) => string,
  action: string,
  details: Record<string, unknown> | null,
): string {
  const key = `admin.recentActivity.actions.${action}`;
  const translated = t(key);
  if (translated !== key) {
    return translated;
  }

  // Fallback: humanize unknown actions (e.g. "foo_bar_baz" -> "Foo bar baz")
  const base = action.replace(/_/g, " ");
  const humanized = base.charAt(0).toUpperCase() + base.slice(1);
  if (details && typeof details === "object" && "name" in details) {
    const name = (details as { name?: unknown }).name;
    if (typeof name === "string") {
      return `${humanized} — ${name}`;
    }
  }
  return humanized;
}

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
          <p className="text-xs text-on-surface-variant">
            {t("admin.metrics.noRecentActivity")}
          </p>
        </div>
      ) : (
        <div className="space-y-1 max-h-96 overflow-y-auto">
          {data.map((event) => {
            const icon = ACTIVITY_ICONS[event.action] ?? "event";
            const label = activityLabel(t, event.action, event.details);
            return (
              <div
                key={`${event.action}-${event.id}`}
                className="flex items-start gap-3 p-2.5 rounded-lg hover:bg-surface-container-high/40 transition-colors"
              >
                <div className="w-7 h-7 rounded-lg bg-surface-container flex items-center justify-center shrink-0 mt-0.5">
                  <span className="material-symbols-outlined text-sm text-on-surface-variant">
                    {icon}
                  </span>
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-xs font-medium text-on-surface truncate">
                    {label}
                  </p>
                  <p className="text-[10px] text-on-surface-variant truncate">
                    {event.user_name}
                    {event.tenant_name ? ` · ${event.tenant_name}` : ""}
                  </p>
                </div>
                <span className="text-[10px] text-on-surface-variant/60 shrink-0 mt-0.5">
                  {formatDistanceToNow(new Date(event.performed_at), {
                    addSuffix: true,
                  })}
                </span>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
