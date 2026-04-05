"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import { formatDistanceToNow } from "date-fns";
import { cn } from "@/lib/utils";
import { useAdminUsers } from "@/hooks/use-admin";
import { RoleBadge } from "./role-badge";
import { UserSheet } from "./user-sheet";
import { UserCreateDialog } from "./user-create-dialog";
import type { AdminUser } from "@/types";

export function UsersTable() {
  const { t } = useTranslation();
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [selectedUser, setSelectedUser] = useState<AdminUser | null>(null);
  const [sheetOpen, setSheetOpen] = useState(false);
  const [createOpen, setCreateOpen] = useState(false);

  const { data, isLoading } = useAdminUsers({ page, page_size: 20 });

  const users = data?.items ?? [];
  const filtered = search
    ? users.filter(
        (u) =>
          u.fullname.toLowerCase().includes(search.toLowerCase()) ||
          u.email.toLowerCase().includes(search.toLowerCase()) ||
          u.tenant_name.toLowerCase().includes(search.toLowerCase())
      )
    : users;

  function openUser(user: AdminUser) {
    setSelectedUser(user);
    setSheetOpen(true);
  }

  return (
    <div>
      {/* Toolbar */}
      <div className="flex items-center justify-between gap-4 mb-6">
        <div className="relative flex-1 max-w-sm">
          <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-on-surface-variant text-sm pointer-events-none">
            search
          </span>
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder={t("admin.users.search")}
            className="w-full bg-surface-container-low border-none rounded-lg py-2.5 pl-9 pr-4 text-sm text-on-surface focus:ring-2 focus:ring-primary-container/10"
          />
        </div>
        <button
          onClick={() => setCreateOpen(true)}
          className="flex items-center gap-2 bg-primary-container text-on-primary rounded-lg px-4 py-2.5 text-sm font-semibold shadow-ambient hover:opacity-95 active:scale-[0.98] transition-all"
        >
          <span className="material-symbols-outlined text-lg">person_add</span>
          <span className="hidden md:inline">{t("admin.users.createUser")}</span>
        </button>
      </div>

      {/* Table */}
      <div className="bg-surface-container-lowest rounded-xl shadow-ambient overflow-hidden">
        {isLoading ? (
          <div className="p-6 space-y-3">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="h-12 bg-surface-container-high/40 rounded-lg animate-pulse" />
            ))}
          </div>
        ) : filtered.length === 0 ? (
          <div className="py-16 flex flex-col items-center gap-2">
            <span className="material-symbols-outlined text-3xl text-on-surface-variant/30">group</span>
            <p className="text-sm text-on-surface-variant">No users found</p>
          </div>
        ) : (
          <table className="w-full text-left border-separate border-spacing-y-0">
            <thead>
              <tr className="bg-surface-container-low/30">
                <th className="px-6 py-4 text-on-surface-variant text-xs font-semibold uppercase tracking-widest border-b border-outline-variant/10">
                  {t("admin.users.columns.name")}
                </th>
                <th className="px-6 py-4 text-on-surface-variant text-xs font-semibold uppercase tracking-widest border-b border-outline-variant/10 hidden md:table-cell">
                  {t("admin.users.columns.role")}
                </th>
                <th className="px-6 py-4 text-on-surface-variant text-xs font-semibold uppercase tracking-widest border-b border-outline-variant/10 hidden lg:table-cell">
                  {t("admin.users.columns.tenant")}
                </th>
                <th className="px-6 py-4 text-on-surface-variant text-xs font-semibold uppercase tracking-widest border-b border-outline-variant/10 hidden lg:table-cell">
                  {t("admin.users.columns.verified")}
                </th>
                <th className="px-6 py-4 text-on-surface-variant text-xs font-semibold uppercase tracking-widest border-b border-outline-variant/10 hidden xl:table-cell">
                  {t("admin.users.columns.created")}
                </th>
              </tr>
            </thead>
            <tbody className="text-sm">
              {filtered.map((user) => (
                <tr
                  key={user.id}
                  onClick={() => openUser(user)}
                  className={cn(
                    "border-b border-outline-variant/10 hover:bg-surface-container-high transition-all cursor-pointer",
                    user.deleted_at && "opacity-50"
                  )}
                >
                  <td className="px-6 py-4">
                    <div>
                      <p className="font-medium text-on-surface">{user.fullname}</p>
                      <p className="text-xs text-on-surface-variant">{user.email}</p>
                    </div>
                  </td>
                  <td className="px-6 py-4 hidden md:table-cell">
                    <RoleBadge roleName={user.role?.name} detailedName={user.role?.detailed_name} />
                  </td>
                  <td className="px-6 py-4 hidden lg:table-cell text-on-surface-variant">
                    {user.tenant_name || t("admin.users.noTenant")}
                  </td>
                  <td className="px-6 py-4 hidden lg:table-cell">
                    {user.email_verified_at ? (
                      <span className="material-symbols-outlined text-on-tertiary-fixed-variant text-lg" style={{ fontVariationSettings: "'FILL' 1" }}>check_circle</span>
                    ) : (
                      <span className="material-symbols-outlined text-outline text-lg">radio_button_unchecked</span>
                    )}
                  </td>
                  <td className="px-6 py-4 hidden xl:table-cell text-xs text-on-surface-variant">
                    {formatDistanceToNow(new Date(user.created_at), { addSuffix: true })}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}

        {/* Pagination */}
        {data && data.total_pages > 1 && (
          <div className="px-6 py-4 border-t border-outline-variant/10 flex items-center justify-between">
            <span className="text-xs text-on-surface-variant">
              {data.total} users — page {data.page} of {data.total_pages}
            </span>
            <div className="flex gap-2">
              <button
                disabled={!data.has_prev}
                onClick={() => setPage((p) => p - 1)}
                className="p-1.5 rounded-lg text-on-surface-variant hover:bg-surface-container-high disabled:opacity-40 transition-colors"
              >
                <span className="material-symbols-outlined text-lg">chevron_left</span>
              </button>
              <button
                disabled={!data.has_next}
                onClick={() => setPage((p) => p + 1)}
                className="p-1.5 rounded-lg text-on-surface-variant hover:bg-surface-container-high disabled:opacity-40 transition-colors"
              >
                <span className="material-symbols-outlined text-lg">chevron_right</span>
              </button>
            </div>
          </div>
        )}
      </div>

      <UserSheet open={sheetOpen} onOpenChange={setSheetOpen} user={selectedUser} />
      <UserCreateDialog open={createOpen} onOpenChange={setCreateOpen} />
    </div>
  );
}
