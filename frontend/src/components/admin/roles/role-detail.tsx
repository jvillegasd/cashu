"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import {
  useAdminPermissions,
  useUpdateAdminRole,
  useDeleteAdminRole,
  useAssignPermission,
  useRevokePermission,
} from "@/hooks/use-admin";
import { ApiError } from "@/lib/api-client";
import type { AdminRoleWithPermissions } from "@/types";

const PROTECTED_ROLES = new Set(["admin", "user", "tenant_owner"]);

interface RoleDetailProps {
  role: AdminRoleWithPermissions;
  onDeleted: () => void;
}

export function RoleDetail({ role, onDeleted }: RoleDetailProps) {
  const { t } = useTranslation();
  const [editName, setEditName] = useState(role.detailed_name);
  const [editDesc, setEditDesc] = useState(role.description ?? "");
  const [confirmDelete, setConfirmDelete] = useState(false);

  const { data: allPermissions } = useAdminPermissions();
  const updateRole = useUpdateAdminRole();
  const deleteRole = useDeleteAdminRole();
  const assignPerm = useAssignPermission();
  const revokePerm = useRevokePermission();

  const assignedIds = new Set(role.permissions.map((p) => p.id));
  const isProtected = PROTECTED_ROLES.has(role.name);

  function handleSave() {
    updateRole.mutate(
      {
        roleId: role.id,
        data: { detailed_name: editName, description: editDesc || undefined },
      },
      {
        onSuccess: () => toast.success("Role updated"),
        onError: () => toast.error("Failed to update role"),
      }
    );
  }

  function handleTogglePermission(permId: number, isAssigned: boolean) {
    if (isAssigned) {
      revokePerm.mutate(
        { roleId: role.id, permissionId: permId },
        { onError: () => toast.error("Failed to revoke permission") }
      );
    } else {
      assignPerm.mutate(
        { roleId: role.id, permissionId: permId },
        { onError: () => toast.error("Failed to assign permission") }
      );
    }
  }

  function handleDelete() {
    deleteRole.mutate(role.id, {
      onSuccess: () => {
        toast.success(t("admin.roles.deleteRole"));
        onDeleted();
      },
      onError: (error) =>
        toast.error(
          error instanceof ApiError
            ? ((error.body as { detail?: string } | undefined)?.detail ?? "Failed to delete role")
            : "Failed to delete role"
        ),
    });
  }

  return (
    <div className="bg-surface-container-lowest rounded-xl shadow-ambient p-6 space-y-6">
      {/* Role name & description */}
      <div className="space-y-4">
        <div className="flex items-center gap-2">
          <span className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant bg-surface-container-low px-2 py-0.5 rounded">
            {role.name}
          </span>
          {isProtected && (
            <span className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant/60">
              Protected
            </span>
          )}
        </div>

        <div className="space-y-3">
          <div>
            <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest mb-2">
              {t("admin.roles.fields.detailedName")}
            </label>
            <input
              value={editName}
              onChange={(e) => setEditName(e.target.value)}
              disabled={isProtected}
              className="w-full bg-surface-container-low border-none rounded-lg py-3 px-4 text-sm text-on-surface focus:ring-2 focus:ring-primary-container/10 disabled:opacity-50"
            />
          </div>
          <div>
            <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest mb-2">
              {t("admin.roles.fields.description")}
            </label>
            <textarea
              value={editDesc}
              onChange={(e) => setEditDesc(e.target.value)}
              disabled={isProtected}
              rows={2}
              className="w-full bg-surface-container-low border-none rounded-lg py-3 px-4 text-sm text-on-surface focus:ring-2 focus:ring-primary-container/10 resize-none disabled:opacity-50"
              placeholder={t("admin.roles.fields.descriptionPlaceholder")}
            />
          </div>
          {!isProtected && (
            <button
              onClick={handleSave}
              disabled={updateRole.isPending}
              className="bg-primary-container text-on-primary rounded-lg px-4 py-2.5 text-sm font-semibold shadow-ambient hover:opacity-95 active:scale-[0.98] transition-all disabled:opacity-50"
            >
              {updateRole.isPending ? "Saving..." : "Save Changes"}
            </button>
          )}
        </div>
      </div>

      {/* Permissions grid */}
      <div>
        <h3 className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant mb-3">
          {t("admin.roles.permissions")}
        </h3>
        {allPermissions && allPermissions.length > 0 ? (
          <div className="space-y-2">
            {allPermissions.map((perm) => {
              const isAssigned = assignedIds.has(perm.id);
              const isPending =
                (assignPerm.isPending || revokePerm.isPending);
              return (
                <div
                  key={perm.id}
                  className={cn(
                    "flex items-center justify-between p-3 rounded-xl transition-colors",
                    isAssigned
                      ? "bg-primary-container/5 border border-primary-container/10"
                      : "bg-surface-container-low"
                  )}
                >
                  <div>
                    <p className="text-xs font-semibold text-on-surface">{perm.name}</p>
                    {perm.description && (
                      <p className="text-[10px] text-on-surface-variant mt-0.5">{perm.description}</p>
                    )}
                  </div>
                  <button
                    onClick={() => handleTogglePermission(perm.id, isAssigned)}
                    disabled={isPending}
                    className={cn(
                      "w-10 h-5 rounded-full relative transition-colors duration-200 disabled:opacity-50",
                      isAssigned ? "bg-primary-container" : "bg-surface-dim"
                    )}
                  >
                    <span
                      className={cn(
                        "absolute top-0.5 w-4 h-4 rounded-full bg-white shadow transition-transform duration-200 ease-in-out",
                        isAssigned ? "translate-x-5" : "translate-x-0.5"
                      )}
                    />
                  </button>
                </div>
              );
            })}
          </div>
        ) : (
          <p className="text-xs text-on-surface-variant">{t("admin.roles.noPermissions")}</p>
        )}
      </div>

      {/* Delete */}
      {!isProtected && (
        <div className="border-t border-outline-variant/10 pt-4">
          {isProtected ? (
            <p className="text-xs text-on-surface-variant">{t("admin.roles.protectedRole")}</p>
          ) : !confirmDelete ? (
            <button
              onClick={() => setConfirmDelete(true)}
              className="flex items-center gap-2 text-sm font-medium text-error hover:bg-error-container/20 px-3 py-2 rounded-lg transition-colors"
            >
              <span className="material-symbols-outlined text-lg">delete</span>
              {t("admin.roles.deleteRole")}
            </button>
          ) : (
            <div className="space-y-2">
              <p className="text-xs text-on-surface-variant">{t("admin.roles.confirmDelete")}</p>
              <div className="flex gap-2">
                <button
                  onClick={() => setConfirmDelete(false)}
                  className="flex-1 py-2 text-sm text-on-surface-variant border border-outline-variant/30 rounded-lg hover:bg-surface-container-high transition-colors"
                >
                  Cancel
                </button>
                <button
                  onClick={handleDelete}
                  disabled={deleteRole.isPending}
                  className="flex-1 py-2 text-sm font-semibold text-on-error bg-error rounded-lg hover:opacity-90 transition-opacity disabled:opacity-50"
                >
                  Delete
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
