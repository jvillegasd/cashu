"use client";

import { useState, useEffect } from "react";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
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
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [treatAsIncome, setTreatAsIncome] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (category) {
      setName(category.name);
      setDescription(category.description);
      setTreatAsIncome(category.treatAsIncome);
    } else {
      setName("");
      setDescription("");
      setTreatAsIncome(false);
    }
    setError("");
  }, [category, open]);

  function handleSave() {
    if (!name.trim()) {
      setError("Category name is required");
      showErrorToast("Category name is required");
      return;
    }
    onOpenChange(false);
    showSuccessToast(
      isEditing ? "Category Updated" : "Category Created",
      name
    );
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

          {/* Treat as Income */}
          <div className="flex items-center justify-between py-4 border-t border-outline-variant/15">
            <div>
              <p className="text-sm font-semibold text-on-surface">Treat as Income</p>
              <p className="text-xs text-on-surface-variant">Mark this to record credits instead of debits.</p>
            </div>
            <button
              onClick={() => setTreatAsIncome(!treatAsIncome)}
              className={cn("w-12 h-6 rounded-full relative transition-colors duration-200", treatAsIncome ? "bg-tertiary-fixed" : "bg-surface-dim")}
            >
              <div className={cn("absolute top-1 left-1 w-4 h-4 rounded-full transition-transform duration-200 ease-in-out", treatAsIncome ? "translate-x-6 bg-on-tertiary-fixed" : "translate-x-0 bg-on-surface-variant")} />
            </button>
          </div>
        </div>

        <div className="px-8 py-8 border-t border-outline-variant/10 flex flex-col gap-3">
          <button onClick={handleSave} className="w-full py-4 bg-primary-container text-on-primary font-bold text-sm rounded-lg hover:shadow-lg transition-all active:scale-[0.98] uppercase tracking-widest">
            {isEditing ? "Update Category" : "Create Category"}
          </button>
          <button onClick={() => onOpenChange(false)} className="w-full py-3 text-on-surface-variant font-bold text-sm rounded-lg hover:bg-surface-container-low transition-all uppercase tracking-widest">
            Cancel
          </button>
        </div>
      </SheetContent>
    </Sheet>
  );
}
