"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";

const navItems = [
  { label: "Dashboard", href: "/" },
  { label: "Transactions", href: "/transactions" },
  { label: "Recurrent", href: "/recurrent" },
  { label: "Budgets", href: "/budgets" },
  { label: "Accounts", href: "/accounts" },
  { label: "Categories", href: "/categories" },
];

export function TopNav() {
  const pathname = usePathname();

  return (
    <nav className="glass-nav shadow-ambient sticky top-0 z-50 flex items-center justify-between px-8 h-16">
      <div className="flex items-center gap-8">
        <Link
          href="/"
          className="text-2xl font-bold tracking-tighter text-on-surface"
        >
          Cashu
        </Link>
        <div className="hidden md:flex items-center gap-1">
          {navItems.map((item) => {
            const isActive =
              item.href === "/"
                ? pathname === "/"
                : pathname.startsWith(item.href);

            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "text-sm font-medium px-3 py-1.5 rounded-lg transition-colors duration-200",
                  isActive
                    ? "text-on-surface bg-surface-container-high"
                    : "text-on-surface-variant hover:text-on-surface hover:bg-surface-container-high"
                )}
              >
                {item.label}
              </Link>
            );
          })}
        </div>
      </div>
      <div className="flex items-center gap-2">
        <button className="p-2 rounded-lg text-on-surface-variant hover:bg-surface-container-high transition-all">
          <span className="material-symbols-outlined">notifications</span>
        </button>
        <Link
          href="/settings"
          className="p-2 rounded-lg text-on-surface-variant hover:bg-surface-container-high transition-all"
        >
          <span className="material-symbols-outlined">settings</span>
        </Link>
        <div className="w-8 h-8 rounded-full bg-secondary-container flex items-center justify-center text-xs font-bold text-on-surface ml-2">
          JD
        </div>
      </div>
    </nav>
  );
}
