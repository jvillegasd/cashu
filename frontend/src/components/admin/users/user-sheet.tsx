"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import { toast } from "sonner";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { RoleBadge } from "./role-badge";
import {
  useUpdateAdminUser,
  useDeleteAdminUser,
  useAdminRoles,
} from "@/hooks/use-admin";
import type { AdminUser } from "@/types";

interface UserSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  user: AdminUser | null;
}

export function UserSheet({ open, onOpenChange, user }: UserSheetProps) {
  const { t } = useTranslation();
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [selectedRoleId, setSelectedRoleId] = useState<number | null>(null);
  const { data: roles } = useAdminRoles();
  const updateUser = useUpdateAdminUser();
  const deleteUser = useDeleteAdminUser();

  const isDeleted = !!user?.deleted_at;

  function handleRoleChange() {
    if (!user || selectedRoleId === null) return;
    updateUser.mutate(
      { userId: user.id, data: { role_id: selectedRoleId } },
      {
        onSuccess: () => {
          toast.success(t("admin.users.editUser"));
          setSelectedRoleId(null);
          onOpenChange(false);
        },
        onError: () => toast.error("Failed to update user"),
      }
    );
  }

  function handleDelete() {
    if (!user) return;
    deleteUser.mutate(user.id, {
      onSuccess: () => {
        toast.success(t("admin.users.deleteUser"));
        setConfirmDelete(false);
        onOpenChange(false);
      },
      onError: () => toast.error("Failed to delete user"),
    });
  }

  if (!user) return null;

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent side="right" className="w-full sm:max-w-md bg-surface-container-lowest border-l border-outline-variant/15 p-0 flex flex-col">
        <SheetHeader className="px-6 py-5 border-b border-outline-variant/10 flex-shrink-0">
          <div className="flex items-center justify-between">
            <SheetTitle className="text-lg font-bold text-on-surface">
              {t("admin.users.editUser")}
            </SheetTitle>
            <button
              onClick={() => onOpenChange(false)}
              className="p-1.5 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-surface-container-high transition-colors"
            >
              <span className="material-symbols-outlined text-xl">close</span>
            </button>
          </div>
        </SheetHeader>

        <div className="flex-1 overflow-y-auto px-6 py-6 space-y-6">
          {/* User info */}
          <div className="flex items-center gap-4 p-4 bg-surface-container-low rounded-xl">
            <div className="w-12 h-12 rounded-full bg-secondary-container flex items-center justify-center text-sm font-bold text-on-surface shrink-0">
              {user.fullname.split(" ").map((n) => n[0]).join("").toUpperCase().slice(0, 2)}
            </div>
            <div className="min-w-0">
              <p className="font-semibold text-on-surface truncate">{user.fullname}</p>
              <p className="text-xs text-on-surface-variant truncate">{user.email}</p>
            </div>
          </div>

          {/* Details */}
          <div className="space-y-3">
            <div className="flex justify-between items-center py-2 border-b border-outline-variant/10">
              <span className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">
                {t("admin.users.columns.role")}
              </span>
              <RoleBadge roleName={user.role?.name} detailedName={user.role?.detailed_name} />
            </div>
            <div className="flex justify-between items-center py-2 border-b border-outline-variant/10">
              <span className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">
                {t("admin.users.columns.tenant")}
              </span>
              <span className="text-sm text-on-surface">{user.tenant_name || t("admin.users.noTenant")}</span>
            </div>
            <div className="flex justify-between items-center py-2 border-b border-outline-variant/10">
              <span className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">
                {t("admin.users.columns.verified")}
              </span>
              {user.email_verified_at ? (
                <span className="material-symbols-outlined text-on-tertiary-fixed-variant text-lg" style={{ fontVariationSettings: "'FILL' 1" }}>check_circle</span>
              ) : (
                <span className="text-xs text-on-surface-variant">{t("admin.users.notVerified")}</span>
              )}
            </div>
            {isDeleted && (
              <div className="flex justify-between items-center py-2 border-b border-outline-variant/10">
                <span className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">Status</span>
                <span className="text-[10px] font-bold text-error bg-error-container px-2 py-0.5 rounded uppercase">Deleted</span>
              </div>
            )}
          </div>

          {/* Assign Role */}
          {!isDeleted && (
            <div className="space-y-3">
              <p className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">
                {t("admin.users.fields.role")}
              </p>
              <select
                value={selectedRoleId ?? user.role?.id ?? ""}
                onChange={(e) => setSelectedRoleId(e.target.value ? Number(e.target.value) : null)}
                className="w-full bg-surface-container-low border-none rounded-lg py-3 px-4 text-sm text-on-surface focus:ring-2 focus:ring-primary-container/10 appearance-none"
              >
                <option value="">{t("admin.users.fields.selectRole")}</option>
                {roles?.map((role) => (
                  <option key={role.id} value={role.id}>
                    {role.detailed_name}
                  </option>
                ))}
              </select>
              <button
                onClick={handleRoleChange}
                disabled={selectedRoleId === null || updateUser.isPending}
                className="w-full bg-primary-container text-on-primary rounded-lg py-3 text-sm font-semibold shadow-ambient hover:opacity-95 active:scale-[0.98] transition-all disabled:opacity-50"
              >
                {updateUser.isPending ? "Saving..." : "Save Role"}
              </button>
            </div>
          )}
        </div>

        {/* Delete */}
        {!isDeleted && (
          <div className="px-6 py-4 border-t border-outline-variant/10 shrink-0">
            {!confirmDelete ? (
              <button
                onClick={() => setConfirmDelete(true)}
                className="w-full flex items-center justify-center gap-2 py-2.5 text-sm font-medium text-error hover:bg-error-container/20 rounded-lg transition-colors"
              >
                <span className="material-symbols-outlined text-lg">delete</span>
                {t("admin.users.deleteUser")}
              </button>
            ) : (
              <div className="space-y-2">
                <p className="text-xs text-center text-on-surface-variant">{t("admin.users.confirmDelete")}</p>
                <div className="grid grid-cols-2 gap-2">
                  <button
                    onClick={() => setConfirmDelete(false)}
                    className="py-2.5 text-sm font-medium text-on-surface-variant border border-outline-variant/30 rounded-lg hover:bg-surface-container-high transition-colors"
                  >
                    Cancel
                  </button>
                  <button
                    onClick={handleDelete}
                    disabled={deleteUser.isPending}
                    className="py-2.5 text-sm font-semibold text-on-error bg-error rounded-lg hover:opacity-90 transition-opacity disabled:opacity-50"
                  >
                    {deleteUser.isPending ? "Deleting..." : "Delete"}
                  </button>
                </div>
              </div>
            )}
          </div>
        )}
      </SheetContent>
    </Sheet>
  );
}
