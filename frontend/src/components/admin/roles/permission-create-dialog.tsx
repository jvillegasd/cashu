"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import { toast } from "sonner";
import { useCreateAdminPermission } from "@/hooks/use-admin";
import { ApiError } from "@/lib/api-client";

interface PermissionCreateDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function PermissionCreateDialog({
  open,
  onOpenChange,
}: PermissionCreateDialogProps) {
  const { t } = useTranslation();
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const createPermission = useCreateAdminPermission();

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!name.trim()) return;

    createPermission.mutate(
      { name: name.trim(), description: description.trim() || undefined },
      {
        onSuccess: () => {
          toast.success(t("admin.permissions.createPermission"));
          setName("");
          setDescription("");
          onOpenChange(false);
        },
        onError: (error) =>
          toast.error(
            error instanceof ApiError
              ? ((error.body as { detail?: string } | undefined)?.detail ??
                  "Failed to create permission")
              : "Failed to create permission"
          ),
      }
    );
  }

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      <div
        className="fixed inset-0 bg-on-surface/30"
        onClick={() => onOpenChange(false)}
      />
      <div className="relative bg-surface-container-lowest rounded-xl shadow-ambient w-full max-w-md p-6 space-y-4">
        <h2 className="text-lg font-bold text-on-surface">
          {t("admin.permissions.createPermission")}
        </h2>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest mb-2">
              {t("admin.permissions.fields.name")}
            </label>
            <input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder={t("admin.permissions.fields.namePlaceholder")}
              className="w-full bg-surface-container-low border-none rounded-lg py-3 px-4 text-sm text-on-surface focus:ring-2 focus:ring-primary-container/10"
              autoFocus
            />
          </div>
          <div>
            <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest mb-2">
              {t("admin.permissions.fields.description")}
            </label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder={t(
                "admin.permissions.fields.descriptionPlaceholder"
              )}
              rows={2}
              className="w-full bg-surface-container-low border-none rounded-lg py-3 px-4 text-sm text-on-surface focus:ring-2 focus:ring-primary-container/10 resize-none"
            />
          </div>
          <div className="flex gap-3">
            <button
              type="button"
              onClick={() => onOpenChange(false)}
              className="flex-1 py-2.5 text-sm text-on-surface-variant border border-outline-variant/30 rounded-lg hover:bg-surface-container-high transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={!name.trim() || createPermission.isPending}
              className="flex-1 bg-primary-container text-on-primary rounded-lg py-2.5 text-sm font-semibold shadow-ambient hover:opacity-95 active:scale-[0.98] transition-all disabled:opacity-50"
            >
              {t("admin.permissions.createPermission")}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
