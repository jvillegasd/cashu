"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import { useAllCategoryGroups, useCreateCategory, useUpdateCategory } from "@/hooks/use-categories";
import type { Category, CategoryGroup } from "@/types";

interface CategorySheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  category?: Category | null;
  /**
   * When `true`, all inputs are disabled and the Save button is hidden.
   * Pages should pass `readOnly={!canUpdateCategory}` for the edit instance
   * so users without update permission can still inspect the record without
   * walking into a 403.
   */
  readOnly?: boolean;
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

export function CategorySheet({ open, onOpenChange, category, readOnly = false }: CategorySheetProps) {
  const { t } = useTranslation();
  const isEditing = !!category;
  // Read-only only applies in edit mode — create is gated by canCreateCategory
  // at the page level (the Add button is hidden).
  const isReadOnly = readOnly && isEditing;
  const { data: categoryGroups = [] } = useAllCategoryGroups();
  const createCategory = useCreateCategory();
  const updateCategory = useUpdateCategory();

  const parentGroup = category
    ? categoryGroups.find((g: CategoryGroup) => g.categories.some((c: Category) => c.id === category.id))
    : null;

  const [name, setName] = useState(category?.name ?? "");
  const [description, setDescription] = useState(category?.description ?? "");
  const [groupId, setGroupId] = useState<string>(parentGroup ? String(parentGroup.id) : "");
  const [ownTreatAsIncome, setOwnTreatAsIncome] = useState(category?.treatAsIncome ?? false);
  const [ownHidden, setOwnHidden] = useState(category?.hidden ?? false);
  const [rolloverType, setRolloverType] = useState(category?.rolloverType ?? "none");
  const [rolloverStartMonth, setRolloverStartMonth] = useState(category?.rolloverStartMonth ?? "");
  const [error, setError] = useState("");

  const selectedGroup = categoryGroups.find((g: CategoryGroup) => String(g.id) === groupId);
  const treatAsIncome = selectedGroup ? selectedGroup.treatAsIncome : ownTreatAsIncome;
  const hidden = selectedGroup ? selectedGroup.hidden : ownHidden;
  const isSaving = createCategory.isPending || updateCategory.isPending;

  function handleSave() {
    if (!name.trim()) {
      setError(t("categories.sheet.nameRequired"));
      showErrorToast(t("categories.sheet.nameRequired"), t("common.validationError"));
      return;
    }
    const payload = {
      name: name.trim(),
      description: description.trim(),
      treat_as_income: selectedGroup ? selectedGroup.treatAsIncome : ownTreatAsIncome,
      hidden: selectedGroup ? selectedGroup.hidden : ownHidden,
      category_group_id: groupId ? Number(groupId) : null,
      rollover_type: rolloverType,
      rollover_start_month: rolloverType !== "none" && rolloverStartMonth ? rolloverStartMonth : null,
    };
    const callbacks = {
      onSuccess: () => {
        onOpenChange(false);
        showSuccessToast(isEditing ? t("categories.sheet.updated") : t("categories.sheet.created"), name);
      },
      onError: () => showErrorToast(t("categories.sheet.saveFailed"), t("common.validationError")),
    };
    if (isEditing) {
      updateCategory.mutate({ id: category!.id, ...payload }, callbacks);
    } else {
      createCategory.mutate(payload, callbacks);
    }
  }

  const inputClass = "w-full bg-surface-container-low border-none rounded-lg p-4 text-sm text-on-surface focus:ring-2 focus:ring-primary-container/10 outline-none transition-all";

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent side="right" showCloseButton={false} className="w-full max-w-md bg-surface-container-lowest p-0 flex flex-col border-l border-outline-variant/15">
        <SheetHeader className="px-8 pt-10 pb-6 flex flex-row justify-between items-center space-y-0">
          <SheetTitle className="text-2xl font-extrabold tracking-tight text-on-surface">
            {isEditing ? t("categories.sheet.editTitle") : t("categories.sheet.createTitle")}
          </SheetTitle>
          <button onClick={() => onOpenChange(false)} className="p-2 hover:bg-surface-container-low rounded-lg transition-colors">
            <span className="material-symbols-outlined text-on-surface-variant">close</span>
          </button>
        </SheetHeader>

        <div className="flex-1 px-8 overflow-y-auto space-y-6 py-4">
          {isReadOnly && (
            <div className="flex items-start gap-3 rounded-lg bg-surface-container-low px-4 py-3 text-xs text-on-surface-variant">
              <span className="material-symbols-outlined text-base">lock</span>
              <span>{t("common.readOnly")}</span>
            </div>
          )}
          {/* Name */}
          <div className="space-y-2">
            <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">{t("categories.sheet.categoryName")}</label>
            <input
              value={name}
              onChange={(e) => { setName(e.target.value); setError(""); }}
              className={cn(inputClass, error && "ring-2 ring-error/30", isReadOnly && "opacity-70 cursor-not-allowed")}
              placeholder={t("categories.sheet.categoryNamePlaceholder")}
              type="text"
              disabled={isReadOnly}
            />
            {error && <p className="text-xs font-medium text-error">{error}</p>}
          </div>

          {/* Description */}
          <div className="space-y-2">
            <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">{t("categories.sheet.description")}</label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className={cn(inputClass, "resize-none", isReadOnly && "opacity-70 cursor-not-allowed")}
              placeholder={t("categories.sheet.descriptionPlaceholder")}
              rows={4}
              disabled={isReadOnly}
            />
          </div>

          {/* Category Group */}
          <div className="space-y-2">
            <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">{t("categories.sheet.categoryGroup")}</label>
            <div className="relative">
              <select
                value={groupId}
                onChange={(e) => setGroupId(e.target.value)}
                className={cn(inputClass, "appearance-none cursor-pointer", isReadOnly && "opacity-70 cursor-not-allowed")}
                disabled={isReadOnly}
              >
                <option value="">{t("categories.sheet.noneUngrouped")}</option>
                {categoryGroups.map((g: CategoryGroup) => (
                  <option key={g.id} value={String(g.id)}>{g.name}</option>
                ))}
              </select>
              <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-on-surface-variant text-sm">expand_more</span>
            </div>
          </div>

          {selectedGroup ? (
            /* Inherited Settings (read-only) */
            <div className="border-t border-outline-variant/15 pt-4 space-y-3">
              <p className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant">
                {`${t("categories.sheet.inheritedFrom")} ${selectedGroup.name}`}
              </p>
              <div className="flex items-center justify-between py-2">
                <span className="text-sm text-on-surface">{t("categories.sheet.treatAsIncome")}</span>
                <span className={cn("text-xs font-bold uppercase", treatAsIncome ? "text-on-tertiary-fixed-variant" : "text-on-surface-variant")}>
                  {treatAsIncome ? t("categories.sheet.yes") : t("categories.sheet.no")}
                </span>
              </div>
              <div className="flex items-center justify-between py-2">
                <span className="text-sm text-on-surface">{t("categories.sheet.hiddenFromTracking")}</span>
                <span className={cn("text-xs font-bold uppercase", hidden ? "text-error" : "text-on-surface-variant")}>
                  {hidden ? t("categories.sheet.yes") : t("categories.sheet.no")}
                </span>
              </div>
              <p className="text-[10px] text-on-surface-variant">
                {t("categories.sheet.managedAtGroupLevel")}
              </p>
            </div>
          ) : (
            /* Own settings (editable, ungrouped) */
            <>
              <div className="flex items-center justify-between gap-4 py-4 border-t border-outline-variant/15">
                <div>
                  <p className="text-sm font-semibold text-on-surface">{t("categories.sheet.treatAsIncome")}</p>
                  <p className="text-xs text-on-surface-variant">{t("categories.sheet.recordCredits")}</p>
                </div>
                <button
                  onClick={() => setOwnTreatAsIncome(!ownTreatAsIncome)}
                  disabled={isReadOnly}
                  className={cn("w-11 h-6 rounded-full relative shrink-0 transition-colors duration-200", ownTreatAsIncome ? "bg-tertiary-fixed" : "bg-surface-dim", isReadOnly && "opacity-70 cursor-not-allowed")}
                >
                  <div className={cn("absolute top-1 left-1 w-4 h-4 rounded-full transition-transform duration-200 ease-in-out", ownTreatAsIncome ? "translate-x-[18px] bg-on-tertiary-fixed" : "translate-x-0 bg-on-surface-variant")} />
                </button>
              </div>
              <div className="flex items-center justify-between gap-4 py-4 border-t border-outline-variant/15">
                <div>
                  <p className="text-sm font-semibold text-on-surface">{t("categories.sheet.hideFromTracking")}</p>
                  <p className="text-xs text-on-surface-variant">{t("categories.sheet.excludeFromReports")}</p>
                </div>
                <button
                  onClick={() => setOwnHidden(!ownHidden)}
                  disabled={isReadOnly}
                  className={cn("w-11 h-6 rounded-full relative shrink-0 transition-colors duration-200", ownHidden ? "bg-error" : "bg-surface-dim", isReadOnly && "opacity-70 cursor-not-allowed")}
                >
                  <div className={cn("absolute top-1 left-1 w-4 h-4 rounded-full transition-transform duration-200 ease-in-out", ownHidden ? "translate-x-[18px] bg-on-primary" : "translate-x-0 bg-on-surface-variant")} />
                </button>
              </div>

              {/* Rollover Settings */}
              {!ownTreatAsIncome && (
                <div className="border-t border-outline-variant/15 pt-4 space-y-4">
                  <div className="space-y-2">
                    <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">
                      {t("categories.sheet.rolloverType")}
                    </label>
                    <div className="relative">
                      <select
                        value={rolloverType}
                        onChange={(e) => setRolloverType(e.target.value as "none" | "same_category" | "general_pool")}
                        className={cn(inputClass, "appearance-none cursor-pointer", isReadOnly && "opacity-70 cursor-not-allowed")}
                        disabled={isReadOnly}
                      >
                        <option value="none">{t("categories.sheet.rolloverNone")}</option>
                        <option value="same_category">{t("categories.sheet.rolloverSameCategory")}</option>
                        <option value="general_pool">{t("categories.sheet.rolloverGeneralPool")}</option>
                      </select>
                      <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-on-surface-variant text-sm">expand_more</span>
                    </div>
                    <p className="text-[10px] text-on-surface-variant">
                      {rolloverType === "none" && t("categories.sheet.rolloverNoneHelp")}
                      {rolloverType === "same_category" && t("categories.sheet.rolloverSameCategoryHelp")}
                      {rolloverType === "general_pool" && t("categories.sheet.rolloverGeneralPoolHelp")}
                    </p>
                  </div>
                  {rolloverType !== "none" && (
                    <div className="space-y-2">
                      <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">
                        {t("categories.sheet.rolloverStartMonth")}
                      </label>
                      <input
                        type="month"
                        value={rolloverStartMonth ? rolloverStartMonth.slice(0, 7) : ""}
                        onChange={(e) => setRolloverStartMonth(e.target.value ? `${e.target.value}-01` : "")}
                        className={cn(inputClass, isReadOnly && "opacity-70 cursor-not-allowed")}
                        disabled={isReadOnly}
                      />
                      <p className="text-[10px] text-on-surface-variant">
                        {t("categories.sheet.rolloverStartMonthHelp")}
                      </p>
                    </div>
                  )}
                </div>
              )}
            </>
          )}
        </div>

        <div className="px-8 py-8 border-t border-outline-variant/10 flex flex-col gap-3">
          {!isReadOnly && (
            <button onClick={handleSave} disabled={isSaving} className="w-full py-4 bg-primary-container text-on-primary font-bold text-sm rounded-lg hover:shadow-lg transition-all active:scale-[0.98] uppercase tracking-widest disabled:opacity-60">
              {isSaving ? t("common.saving") : isEditing ? t("categories.sheet.updateCategory") : t("categories.sheet.createCategory")}
            </button>
          )}
          <button onClick={() => onOpenChange(false)} className="w-full py-3 text-on-surface-variant font-bold text-sm rounded-lg hover:bg-surface-container-low transition-all uppercase tracking-widest">
            {isReadOnly ? t("common.close") : t("common.cancel")}
          </button>
        </div>
      </SheetContent>
    </Sheet>
  );
}
