"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useTranslation } from "react-i18next";
import { formatDistanceToNow } from "date-fns";
import { cn } from "@/lib/utils";
import { useAuth } from "@/providers/auth-provider";
import { useUpdateUserSettings } from "@/hooks/use-user-settings";
import { useNotifications, useUnreadCount, useMarkAllNotificationsRead, useDeleteNotification, useDeleteAllNotifications } from "@/hooks/use-notifications";
import { ThemeToggleCompact } from "@/components/shared/theme-toggle";
import { CashuLogo } from "@/components/shared/cashu-logo";

const navItems = [
  { labelKey: "nav.dashboard", href: "/dashboard" },
  { labelKey: "nav.transactions", href: "/transactions" },
  { labelKey: "nav.recurrent", href: "/recurrent" },
  { labelKey: "nav.budgets", href: "/budgets" },
  { labelKey: "nav.accounts", href: "/accounts" },
  { labelKey: "nav.categories", href: "/categories" },
];

function NotificationsPopover({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { t } = useTranslation();
  const { data, hasNextPage, fetchNextPage, isFetchingNextPage } = useNotifications();
  const { data: unreadData } = useUnreadCount();
  const markAllRead = useMarkAllNotificationsRead();
  const deleteOne = useDeleteNotification();
  const deleteAll = useDeleteAllNotifications();

  if (!open) return null;

  const notifications = data?.pages.flatMap((p) => p.items) ?? [];
  const unreadCount = unreadData?.count ?? 0;

  // Remap icon colors that don't work in dark mode
  const safeIconColor = (color: string) =>
    color === "text-primary-container" ? "text-primary dark:text-tertiary-fixed" : color;

  return (
    <>
      <div className="fixed inset-0 z-40" onClick={onClose} />
      <div className="absolute top-full right-0 mt-2 z-50 w-80 bg-surface-container-lowest rounded-xl shadow-[0px_12px_32px_rgba(11,28,48,0.15)] border border-outline-variant/10 overflow-hidden animate-in fade-in slide-in-from-top-2 duration-200">
        <div className="p-4 border-b border-outline-variant/10 flex justify-between items-center">
          <span className="text-sm font-bold text-on-surface">{t("notifications.title")}</span>
          {unreadCount > 0 && (
            <span className="text-[10px] font-bold text-on-primary bg-primary dark:bg-tertiary-fixed dark:text-on-tertiary-fixed px-2 py-0.5 rounded-full">
              {t("notifications.new_one", { count: unreadCount })}
            </span>
          )}
        </div>
        <div className="max-h-80 overflow-y-auto">
          {notifications.length === 0 ? (
            <div className="py-10 text-center">
              <span className="material-symbols-outlined text-2xl text-on-surface-variant/40 mb-2">notifications_off</span>
              <p className="text-xs text-on-surface-variant">{t("notifications.empty")}</p>
            </div>
          ) : (
            <>
              {notifications.map((n) => (
                <div
                  key={n.id}
                  onClick={() => { if (!n.isRead) markAllRead.mutate(); }}
                  className={cn(
                    "flex items-start gap-3 px-4 py-3 hover:bg-surface-container-high/30 cursor-pointer transition-colors",
                    !n.isRead && "bg-surface-container-low/50"
                  )}
                >
                  <span className={cn("material-symbols-outlined text-lg mt-0.5", safeIconColor(n.iconColor))} style={!n.isRead ? { fontVariationSettings: "'FILL' 1" } : undefined}>
                    {n.icon}
                  </span>
                  <div className="flex-1 min-w-0">
                    <p className={cn("text-xs leading-relaxed", !n.isRead ? "font-semibold text-on-surface" : "text-on-surface-variant")}>
                      {n.title}
                    </p>
                    <p className="text-[10px] text-on-surface-variant/60 mt-0.5">
                      {formatDistanceToNow(new Date(n.createdAt), { addSuffix: true })}
                    </p>
                  </div>
                  <div className="flex items-center gap-1 shrink-0">
                    {!n.isRead && <div className="w-2 h-2 rounded-full bg-primary dark:bg-tertiary-fixed mt-0.5" />}
                    <button
                      onClick={(e) => { e.stopPropagation(); deleteOne.mutate(n.id); }}
                      className="p-0.5 rounded hover:bg-error/10 text-on-surface-variant/40 hover:text-error transition-colors"
                      aria-label={t("notifications.delete")}
                    >
                      <span className="material-symbols-outlined text-sm">close</span>
                    </button>
                  </div>
                </div>
              ))}
              {hasNextPage && (
                <button
                  onClick={() => fetchNextPage()}
                  disabled={isFetchingNextPage}
                  className="w-full py-2.5 text-xs font-bold text-primary dark:text-tertiary-fixed hover:bg-surface-container-high/30 transition-colors"
                >
                  {isFetchingNextPage ? t("notifications.loading") : t("notifications.loadMore")}
                </button>
              )}
            </>
          )}
        </div>
        {notifications.length > 0 && (
          <div className="p-3 border-t border-outline-variant/10 flex justify-between items-center">
            {unreadCount > 0 && (
              <button onClick={() => markAllRead.mutate()} className="text-xs font-bold text-primary dark:text-tertiary-fixed hover:underline">
                {t("notifications.markAllRead")}
              </button>
            )}
            <button onClick={() => deleteAll.mutate()} className="text-xs font-bold text-error/70 hover:text-error hover:underline ml-auto">
              {t("notifications.clearAll")}
            </button>
          </div>
        )}
      </div>
    </>
  );
}

function UserMenuPopover({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { t } = useTranslation();
  const { user, logout } = useAuth();
  if (!open) return null;

  return (
    <>
      <div className="fixed inset-0 z-40" onClick={onClose} />
      <div className="absolute top-full right-0 mt-2 z-50 w-56 bg-surface-container-lowest rounded-xl shadow-[0px_12px_32px_rgba(11,28,48,0.15)] border border-outline-variant/10 overflow-hidden animate-in fade-in slide-in-from-top-2 duration-200">
        {/* User info */}
        <div className="p-4 border-b border-outline-variant/10">
          <p className="text-sm font-semibold text-on-surface">{user?.fullname ?? "User"}</p>
          <p className="text-xs text-on-surface-variant">{user?.email ?? ""}</p>
        </div>
        {/* Admin Panel link — only for admins */}
        {user?.role.name === "admin" && (
          <div className="py-1 border-b border-outline-variant/10">
            <Link
              href="/admin"
              onClick={onClose}
              className="flex items-center gap-3 px-4 py-2.5 text-sm text-on-surface hover:bg-surface-container-high/30 transition-colors"
            >
              <span className="material-symbols-outlined text-on-surface-variant text-lg">admin_panel_settings</span>
              {t("admin.nav.adminPanel")}
            </Link>
          </div>
        )}
        {/* Menu items */}
        <div className="py-1">
          <Link
            href="/settings?tab=profile"
            onClick={onClose}
            className="flex items-center gap-3 px-4 py-2.5 text-sm text-on-surface hover:bg-surface-container-high/30 transition-colors"
          >
            <span className="material-symbols-outlined text-on-surface-variant text-lg">person</span>
            {t("userMenu.profile")}
          </Link>
          <Link
            href="/settings?tab=budget"
            onClick={onClose}
            className="flex items-center gap-3 px-4 py-2.5 text-sm text-on-surface hover:bg-surface-container-high/30 transition-colors"
          >
            <span className="material-symbols-outlined text-on-surface-variant text-lg">account_balance_wallet</span>
            {t("userMenu.budgetSettings")}
          </Link>
        </div>
        <div className="border-t border-outline-variant/10 py-1">
          <Link
            href="/settings?tab=language"
            onClick={onClose}
            className="flex items-center gap-3 px-4 py-2.5 text-sm text-on-surface hover:bg-surface-container-high/30 transition-colors"
          >
            <span className="material-symbols-outlined text-on-surface-variant text-lg">language</span>
            {t("userMenu.language")}
          </Link>
          <Link
            href="/settings?tab=security"
            onClick={onClose}
            className="flex items-center gap-3 px-4 py-2.5 text-sm text-on-surface hover:bg-surface-container-high/30 transition-colors"
          >
            <span className="material-symbols-outlined text-on-surface-variant text-lg">lock</span>
            {t("userMenu.security")}
          </Link>
        </div>
        {/* Logout */}
        <div className="border-t border-outline-variant/10 py-1">
          <button
            onClick={() => { onClose(); logout(); }}
            className="flex items-center gap-3 px-4 py-2.5 text-sm text-error hover:bg-error-container/20 transition-colors w-full"
          >
            <span className="material-symbols-outlined text-lg">logout</span>
            {t("userMenu.logOut")}
          </button>
        </div>
      </div>
    </>
  );
}

export function TopNav() {
  const { t } = useTranslation();
  const pathname = usePathname();
  const { user } = useAuth();
  const updateSettings = useUpdateUserSettings();
  const { data: unreadData } = useUnreadCount();
  const [notifOpen, setNotifOpen] = useState(false);
  const [userOpen, setUserOpen] = useState(false);

  const unreadCount = unreadData?.count ?? 0;
  const initials = user?.fullname
    ? user.fullname.split(" ").map((n) => n[0]).join("").toUpperCase().slice(0, 2)
    : "??";

  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <>
      <nav className="glass-nav shadow-ambient sticky top-0 z-50 flex items-center justify-between px-4 md:px-8 h-14 md:h-16">
        <div className="flex items-center gap-6 md:gap-10">
          {/* Mobile hamburger */}
          <button
            onClick={() => setMobileOpen(true)}
            className="md:hidden p-1.5 -ml-1 text-on-surface-variant hover:text-on-surface"
          >
            <span className="material-symbols-outlined">menu</span>
          </button>
          <Link
            href="/dashboard"
            className="flex items-center gap-2 text-xl font-bold tracking-tighter text-on-surface"
          >
            <CashuLogo size={28} />
            Cashu
          </Link>
          <div className="hidden md:flex items-center gap-6 h-full">
            {navItems.map((item) => {
              const isActive =
                item.href === "/dashboard"
                  ? pathname === "/dashboard"
                  : pathname.startsWith(item.href);

              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={cn(
                    "text-sm font-medium h-16 flex items-center px-1 transition-colors duration-200 border-b-2",
                    isActive
                      ? "text-on-surface font-semibold border-primary"
                      : "text-on-surface-variant hover:text-on-surface border-transparent"
                  )}
                >
                  {t(item.labelKey)}
                </Link>
              );
            })}
          </div>
        </div>
        <div className="flex items-center gap-3 md:gap-4">
          {/* Theme toggle */}
          <ThemeToggleCompact onThemeChange={(theme) => updateSettings.mutate({ theme: theme as "light" | "dark" | "system" })} />

          {/* Notifications */}
          <div className="relative">
            <button
              onClick={() => { setNotifOpen(!notifOpen); setUserOpen(false); }}
              className={cn(
                "p-2 rounded-lg transition-colors relative",
                notifOpen ? "text-on-surface bg-surface-container-high" : "text-on-surface-variant hover:text-on-surface"
              )}
            >
              <span className="material-symbols-outlined">notifications</span>
              {unreadCount > 0 && (
                <span className="absolute top-1.5 right-1.5 w-2 h-2 bg-error rounded-full border-2 border-surface" />
              )}
            </button>
            <NotificationsPopover open={notifOpen} onClose={() => setNotifOpen(false)} />
          </div>

          {/* User Menu */}
          <div className="relative">
            <button
              onClick={() => { setUserOpen(!userOpen); setNotifOpen(false); }}
              className={cn(
                "w-8 h-8 rounded-full bg-secondary-container flex items-center justify-center text-xs font-bold text-on-surface transition-all",
                userOpen && "ring-2 ring-primary-container"
              )}
            >
              {initials}
            </button>
            <UserMenuPopover open={userOpen} onClose={() => setUserOpen(false)} />
          </div>
        </div>
      </nav>

      {/* Mobile drawer */}
      {mobileOpen && (
        <>
          <div className="fixed inset-0 z-50 bg-on-surface/30 md:hidden" onClick={() => setMobileOpen(false)} />
          <div className="fixed inset-y-0 left-0 z-50 w-72 bg-surface-container-lowest shadow-[4px_0_24px_rgba(11,28,48,0.12)] flex flex-col md:hidden animate-in slide-in-from-left duration-200">
            {/* Drawer header */}
            <div className="flex items-center justify-between px-6 h-14 border-b border-outline-variant/15">
              <span className="flex items-center gap-2 text-lg font-bold tracking-tighter text-on-surface"><CashuLogo size={24} />Cashu</span>
              <button onClick={() => setMobileOpen(false)} className="p-1.5 text-on-surface-variant hover:text-on-surface">
                <span className="material-symbols-outlined">close</span>
              </button>
            </div>
            {/* Nav links */}
            <div className="flex-1 py-2 overflow-y-auto">
              {navItems.map((item) => {
                const isActive = item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={() => setMobileOpen(false)}
                    className={cn(
                      "flex items-center gap-3 px-6 py-3.5 text-sm font-medium transition-colors",
                      isActive
                        ? "text-on-surface font-semibold bg-primary/5 border-l-2 border-primary"
                        : "text-on-surface-variant hover:text-on-surface hover:bg-surface-container-low/50"
                    )}
                  >
                    {t(item.labelKey)}
                  </Link>
                );
              })}
            </div>
            {/* User info */}
            <div className="px-6 py-4 border-t border-outline-variant/15">
              <p className="text-sm font-semibold text-on-surface">{user?.fullname ?? "User"}</p>
              <p className="text-xs text-on-surface-variant">{user?.email ?? ""}</p>
            </div>
          </div>
        </>
      )}
    </>
  );
}
