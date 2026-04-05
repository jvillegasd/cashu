"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { useCreateAdminRole } from "@/hooks/use-admin";
import { ApiError } from "@/lib/api-client";

interface RoleCreateDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function RoleCreateDialog({ open, onOpenChange }: RoleCreateDialogProps) {
  const { t } = useTranslation();
  const createRole = useCreateAdminRole();
  const [form, setForm] = useState({ name: "", detailed_name: "", description: "" });
  const [errors, setErrors] = useState<Record<string, string>>({});

  function validate() {
    const e: Record<string, string> = {};
    if (!form.name.trim()) e.name = "Required";
    if (!form.detailed_name.trim()) e.detailed_name = "Required";
    setErrors(e);
    return Object.keys(e).length === 0;
  }

  function handleSubmit() {
    if (!validate()) return;
    createRole.mutate(
      { name: form.name, detailed_name: form.detailed_name, description: form.description || undefined },
      {
        onSuccess: () => {
          toast.success(t("admin.roles.createRole"));
          onOpenChange(false);
          setForm({ name: "", detailed_name: "", description: "" });
        },
        onError: (error) =>
          toast.error(
            error instanceof ApiError
              ? ((error.body as { detail?: string } | undefined)?.detail ?? "Failed to create role")
              : "Failed to create role"
          ),
      }
    );
  }

  const inputClass = "w-full bg-surface-container-low border-none rounded-lg py-3 px-4 text-sm text-on-surface focus:ring-2 focus:ring-primary-container/10";
  const labelClass = "block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest mb-2";

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="bg-surface-container-lowest border border-outline-variant/15 rounded-2xl max-w-md">
        <DialogHeader>
          <DialogTitle className="text-lg font-bold text-on-surface">
            {t("admin.roles.createRole")}
          </DialogTitle>
        </DialogHeader>

        <div className="space-y-4 mt-2">
          <div>
            <label className={labelClass}>{t("admin.roles.fields.name")}</label>
            <input
              className={inputClass}
              value={form.name}
              onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
              placeholder="e.g. moderator"
            />
            {errors.name && <p className="text-xs text-error mt-1">{errors.name}</p>}
          </div>
          <div>
            <label className={labelClass}>{t("admin.roles.fields.detailedName")}</label>
            <input
              className={inputClass}
              value={form.detailed_name}
              onChange={(e) => setForm((f) => ({ ...f, detailed_name: e.target.value }))}
              placeholder="e.g. Moderator"
            />
            {errors.detailed_name && <p className="text-xs text-error mt-1">{errors.detailed_name}</p>}
          </div>
          <div>
            <label className={labelClass}>{t("admin.roles.fields.description")}</label>
            <textarea
              className={`${inputClass} resize-none`}
              rows={3}
              value={form.description}
              onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))}
              placeholder={t("admin.roles.fields.descriptionPlaceholder")}
            />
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
            disabled={createRole.isPending}
            className="flex-1 py-3 text-sm font-semibold bg-primary-container text-on-primary rounded-lg shadow-ambient hover:opacity-95 active:scale-[0.98] transition-all disabled:opacity-50"
          >
            {createRole.isPending ? "Creating..." : t("admin.roles.createRole")}
          </button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
