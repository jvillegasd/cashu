"use client";

import { useState, useEffect } from "react";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import { useAllCategoryGroups, useCreateCategory, useUpdateCategory } from "@/hooks/use-categories";
import type { Category } from "@/types";

interface CategorySheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  category?: Category | null;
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

function showErrorToast(message: string) {
  toast.custom(() => (
    <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-error">
      <div className="w-10 h-10 bg-error-container rounded-lg flex items-center justify-center shrink-0">
        <span className="material-symbols-outlined text-on-error-container font-bold">error</span>
      </div>
      <div className="flex flex-col">
        <p className="text-on-surface font-bold text-sm tracking-tight">Validation Error</p>
        <p className="text-on-surface-variant text-xs font-medium">{message}</p>
      </div>
    </div>
  ), { position: "bottom-left", duration: 4000 });
}

export function CategorySheet({ open, onOpenChange, category }: CategorySheetProps) {
  const isEditing = !!category;
  const { data: categoryGroups = [] } = useAllCategoryGroups();
  const createCategory = useCreateCategory();
  const updateCategory = useUpdateCategory();

  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [groupId, setGroupId] = useState<string>("");
  const [ownTreatAsIncome, setOwnTreatAsIncome] = useState(false);
  const [ownHidden, setOwnHidden] = useState(false);
  const [error, setError] = useState("");

  const selectedGroup = categoryGroups.find((g) => String(g.id) === groupId);
  const treatAsIncome = selectedGroup ? selectedGroup.treatAsIncome : ownTreatAsIncome;
  const hidden = selectedGroup ? selectedGroup.hidden : ownHidden;
  const isSaving = createCategory.isPending || updateCategory.isPending;

  useEffect(() => {
    if (category) {
      setName(category.name);
      setDescription(category.description);
      setOwnTreatAsIncome(category.treatAsIncome);
      setOwnHidden(category.hidden);
      const parentGroup = categoryGroups.find((g) => g.categories.some((c) => c.id === category.id));
      setGroupId(parentGroup ? String(parentGroup.id) : "");
    } else {
      setName("");
      setDescription("");
      setGroupId("");
      setOwnTreatAsIncome(false);
      setOwnHidden(false);
    }
    setError("");
  }, [category, open, categoryGroups]);

  function handleSave() {
    if (!name.trim()) {
      setError("Category name is required");
      showErrorToast("Category name is required");
      return;
    }
    const payload = {
      name: name.trim(),
      description: description.trim(),
      treat_as_income: selectedGroup ? selectedGroup.treatAsIncome : ownTreatAsIncome,
      hidden: selectedGroup ? selectedGroup.hidden : ownHidden,
      category_group_id: groupId ? Number(groupId) : null,
    };
    const callbacks = {
      onSuccess: () => {
        onOpenChange(false);
        showSuccessToast(isEditing ? "Category Updated" : "Category Created", name);
      },
      onError: () => showErrorToast("Failed to save category"),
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
            {isEditing ? "Edit Category" : "Create Category"}
          </SheetTitle>
          <button onClick={() => onOpenChange(false)} className="p-2 hover:bg-surface-container-low rounded-lg transition-colors">
            <span className="material-symbols-outlined text-on-surface-variant">close</span>
          </button>
        </SheetHeader>

        <div className="flex-1 px-8 overflow-y-auto space-y-6 py-4">
          {/* Name */}
          <div className="space-y-2">
            <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">Category Name</label>
            <input
              value={name}
              onChange={(e) => { setName(e.target.value); setError(""); }}
              className={cn(inputClass, error && "ring-2 ring-error/30")}
              placeholder="e.g. Groceries, Rent"
              type="text"
            />
            {error && <p className="text-xs font-medium text-error">{error}</p>}
          </div>

          {/* Description */}
          <div className="space-y-2">
            <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">Description</label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className={cn(inputClass, "resize-none")}
              placeholder="Briefly describe this category..."
              rows={4}
            />
          </div>

          {/* Category Group */}
          <div className="space-y-2">
            <label className="text-xs font-bold text-on-surface-variant uppercase tracking-widest">Category Group</label>
            <div className="relative">
              <select
                value={groupId}
                onChange={(e) => setGroupId(e.target.value)}
                className={cn(inputClass, "appearance-none cursor-pointer")}
              >
                <option value="">None (Ungrouped)</option>
                {categoryGroups.map((g) => (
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
                Inherited from {selectedGroup.name}
              </p>
              <div className="flex items-center justify-between py-2">
                <span className="text-sm text-on-surface">Treat as Income</span>
                <span className={cn("text-xs font-bold uppercase", treatAsIncome ? "text-on-tertiary-fixed-variant" : "text-on-surface-variant")}>
                  {treatAsIncome ? "Yes" : "No"}
                </span>
              </div>
              <div className="flex items-center justify-between py-2">
                <span className="text-sm text-on-surface">Hidden from Tracking</span>
                <span className={cn("text-xs font-bold uppercase", hidden ? "text-error" : "text-on-surface-variant")}>
                  {hidden ? "Yes" : "No"}
                </span>
              </div>
              <p className="text-[10px] text-on-surface-variant">
                These settings are managed at the category group level.
              </p>
            </div>
          ) : (
            /* Own settings (editable, ungrouped) */
            <>
              <div className="flex items-center justify-between py-4 border-t border-outline-variant/15">
                <div>
                  <p className="text-sm font-semibold text-on-surface">Treat as Income</p>
                  <p className="text-xs text-on-surface-variant">Record credits instead of debits.</p>
                </div>
                <button
                  onClick={() => setOwnTreatAsIncome(!ownTreatAsIncome)}
                  className={cn("w-12 h-6 rounded-full relative transition-colors duration-200", ownTreatAsIncome ? "bg-tertiary-fixed" : "bg-surface-dim")}
                >
                  <div className={cn("absolute top-1 left-1 w-4 h-4 rounded-full transition-transform duration-200 ease-in-out", ownTreatAsIncome ? "translate-x-6 bg-on-tertiary-fixed" : "translate-x-0 bg-on-surface-variant")} />
                </button>
              </div>
              <div className="flex items-center justify-between py-4 border-t border-outline-variant/15">
                <div>
                  <p className="text-sm font-semibold text-on-surface">Hide from Tracking</p>
                  <p className="text-xs text-on-surface-variant">Exclude from reports and budgets.</p>
                </div>
                <button
                  onClick={() => setOwnHidden(!ownHidden)}
                  className={cn("w-12 h-6 rounded-full relative transition-colors duration-200", ownHidden ? "bg-error" : "bg-surface-dim")}
                >
                  <div className={cn("absolute top-1 left-1 w-4 h-4 rounded-full transition-transform duration-200 ease-in-out", ownHidden ? "translate-x-6 bg-on-primary" : "translate-x-0 bg-on-surface-variant")} />
                </button>
              </div>
            </>
          )}
        </div>

        <div className="px-8 py-8 border-t border-outline-variant/10 flex flex-col gap-3">
          <button onClick={handleSave} disabled={isSaving} className="w-full py-4 bg-primary-container text-on-primary font-bold text-sm rounded-lg hover:shadow-lg transition-all active:scale-[0.98] uppercase tracking-widest disabled:opacity-60">
            {isSaving ? "Saving..." : isEditing ? "Update Category" : "Create Category"}
          </button>
          <button onClick={() => onOpenChange(false)} className="w-full py-3 text-on-surface-variant font-bold text-sm rounded-lg hover:bg-surface-container-low transition-all uppercase tracking-widest">
            Cancel
          </button>
        </div>
      </SheetContent>
    </Sheet>
  );
}
