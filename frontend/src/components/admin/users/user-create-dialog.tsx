"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { useCreateAdminUser, useAdminRoles } from "@/hooks/use-admin";
import { useQuery } from "@tanstack/react-query";
import apiClient, { ApiError } from "@/lib/api-client";
import type { AdminUser } from "@/types";

interface UserCreateDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function UserCreateDialog({ open, onOpenChange }: UserCreateDialogProps) {
  const { t } = useTranslation();
  const createUser = useCreateAdminUser();
  const { data: roles } = useAdminRoles();

  const { data: tenants } = useQuery({
    queryKey: ["admin", "tenants-list"],
    queryFn: () =>
      apiClient.get<{ items: AdminUser[] }>("/admin/users", {
        params: { page: -1 },
      }).then((r) => {
        const seen = new Set<number>();
        return r.items
          .filter((u) => {
            if (seen.has(u.tenant_id)) return false;
            seen.add(u.tenant_id);
            return true;
          })
          .map((u) => ({ id: u.tenant_id, name: u.tenant_name }));
      }),
    enabled: open,
  });

  const [form, setForm] = useState({
    fullname: "",
    email: "",
    password: "",
    role_id: 0,
    tenant_id: 0,
  });
  const [errors, setErrors] = useState<Record<string, string>>({});

  function validate() {
    const e: Record<string, string> = {};
    if (!form.fullname.trim()) e.fullname = "Required";
    if (!form.email.trim()) e.email = "Required";
    if (!form.password.trim()) e.password = "Required";
    if (!form.role_id) e.role_id = "Required";
    if (!form.tenant_id) e.tenant_id = "Required";
    setErrors(e);
    return Object.keys(e).length === 0;
  }

  function handleSubmit() {
    if (!validate()) return;
    createUser.mutate(form, {
      onSuccess: () => {
        toast.success(t("admin.users.createUser"));
        onOpenChange(false);
        setForm({ fullname: "", email: "", password: "", role_id: 0, tenant_id: 0 });
      },
      onError: (error) => {
        toast.error(
          error instanceof ApiError
            ? ((error.body as { detail?: string } | undefined)?.detail ?? "Failed to create user")
            : "Failed to create user"
        );
      },
    });
  }

  const inputClass =
    "w-full bg-surface-container-low border-none rounded-lg py-3 px-4 text-sm text-on-surface focus:ring-2 focus:ring-primary-container/10";
  const labelClass =
    "block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest mb-2";

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="bg-surface-container-lowest border border-outline-variant/15 rounded-2xl max-w-md">
        <DialogHeader>
          <DialogTitle className="text-lg font-bold text-on-surface">
            {t("admin.users.createUser")}
          </DialogTitle>
        </DialogHeader>

        <div className="space-y-4 mt-2">
          <div>
            <label className={labelClass}>{t("admin.users.fields.fullname")}</label>
            <input
              className={inputClass}
              value={form.fullname}
              onChange={(e) => setForm((f) => ({ ...f, fullname: e.target.value }))}
              placeholder="John Doe"
            />
            {errors.fullname && <p className="text-xs text-error mt-1">{errors.fullname}</p>}
          </div>
          <div>
            <label className={labelClass}>{t("admin.users.fields.email")}</label>
            <input
              className={inputClass}
              type="email"
              value={form.email}
              onChange={(e) => setForm((f) => ({ ...f, email: e.target.value }))}
              placeholder="john@example.com"
            />
            {errors.email && <p className="text-xs text-error mt-1">{errors.email}</p>}
          </div>
          <div>
            <label className={labelClass}>{t("admin.users.fields.password")}</label>
            <input
              className={inputClass}
              type="password"
              value={form.password}
              onChange={(e) => setForm((f) => ({ ...f, password: e.target.value }))}
              placeholder="Min. 8 chars, upper, lower, number, special"
            />
            {errors.password && <p className="text-xs text-error mt-1">{errors.password}</p>}
          </div>
          <div>
            <label className={labelClass}>{t("admin.users.fields.role")}</label>
            <select
              className={`${inputClass} appearance-none`}
              value={form.role_id || ""}
              onChange={(e) => setForm((f) => ({ ...f, role_id: Number(e.target.value) }))}
            >
              <option value="">{t("admin.users.fields.selectRole")}</option>
              {roles?.map((r) => (
                <option key={r.id} value={r.id}>{r.detailed_name}</option>
              ))}
            </select>
            {errors.role_id && <p className="text-xs text-error mt-1">{errors.role_id}</p>}
          </div>
          <div>
            <label className={labelClass}>{t("admin.users.fields.tenant")}</label>
            <select
              className={`${inputClass} appearance-none`}
              value={form.tenant_id || ""}
              onChange={(e) => setForm((f) => ({ ...f, tenant_id: Number(e.target.value) }))}
            >
              <option value="">{t("admin.users.fields.selectTenant")}</option>
              {tenants?.map((t) => (
                <option key={t.id} value={t.id}>{t.name}</option>
              ))}
            </select>
            {errors.tenant_id && <p className="text-xs text-error mt-1">{errors.tenant_id}</p>}
          </div>
        </div>

        <div className="mt-6 flex gap-3">
          <button
            onClick={() => onOpenChange(false)}
            className="flex-1 py-3 text-sm font-medium text-on-surface-variant border border-outline-variant/30 rounded-lg hover:bg-surface-container-high transition-colors"
          >
            Cancel
          </button>
          <button
            onClick={handleSubmit}
            disabled={createUser.isPending}
            className="flex-1 py-3 text-sm font-semibold bg-primary-container text-on-primary rounded-lg shadow-ambient hover:opacity-95 active:scale-[0.98] transition-all disabled:opacity-50"
          >
            {createUser.isPending ? "Creating..." : t("admin.users.createUser")}
          </button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
