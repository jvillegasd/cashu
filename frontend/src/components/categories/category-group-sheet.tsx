"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import { useAllCategoryGroups, useCreateCategoryGroup, useUpdateCategoryGroup } from "@/hooks/use-categories";
import type { CategoryGroup } from "@/types";

interface CategoryGroupSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  group?: CategoryGroup | null;
}

function showSuccessToast(title: string, subtitle: string) {
  toast.custom(() => (
    <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-[#4edea3]">
      <div className="w-10 h-10 bg-tertiary-fixed rounded-lg flex items-center justify-center shrink-0">
        <span className="material-symbols-outlined text-on-tertiary-fixed font-bold">check</span>
      </div>
      <div className="flex flex-col">
        <p className="text-on-surface font-bold text-sm tracking-tight">{title}</p>
        <p className="text-on-surface-variant text-xs font-medium">{subtitle}</p>
      </div>
    </div>
  ), { position: "bottom-left", duration: 4000 });
}

function showErrorToast(message: string, title?: string) {
  toast.custom(() => (
    <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-error">
      <div className="w-10 h-10 bg-error-container rounded-lg flex items-center justify-center shrink-0">
        <span className="material-symbols-outlined text-on-error-container font-bold">error</span>
      </div>
      <div className="flex flex-col">
        <p className="text-on-surface font-bold text-sm tracking-tight">{title ?? "Validation Error"}</p>
        <p className="text-on-surface-variant text-xs font-medium">{message}</p>
      </div>
    </div>
  ), { position: "bottom-left", duration: 4000 });
}

export function CategoryGroupSheet({ open, onOpenChange, group }: CategoryGroupSheetProps) {
  const { t } = useTranslation();
  const isEditing = !!group;
  const { data: categoryGroups = [] } = useAllCategoryGroups();
  const createGroup = useCreateCategoryGroup();
  const updateGroup = useUpdateCategoryGroup();

  const [name, setName] = useState(group?.name ?? "");
  const [description, setDescription] = useState(group?.description ?? "");
  const [treatAsIncome, setTreatAsIncome] = useState(group?.treatAsIncome ?? false);
  const [hidden, setHidden] = useState(group?.hidden ?? false);
  const [linkedCategories, setLinkedCategories] = useState<Set<number>>(
    group ? new Set(group.categories.map((c) => c.id)) : new Set()
  );
  const [error, setError] = useState("");

  const isSaving = createGroup.isPending || updateGroup.isPending;

  // Get unassigned categories (not in any group, or in this group if editing)
  type UnassignedCategory = CategoryGroup["categories"][number] & { groupId: number };
  const unassigned: UnassignedCategory[] = categoryGroups
    .flatMap((g: CategoryGroup) => g.categories.map((c): UnassignedCategory => ({ ...c, groupId: g.id })))
    .filter((c) => !group || c.groupId === group.id);

  function toggleCategory(id: number) {
    setLinkedCategories((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  function handleSave() {
    if (!name.trim()) {
      setError(t("categories.groupSheet.nameRequired"));
      showErrorToast(t("categories.groupSheet.nameRequired"), t("common.validationError"));
      return;
    }
    const payload = {
      name: name.trim(),
      description: description.trim(),
      treat_as_income: treatAsIncome,
      hidden,
    };
    const callbacks = {
      onSuccess: () => {
        onOpenChange(false);
        showSuccessToast(isEditing ? t("categories.groupSheet.updated") : t("categories.groupSheet.created"), name);
      },
      onError: () => showErrorToast(t("categories.groupSheet.saveFailed"), t("common.validationError")),
    };
    if (isEditing) {
      updateGroup.mutate({ id: group!.id, ...payload }, callbacks);
    } else {
      createGroup.mutate(payload, callbacks);
    }
  }

  const inputClass = "w-full bg-surface-container-low border-none rounded-lg p-4 text-sm text-on-surface focus:ring-2 focus:ring-primary-container/10 outline-none transition-all";

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent side="right" showCloseButton={false} className="w-full max-w-md bg-surface-container-lowest p-0 flex flex-col border-l border-outline-variant/15">
        <SheetHeader className="px-8 pt-10 pb-6 flex flex-row justify-between items-center space-y-0">
          <SheetTitle className="text-2xl font-extrabold tracking-tight text-on-surface">
            {isEditing ? t("categories.groupSheet.editTitle") : t("categories.groupSheet.createTitle")}
          </SheetTitle>
          <button onClick={() => onOpenChange(false)} className="p-2 hover:bg-surface-container-low rounded-lg transition-colors">
            <span className="material-symbols-outlined text-on-surface-variant">close</span>
          </button>
        </SheetHeader>

        <div className="flex-1 px-8 overflow-y-auto space-y-6 py-4">
          {/* Name */}
          <div className="space-y-2">
            <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">{t("categories.groupSheet.groupName")}</label>
            <input
              value={name}
              onChange={(e) => { setName(e.target.value); setError(""); }}
              className={cn(inputClass, error && "ring-2 ring-error/30")}
              placeholder={t("categories.groupSheet.groupNamePlaceholder")}
              type="text"
            />
            {error && <p className="text-xs font-medium text-error">{error}</p>}
          </div>

          {/* Description */}
          <div className="space-y-2">
            <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">{t("categories.groupSheet.description")}</label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className={cn(inputClass, "resize-none")}
              placeholder={t("categories.groupSheet.descriptionPlaceholder")}
              rows={3}
            />
          </div>

          {/* Treat as Income */}
          <div className="flex items-center justify-between gap-4 py-4 border-t border-outline-variant/15">
            <div>
              <p className="text-sm font-semibold text-on-surface">{t("categories.groupSheet.treatAsIncome")}</p>
              <p className="text-xs text-on-surface-variant">{t("categories.groupSheet.treatAsIncomeHelp")}</p>
            </div>
            <button
              onClick={() => setTreatAsIncome(!treatAsIncome)}
              className={cn("w-11 h-6 rounded-full relative shrink-0 transition-colors duration-200", treatAsIncome ? "bg-tertiary-fixed" : "bg-surface-dim")}
            >
              <div className={cn("absolute top-1 left-1 w-4 h-4 rounded-full transition-transform duration-200 ease-in-out", treatAsIncome ? "translate-x-[18px] bg-on-tertiary-fixed" : "translate-x-0 bg-on-surface-variant")} />
            </button>
          </div>

          {/* Hide from Tracking */}
          <div className="flex items-center justify-between gap-4 py-4 border-t border-outline-variant/15">
            <div>
              <p className="text-sm font-semibold text-on-surface">{t("categories.groupSheet.hideFromTracking")}</p>
              <p className="text-xs text-on-surface-variant">{t("categories.groupSheet.hideFromTrackingHelp")}</p>
            </div>
            <button
              onClick={() => setHidden(!hidden)}
              className={cn("w-11 h-6 rounded-full relative shrink-0 transition-colors duration-200", hidden ? "bg-error" : "bg-surface-dim")}
            >
              <div className={cn("absolute top-1 left-1 w-4 h-4 rounded-full transition-transform duration-200 ease-in-out", hidden ? "translate-x-[18px] bg-on-primary" : "translate-x-0 bg-on-surface-variant")} />
            </button>
          </div>

          {/* Link Categories */}
          <div className="space-y-4 border-t border-outline-variant/15 pt-6">
            <div className="flex justify-between items-end">
              <div>
                <h3 className="text-xs font-bold text-on-surface uppercase tracking-wider">{t("categories.groupSheet.linkCategories")}</h3>
                <p className="text-xs text-on-surface-variant mt-1">{t("categories.groupSheet.linkCategoriesHelp")}</p>
              </div>
              <span className="text-[10px] font-bold text-on-surface-variant uppercase bg-surface-container-high px-2 py-0.5 rounded">
                {unassigned.length} {t("categories.groupSheet.available")}
              </span>
            </div>
            <div className="bg-surface-container-low rounded-xl overflow-hidden max-h-64 overflow-y-auto">
              {unassigned.map((cat, i) => (
                <label
                  key={cat.id}
                  className={cn(
                    "flex items-center p-4 hover:bg-surface-container-high cursor-pointer transition-colors",
                    i < unassigned.length - 1 && "border-b border-outline-variant/10"
                  )}
                >
                  <input
                    type="checkbox"
                    checked={linkedCategories.has(cat.id)}
                    onChange={() => toggleCategory(cat.id)}
                    className="w-4 h-4 rounded border-outline-variant text-primary-container focus:ring-primary-container/20"
                  />
                  <div className="ml-4">
                    <span className="block text-sm font-medium text-on-surface">{cat.name}</span>
                    <span className="block text-xs text-on-surface-variant">{cat.description}</span>
                  </div>
                </label>
              ))}
            </div>
          </div>
        </div>

        <div className="px-8 py-8 border-t border-outline-variant/10 glass-nav flex items-center gap-4">
          <button onClick={handleSave} disabled={isSaving} className="flex-1 py-4 bg-primary-container text-on-primary font-bold text-sm rounded-lg hover:shadow-lg transition-all active:scale-[0.98] uppercase tracking-widest disabled:opacity-60">
            {isSaving ? t("common.saving") : isEditing ? t("categories.groupSheet.updateGroup") : t("categories.groupSheet.createGroup")}
          </button>
          <button onClick={() => onOpenChange(false)} className="px-6 py-4 bg-secondary-container text-on-secondary-container font-medium rounded-lg hover:bg-surface-container-high transition-all uppercase tracking-widest text-sm">
            {t("common.cancel")}
          </button>
        </div>
      </SheetContent>
    </Sheet>
  );
}
