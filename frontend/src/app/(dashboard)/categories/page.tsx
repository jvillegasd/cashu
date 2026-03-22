"use client";

import { useState } from "react";
import { PageHeader } from "@/components/layout/page-header";
import { categoryGroups } from "@/lib/mock-data";
import { CategorySheet } from "@/components/categories/category-sheet";
import { CategoryGroupSheet } from "@/components/categories/category-group-sheet";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import type { Category, CategoryGroup } from "@/types";

export default function CategoriesPage() {
  const [expandedGroups, setExpandedGroups] = useState<Set<number>>(
    new Set(categoryGroups.map((g) => g.id))
  );
  const [addCategoryOpen, setAddCategoryOpen] = useState(false);
  const [addGroupOpen, setAddGroupOpen] = useState(false);
  const [editCategory, setEditCategory] = useState<Category | null>(null);
  const [editGroup, setEditGroup] = useState<CategoryGroup | null>(null);

  const toggleGroup = (id: number) => {
    setExpandedGroups((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  return (
    <div className="max-w-[1000px] mx-auto">
      <PageHeader
        title="Categories"
        subtitle="Define the architectural boundaries of your capital flow."
        actions={
          <DropdownMenu>
            <DropdownMenuTrigger>
              <div className="bg-primary-container text-on-primary px-5 py-2.5 rounded-lg text-xs font-bold uppercase tracking-wider hover:opacity-95 transition-all flex items-center gap-2 shadow-ambient cursor-pointer">
                <span className="material-symbols-outlined text-sm">add</span>
                Add Category
                <span className="material-symbols-outlined text-sm">expand_more</span>
              </div>
            </DropdownMenuTrigger>
            <DropdownMenuContent className="bg-surface-container-lowest shadow-ambient border-none rounded-lg p-1">
              <DropdownMenuItem
                onClick={() => setAddCategoryOpen(true)}
                className="flex items-center gap-2 px-4 py-3 rounded-lg text-sm font-medium cursor-pointer hover:bg-surface-container-high"
              >
                <span className="material-symbols-outlined text-base text-on-surface-variant">add</span>
                Add Category
              </DropdownMenuItem>
              <DropdownMenuItem
                onClick={() => setAddGroupOpen(true)}
                className="flex items-center gap-2 px-4 py-3 rounded-lg text-sm font-medium cursor-pointer hover:bg-surface-container-high"
              >
                <span className="material-symbols-outlined text-base text-on-surface-variant">create_new_folder</span>
                Add Category Group
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        }
      />
      <div className="bg-surface-container-lowest shadow-ambient rounded-xl overflow-hidden">
        {/* Table header */}
        <div className="grid grid-cols-12 gap-4 px-6 py-4 text-[10px] font-bold uppercase tracking-widest text-on-surface-variant border-b border-outline-variant/10 bg-surface-container-low/30">
          <div className="col-span-4">Name</div>
          <div className="col-span-5">Description</div>
          <div className="col-span-3 text-center">Treat as Income</div>
        </div>
        {/* Groups and categories */}
        {categoryGroups.map((group) => (
          <div key={group.id}>
            {/* Group row — clickable to expand, double-click or dedicated button to edit */}
            <div
              onClick={() => setEditGroup(group)}
              className="grid grid-cols-12 gap-4 px-6 py-4 items-center bg-surface-container-low/50 cursor-pointer hover:bg-surface-container-low transition-colors group/row"
            >
              <div className="col-span-4 flex items-center gap-3">
                <button onClick={(e) => { e.stopPropagation(); toggleGroup(group.id); }} className="hover:bg-surface-container-high rounded-lg p-0.5 transition-colors">
                  <span
                    className="material-symbols-outlined text-on-surface-variant text-sm transition-transform duration-200"
                    style={{ transform: expandedGroups.has(group.id) ? "rotate(0deg)" : "rotate(-90deg)" }}
                  >
                    expand_more
                  </span>
                </button>
                <span className="text-sm font-bold uppercase tracking-wider text-on-surface">
                  {group.name}
                </span>
                <span className="px-2 py-0.5 bg-surface-container-high rounded-full text-[10px] text-on-surface-variant font-bold">
                  {group.categories.length}
                </span>
              </div>
              <div className="col-span-5 text-sm text-on-surface-variant">
                {group.description}
              </div>
              <div className="col-span-3 text-center">
                {group.treatAsIncome && (
                  <span
                    className="material-symbols-outlined text-[#4edea3]"
                    style={{ fontVariationSettings: "'FILL' 1" }}
                  >
                    check_circle
                  </span>
                )}
              </div>
            </div>
            {/* Child categories */}
            {expandedGroups.has(group.id) &&
              group.categories.map((cat) => (
                <div
                  key={cat.id}
                  onClick={() => setEditCategory(cat)}
                  className="grid grid-cols-12 gap-4 px-6 py-4 items-center pl-14 hover:bg-surface-container-high/30 cursor-pointer transition-colors"
                >
                  <div className="col-span-4 text-sm font-semibold text-on-surface">
                    {cat.name}
                  </div>
                  <div className="col-span-5 text-sm text-on-surface-variant">
                    {cat.description}
                  </div>
                  <div className="col-span-3 text-center">
                    {cat.treatAsIncome ? (
                      <span
                        className="material-symbols-outlined text-[#4edea3]"
                        style={{ fontVariationSettings: "'FILL' 1" }}
                      >
                        check_circle
                      </span>
                    ) : (
                      <span className="material-symbols-outlined text-outline-variant">
                        radio_button_unchecked
                      </span>
                    )}
                  </div>
                </div>
              ))}
          </div>
        ))}
      </div>

      {/* Modals */}
      <CategorySheet open={addCategoryOpen} onOpenChange={setAddCategoryOpen} />
      <CategorySheet open={!!editCategory} onOpenChange={(v) => { if (!v) setEditCategory(null); }} category={editCategory} />
      <CategoryGroupSheet open={addGroupOpen} onOpenChange={setAddGroupOpen} />
      <CategoryGroupSheet open={!!editGroup} onOpenChange={(v) => { if (!v) setEditGroup(null); }} group={editGroup} />
    </div>
  );
}
