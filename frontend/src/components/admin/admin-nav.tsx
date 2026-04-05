"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useTranslation } from "react-i18next";
import { cn } from "@/lib/utils";
import { useAuth } from "@/providers/auth-provider";
import { CashuLogo } from "@/components/shared/cashu-logo";

const adminNavItems = [
  { labelKey: "admin.nav.dashboard", href: "/admin", icon: "shield" },
  { labelKey: "admin.nav.users", href: "/admin/users", icon: "group" },
  { labelKey: "admin.nav.roles", href: "/admin/roles", icon: "admin_panel_settings" },
];

export function AdminNav() {
  const { t } = useTranslation();
  const pathname = usePathname();
  const { logout } = useAuth();

  return (
    <nav className="glass-nav shadow-ambient sticky top-0 z-50 flex items-center justify-between px-4 md:px-8 h-14 md:h-16">
      <div className="flex items-center gap-6 md:gap-10">
        <Link
          href="/admin"
          className="flex items-center gap-2 text-xl font-bold tracking-tighter text-on-surface"
        >
          <CashuLogo size={28} />
          <span>Cashu</span>
          <span className="text-[10px] font-bold uppercase tracking-widest bg-primary-container text-on-primary px-1.5 py-0.5 rounded ml-1">
            Admin
          </span>
        </Link>

        <div className="hidden md:flex items-center gap-6 h-full">
          {adminNavItems.map((item) => {
            const isActive =
              item.href === "/admin"
                ? pathname === "/admin"
                : pathname.startsWith(item.href);

            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "text-sm font-medium h-16 flex items-center gap-1.5 px-1 transition-colors duration-200 border-b-2",
                  isActive
                    ? "text-on-surface font-semibold border-primary"
                    : "text-on-surface-variant hover:text-on-surface border-transparent"
                )}
              >
                <span className="material-symbols-outlined text-sm">{item.icon}</span>
                {t(item.labelKey)}
              </Link>
            );
          })}
        </div>
      </div>

      <div className="flex items-center gap-3">
        <Link
          href="/dashboard"
          className="flex items-center gap-1.5 text-sm text-on-surface-variant hover:text-on-surface transition-colors px-3 py-1.5 rounded-lg hover:bg-surface-container-high"
        >
          <span className="material-symbols-outlined text-sm">arrow_back</span>
          <span className="hidden md:inline">{t("admin.nav.backToApp")}</span>
        </Link>
      </div>
    </nav>
  );
}
