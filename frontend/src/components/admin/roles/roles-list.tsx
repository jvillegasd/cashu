"use client";

import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { cn } from "@/lib/utils";
import { useAdminRoles } from "@/hooks/use-admin";
import { RoleDetail } from "./role-detail";
import { RoleCreateDialog } from "./role-create-dialog";

export function RolesManager() {
  const { t } = useTranslation();
  const [selectedRoleId, setSelectedRoleId] = useState<number | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const { data: roles, isLoading } = useAdminRoles();

  const selectedRole = roles?.find((r) => r.id === selectedRoleId) ?? null;

  // Auto-select first role
  useEffect(() => {
    if (!selectedRoleId && roles && roles.length > 0) {
      setSelectedRoleId(roles[0].id);
    }
  }, [roles, selectedRoleId]);

  return (
    <div className="grid grid-cols-12 gap-6">
      {/* Left — roles list (3 cols) */}
      <div className="col-span-12 lg:col-span-3">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">
            Roles
          </h3>
          <button
            onClick={() => setCreateOpen(true)}
            className="w-7 h-7 flex items-center justify-center rounded-lg text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface transition-colors"
            title={t("admin.roles.createRole")}
          >
            <span className="material-symbols-outlined text-lg">add</span>
          </button>
        </div>

        {isLoading ? (
          <div className="space-y-2">
            {[...Array(3)].map((_, i) => (
              <div key={i} className="h-14 bg-surface-container-high/40 rounded-xl animate-pulse" />
            ))}
          </div>
        ) : (
          <div className="space-y-2">
            {(roles ?? []).map((role) => (
              <button
                key={role.id}
                onClick={() => setSelectedRoleId(role.id)}
                className={cn(
                  "w-full text-left p-4 rounded-xl transition-all",
                  selectedRoleId === role.id
                    ? "bg-surface-container-high border border-outline-variant/15 shadow-ambient"
                    : "bg-surface-container-lowest hover:bg-surface-container-high border border-transparent"
                )}
              >
                <div className="flex items-center justify-between">
                  <p className="text-sm font-semibold text-on-surface">{role.detailed_name}</p>
                  <span className="text-[10px] font-bold text-on-surface-variant bg-surface-dim px-1.5 py-0.5 rounded">
                    {role.permissions.length}
                  </span>
                </div>
                <p className="text-[10px] text-on-surface-variant mt-0.5 uppercase tracking-wider">
                  {role.name}
                </p>
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Right — role detail (9 cols) */}
      <div className="col-span-12 lg:col-span-9">
        {selectedRole ? (
          <RoleDetail
            key={selectedRole.id}
            role={selectedRole}
            onDeleted={() => setSelectedRoleId(null)}
          />
        ) : (
          <div className="bg-surface-container-lowest rounded-xl shadow-ambient p-12 flex flex-col items-center gap-2">
            <span className="material-symbols-outlined text-3xl text-on-surface-variant/30">
              admin_panel_settings
            </span>
            <p className="text-sm text-on-surface-variant">{t("admin.roles.selectRole")}</p>
          </div>
        )}
      </div>

      <RoleCreateDialog open={createOpen} onOpenChange={setCreateOpen} />
    </div>
  );
}
