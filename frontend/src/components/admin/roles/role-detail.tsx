"use client";

import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import {
  useAdminPermissions,
  useUpdateAdminRole,
  useDeleteAdminRole,
  useAssignPermission,
  useRevokePermission,
  useUpdateAdminPermission,
  useDeleteAdminPermission,
} from "@/hooks/use-admin";
import { ApiError } from "@/lib/api-client";
import type { AdminRoleWithPermissions, AdminPermission } from "@/types";
import { PermissionCreateDialog } from "./permission-create-dialog";

const PROTECTED_ROLES = new Set(["admin", "user", "tenant_owner"]);

type PermissionGroupKey =
  | "account"
  | "category"
  | "transaction"
  | "budget"
  | "recurrent"
  | "dashboard"
  | "notification"
  | "admin"
  | "profile"
  | "other";

// Ordered so the UI is stable regardless of permission arrival order.
const PERMISSION_GROUP_ORDER: PermissionGroupKey[] = [
  "account",
  "category",
  "transaction",
  "budget",
  "recurrent",
  "dashboard",
  "notification",
  "admin",
  "profile",
  "other",
];

function groupPermissionKey(name: string): PermissionGroupKey {
  if (name.endsWith("_category_group")) return "category";
  if (name.endsWith("_account")) return "account";
  if (name.endsWith("_category")) return "category";
  if (name.endsWith("_transaction")) return "transaction";
  if (name.endsWith("_budget")) return "budget";
  if (name.endsWith("_recurrent")) return "recurrent";
  if (name === "read_dashboard") return "dashboard";
  if (name === "manage_notifications") return "notification";
  if (
    name.endsWith("_user") ||
    name === "manage_roles" ||
    name === "admin_panel_access" ||
    name === "view_sensitive_data"
  ) {
    return "admin";
  }
  if (name.endsWith("_own_profile")) return "profile";
  return "other";
}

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

  const [createPermOpen, setCreatePermOpen] = useState(false);
  const [editingPerm, setEditingPerm] = useState<AdminPermission | null>(null);
  const [editPermName, setEditPermName] = useState("");
  const [editPermDesc, setEditPermDesc] = useState("");
  const [deletingPermId, setDeletingPermId] = useState<number | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [collapsedGroups, setCollapsedGroups] = useState<
    Partial<Record<PermissionGroupKey, boolean>>
  >({});

  const updatePerm = useUpdateAdminPermission();
  const deletePerm = useDeleteAdminPermission();

  const assignedIds = new Set(role.permissions.map((p) => p.id));
  const isProtected = PROTECTED_ROLES.has(role.name);

  const groupedPermissions = useMemo(() => {
    const query = searchQuery.trim().toLowerCase();
    const buckets = new Map<PermissionGroupKey, AdminPermission[]>();
    for (const perm of allPermissions ?? []) {
      if (query) {
        const matchesName = perm.name.toLowerCase().includes(query);
        const matchesDesc = (perm.description ?? "").toLowerCase().includes(query);
        if (!matchesName && !matchesDesc) continue;
      }
      const key = groupPermissionKey(perm.name);
      const bucket = buckets.get(key);
      if (bucket) {
        bucket.push(perm);
      } else {
        buckets.set(key, [perm]);
      }
    }
    return PERMISSION_GROUP_ORDER.filter((key) => buckets.has(key)).map((key) => ({
      key,
      permissions: buckets.get(key)!.sort((a, b) => a.name.localeCompare(b.name)),
    }));
  }, [allPermissions, searchQuery]);

  const hasAnyMatches = groupedPermissions.length > 0;

  function toggleGroup(key: PermissionGroupKey) {
    setCollapsedGroups((prev) => ({ ...prev, [key]: !prev[key] }));
  }

  function startEditPerm(perm: AdminPermission) {
    setEditingPerm(perm);
    setEditPermName(perm.name);
    setEditPermDesc(perm.description ?? "");
  }

  function handleSavePerm() {
    if (!editingPerm) return;
    updatePerm.mutate(
      {
        permissionId: editingPerm.id,
        data: {
          name: editPermName.trim() || undefined,
          description: editPermDesc.trim() || undefined,
        },
      },
      {
        onSuccess: () => {
          toast.success(t("admin.permissions.editPermission"));
          setEditingPerm(null);
        },
        onError: (error) =>
          toast.error(
            error instanceof ApiError
              ? ((error.body as { detail?: string } | undefined)?.detail ?? "Failed to update permission")
              : "Failed to update permission"
          ),
      }
    );
  }

  function handleDeletePerm(permId: number) {
    deletePerm.mutate(permId, {
      onSuccess: () => {
        toast.success(t("admin.permissions.deletePermission"));
        setDeletingPermId(null);
      },
      onError: (error) =>
        toast.error(
          error instanceof ApiError
            ? ((error.body as { detail?: string } | undefined)?.detail ?? "Failed to delete permission")
            : "Failed to delete permission"
        ),
    });
  }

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
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">
            {t("admin.roles.permissions")}
          </h3>
          <button
            onClick={() => setCreatePermOpen(true)}
            className="flex items-center gap-1 text-[10px] font-semibold text-on-surface-variant hover:text-on-surface transition-colors"
            title={t("admin.permissions.createPermission")}
          >
            <span className="material-symbols-outlined text-sm">add</span>
            {t("admin.permissions.createPermission")}
          </button>
        </div>

        {allPermissions && allPermissions.length > 0 && (
          <div className="mb-3 relative">
            <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-sm text-on-surface-variant pointer-events-none">
              search
            </span>
            <input
              type="search"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder={t("admin.permissions.searchPlaceholder")}
              className="w-full bg-surface-container-low border-none rounded-lg py-2.5 pl-9 pr-3 text-xs text-on-surface placeholder:text-on-surface-variant focus:ring-2 focus:ring-primary-container/10"
              data-cy="permission-search"
            />
          </div>
        )}

        {allPermissions && allPermissions.length > 0 ? (
          hasAnyMatches ? (
            <div className="space-y-3">
              {groupedPermissions.map(({ key, permissions }) => {
                const assignedCount = permissions.filter((p) => assignedIds.has(p.id)).length;
                const isCollapsed = collapsedGroups[key] ?? false;
                return (
                  <div key={key} data-cy={`permission-group-${key}`} className="space-y-1">
                    <button
                      type="button"
                      onClick={() => toggleGroup(key)}
                      className="w-full flex items-center justify-between px-3 py-2 rounded-lg bg-surface-container-low hover:bg-surface-container-high transition-colors"
                    >
                      <div className="flex items-center gap-2">
                        <span
                          className={cn(
                            "material-symbols-outlined text-sm text-on-surface-variant transition-transform",
                            isCollapsed ? "" : "rotate-90"
                          )}
                        >
                          chevron_right
                        </span>
                        <span className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">
                          {t(`admin.permissions.groups.${key}`)}
                        </span>
                      </div>
                      <span className="text-[10px] font-semibold text-on-surface-variant tabular-nums">
                        {assignedCount} / {permissions.length}
                      </span>
                    </button>
                    {!isCollapsed && (
                      <div className="space-y-2 pt-1">
                        {permissions.map((perm) => {
                          const isAssigned = assignedIds.has(perm.id);
                          const isPending = assignPerm.isPending || revokePerm.isPending;
                          const isEditing = editingPerm?.id === perm.id;
                          const isDeleting = deletingPermId === perm.id;

                          if (isEditing) {
                            return (
                              <div
                                key={perm.id}
                                className="p-3 rounded-xl bg-surface-container-low border border-primary-container/20 space-y-2"
                              >
                                <input
                                  value={editPermName}
                                  onChange={(e) => setEditPermName(e.target.value)}
                                  className="w-full bg-surface-container-lowest rounded-lg py-2 px-3 text-xs font-semibold text-on-surface focus:ring-2 focus:ring-primary-container/10 border-none"
                                  autoFocus
                                />
                                <input
                                  value={editPermDesc}
                                  onChange={(e) => setEditPermDesc(e.target.value)}
                                  placeholder={t("admin.permissions.fields.descriptionPlaceholder")}
                                  className="w-full bg-surface-container-lowest rounded-lg py-2 px-3 text-[10px] text-on-surface-variant focus:ring-2 focus:ring-primary-container/10 border-none"
                                />
                                <div className="flex gap-2 justify-end">
                                  <button
                                    onClick={() => setEditingPerm(null)}
                                    className="px-3 py-1.5 text-[10px] font-medium text-on-surface-variant hover:bg-surface-container-high rounded-lg transition-colors"
                                  >
                                    Cancel
                                  </button>
                                  <button
                                    onClick={handleSavePerm}
                                    disabled={!editPermName.trim() || updatePerm.isPending}
                                    className="px-3 py-1.5 text-[10px] font-semibold text-on-primary bg-primary-container rounded-lg hover:opacity-95 disabled:opacity-50 transition-all"
                                  >
                                    Save
                                  </button>
                                </div>
                              </div>
                            );
                          }

                          if (isDeleting) {
                            return (
                              <div
                                key={perm.id}
                                className="p-3 rounded-xl bg-error-container/10 border border-error/20 space-y-2"
                              >
                                <p className="text-xs text-on-surface">{t("admin.permissions.confirmDelete")}</p>
                                <div className="flex gap-2 justify-end">
                                  <button
                                    onClick={() => setDeletingPermId(null)}
                                    className="px-3 py-1.5 text-[10px] font-medium text-on-surface-variant hover:bg-surface-container-high rounded-lg transition-colors"
                                  >
                                    Cancel
                                  </button>
                                  <button
                                    onClick={() => handleDeletePerm(perm.id)}
                                    disabled={deletePerm.isPending}
                                    className="px-3 py-1.5 text-[10px] font-semibold text-on-error bg-error rounded-lg hover:opacity-90 disabled:opacity-50 transition-all"
                                  >
                                    Delete
                                  </button>
                                </div>
                              </div>
                            );
                          }

                          return (
                            <div
                              key={perm.id}
                              className={cn(
                                "group flex items-center justify-between p-3 rounded-xl transition-colors",
                                isAssigned
                                  ? "bg-primary-container/5 border border-primary-container/10"
                                  : "bg-surface-container-lowest"
                              )}
                            >
                              <div className="flex-1 min-w-0">
                                <p className="text-xs font-semibold text-on-surface">{perm.name}</p>
                                {perm.description && (
                                  <p className="text-[10px] text-on-surface-variant mt-0.5">{perm.description}</p>
                                )}
                              </div>
                              <div className="flex items-center gap-2">
                                <div className="hidden group-hover:flex items-center gap-1">
                                  <button
                                    onClick={() => startEditPerm(perm)}
                                    className="w-6 h-6 flex items-center justify-center rounded text-on-surface-variant hover:text-on-surface hover:bg-surface-container-high transition-colors"
                                    title={t("admin.permissions.editPermission")}
                                  >
                                    <span className="material-symbols-outlined text-sm">edit</span>
                                  </button>
                                  <button
                                    onClick={() => setDeletingPermId(perm.id)}
                                    className="w-6 h-6 flex items-center justify-center rounded text-on-surface-variant hover:text-error hover:bg-error-container/20 transition-colors"
                                    title={t("admin.permissions.deletePermission")}
                                  >
                                    <span className="material-symbols-outlined text-sm">delete</span>
                                  </button>
                                </div>
                                <button
                                  onClick={() => handleTogglePermission(perm.id, isAssigned)}
                                  disabled={isPending}
                                  className={cn(
                                    "w-11 h-6 rounded-full relative transition-colors duration-200 disabled:opacity-50",
                                    isAssigned ? "bg-tertiary-fixed" : "bg-surface-dim"
                                  )}
                                >
                                  <div
                                    className={cn(
                                      "absolute top-1 left-1 w-4 h-4 rounded-full transition-transform duration-200 ease-in-out",
                                      isAssigned ? "translate-x-[18px] bg-on-tertiary-fixed" : "translate-x-0 bg-on-surface-variant"
                                    )}
                                  />
                                </button>
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          ) : (
            <p className="text-xs text-on-surface-variant py-4 text-center">
              {t("admin.permissions.noMatches")}
            </p>
          )
        ) : (
          <p className="text-xs text-on-surface-variant">{t("admin.roles.noPermissions")}</p>
        )}
      </div>

      <PermissionCreateDialog open={createPermOpen} onOpenChange={setCreatePermOpen} />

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
