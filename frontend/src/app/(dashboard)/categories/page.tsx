"use client";

import { useState, useMemo } from "react";
import { useTranslation } from "react-i18next";
import { PageHeader } from "@/components/layout/page-header";
import { cn } from "@/lib/utils";
import { useAllCategoryGroups, useStandaloneCategories } from "@/hooks/use-categories";
import { usePermissions } from "@/hooks/use-permissions";
import { TableSkeleton, QueryError } from "@/components/shared/page-skeleton";
import { EmptyState } from "@/components/shared/empty-state";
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
  const { t } = useTranslation();
  const { data: categoryGroups = [], isLoading: groupsLoading, isError: groupsError, refetch: refetchGroups } = useAllCategoryGroups();
  const { data: standaloneCategories = [], isLoading: standaloneLoading, isError: standaloneError } = useStandaloneCategories();
  const { canCreateCategory, canUpdateCategory } = usePermissions();

  const isLoading = groupsLoading || (standaloneLoading && !standaloneError);

  const allGroupIds = useMemo(
    () => new Set<number>(categoryGroups.map((g: CategoryGroup) => g.id)),
    [categoryGroups]
  );
  const [expandedGroups, setExpandedGroups] = useState<Set<number> | null>(null);
  const effectiveExpanded = expandedGroups ?? allGroupIds;
  const [addCategoryOpen, setAddCategoryOpen] = useState(false);
  const [addGroupOpen, setAddGroupOpen] = useState(false);
  const [editCategory, setEditCategory] = useState<Category | null>(null);
  const [editGroup, setEditGroup] = useState<CategoryGroup | null>(null);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);

  // Build flat list: each item knows its group (or null for standalone)
  type FlatItem = { cat: Category; group: CategoryGroup | null };
  const flatItems: FlatItem[] = [
    ...categoryGroups.flatMap((g: CategoryGroup) => g.categories.map((c: Category) => ({ cat: c, group: g }))),
    ...standaloneCategories.map((c: Category) => ({ cat: c, group: null })),
  ];
  const total = flatItems.length;
  const totalPages = Math.ceil(total / pageSize);
  const start = (page - 1) * pageSize;
  const end = Math.min(start + pageSize, total);
  const visible = flatItems.slice(start, end);
  const hasPrev = page > 1;
  const hasNext = page < totalPages;

  // Group visible items for rendering
  type VisibleGroup = { group: CategoryGroup; cats: Category[] };
  const visibleGroups: VisibleGroup[] = [];
  const visibleStandalone: Category[] = [];
  for (const item of visible) {
    if (item.group) {
      const existing = visibleGroups.find((vg) => vg.group.id === item.group!.id);
      if (existing) existing.cats.push(item.cat);
      else visibleGroups.push({ group: item.group, cats: [item.cat] });
    } else {
      visibleStandalone.push(item.cat);
    }
  }

  function handlePageSizeChange(newSize: number) {
    setPageSize(newSize);
    setPage(1);
  }

  const toggleGroup = (id: number) => {
    const current = effectiveExpanded;
    const next = new Set<number>(current);
    if (next.has(id)) next.delete(id);
    else next.add(id);
    setExpandedGroups(next);
  };

  return (
    <div className="max-w-[1000px] mx-auto">
      <PageHeader
        title={t("categories.title")}
        subtitle={t("categories.subtitle")}
        actions={
          canCreateCategory ? (
            <DropdownMenu>
              <DropdownMenuTrigger>
                <div className="bg-primary-container text-on-primary px-5 py-2.5 rounded-lg text-xs font-bold uppercase tracking-wider hover:opacity-95 transition-all flex items-center gap-2 shadow-ambient cursor-pointer">
                  <span className="material-symbols-outlined text-sm">add</span>
                  {t("categories.addCategory")}
                  <span className="material-symbols-outlined text-sm">expand_more</span>
                </div>
              </DropdownMenuTrigger>
              <DropdownMenuContent className="bg-surface-container-lowest shadow-ambient border-none rounded-lg p-1">
                <DropdownMenuItem
                  onClick={() => setAddCategoryOpen(true)}
                  className="flex items-center gap-2 px-4 py-3 rounded-lg text-sm font-medium cursor-pointer hover:bg-surface-container-high"
                >
                  <span className="material-symbols-outlined text-base text-on-surface-variant">add</span>
                  {t("categories.addCategory")}
                </DropdownMenuItem>
                <DropdownMenuItem
                  onClick={() => setAddGroupOpen(true)}
                  className="flex items-center gap-2 px-4 py-3 rounded-lg text-sm font-medium cursor-pointer hover:bg-surface-container-high"
                >
                  <span className="material-symbols-outlined text-base text-on-surface-variant">create_new_folder</span>
                  {t("categories.addCategoryGroup")}
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          ) : undefined
        }
      />

      {isLoading ? (
        <TableSkeleton rows={8} />
      ) : groupsError ? (
        <QueryError message="Failed to load categories." onRetry={() => refetchGroups()} />
      ) : total === 0 ? (
        <EmptyState
          icon="category"
          title={t("categories.emptyTitle")}
          description={t("categories.emptyDescription")}
          action={
            canCreateCategory
              ? { label: t("categories.addCategory"), onClick: () => setAddCategoryOpen(true) }
              : undefined
          }
        />
      ) : (
      <>
      <div className="bg-surface-container-lowest shadow-ambient rounded-xl overflow-hidden">
        {/* Table header */}
        <div className="grid grid-cols-12 gap-4 px-6 py-4 text-[10px] font-bold uppercase tracking-widest text-on-surface-variant border-b border-outline-variant/10 bg-surface-container-low/30">
          <div className="col-span-3">{t("categories.tableHeaders.name")}</div>
          <div className="col-span-4">{t("categories.tableHeaders.description")}</div>
          <div className="col-span-2 text-center">{t("categories.tableHeaders.income")}</div>
          <div className="col-span-3 text-center">{t("categories.tableHeaders.tracking")}</div>
        </div>
        {/* Groups (paginated) */}
        {visibleGroups.map(({ group, cats }) => (
          <div key={group.id}>
            <div
              onClick={() => setEditGroup(group)}
              className="grid grid-cols-12 gap-4 px-6 py-4 items-center bg-surface-container-low/50 cursor-pointer hover:bg-surface-container-low transition-colors"
            >
              <div className="col-span-3 flex items-center gap-3">
                <button onClick={(e) => { e.stopPropagation(); toggleGroup(group.id); }} className="hover:bg-surface-container-high rounded-lg p-0.5 transition-colors">
                  <span
                    className="material-symbols-outlined text-on-surface-variant text-sm transition-transform duration-200"
                    style={{ transform: effectiveExpanded.has(group.id) ? "rotate(0deg)" : "rotate(-90deg)" }}
                  >
                    expand_more
                  </span>
                </button>
                <span className="text-sm font-bold uppercase tracking-wider text-on-surface">{group.name}</span>
                <span className="px-2 py-0.5 bg-surface-container-high rounded-full text-[10px] text-on-surface-variant font-bold">{cats.length}</span>
              </div>
              <div className="col-span-4 text-sm text-on-surface-variant">{group.description}</div>
              <div className="col-span-2 text-center">
                {group.treatAsIncome && (
                  <span className="material-symbols-outlined text-[#4edea3]" style={{ fontVariationSettings: "'FILL' 1" }}>check_circle</span>
                )}
              </div>
              <div className="col-span-3 text-center">
                {group.hidden ? (
                  <span className="material-symbols-outlined text-error text-[20px]">visibility_off</span>
                ) : (
                  <span className="material-symbols-outlined text-[#4edea3] text-[20px]" style={{ fontVariationSettings: "'FILL' 1" }}>visibility</span>
                )}
              </div>
            </div>
            {effectiveExpanded.has(group.id) && cats.map((cat) => (
              <div
                key={cat.id}
                onClick={() => setEditCategory(cat)}
                className={cn(
                  "grid grid-cols-12 gap-4 px-6 py-4 items-center pl-14 hover:bg-surface-container-high/30 cursor-pointer transition-colors",
                  (cat.hidden || group.hidden) && "opacity-50"
                )}
              >
                <div className="col-span-3 text-sm font-semibold text-on-surface">{cat.name}</div>
                <div className="col-span-4 text-sm text-on-surface-variant">{cat.description}</div>
                <div className="col-span-2 text-center">
                  {(cat.treatAsIncome || group.treatAsIncome) ? (
                    <span className="material-symbols-outlined text-[#4edea3]" style={{ fontVariationSettings: "'FILL' 1" }}>check_circle</span>
                  ) : (
                    <span className="material-symbols-outlined text-outline-variant">radio_button_unchecked</span>
                  )}
                </div>
                <div className="col-span-3 text-center">
                  {(cat.hidden || group.hidden) ? (
                    <span className="material-symbols-outlined text-error text-[20px]">visibility_off</span>
                  ) : (
                    <span className="material-symbols-outlined text-[#4edea3] text-[20px]" style={{ fontVariationSettings: "'FILL' 1" }}>visibility</span>
                  )}
                </div>
              </div>
            ))}
          </div>
        ))}
        {/* Standalone (paginated) */}
        {visibleStandalone.length > 0 && (
          <>
            <div className="grid grid-cols-12 gap-4 px-6 py-3 items-center bg-surface-container-low/50">
              <div className="col-span-3 flex items-center gap-3">
                <span className="material-symbols-outlined text-on-surface-variant text-sm">label_off</span>
                <span className="text-sm font-bold uppercase tracking-wider text-on-surface-variant">{t("categories.ungrouped")}</span>
                <span className="px-2 py-0.5 bg-surface-container-high rounded-full text-[10px] text-on-surface-variant font-bold">{visibleStandalone.length}</span>
              </div>
              <div className="col-span-9" />
            </div>
            {visibleStandalone.map((cat) => (
              <div
                key={cat.id}
                onClick={() => setEditCategory(cat)}
                className={cn(
                  "grid grid-cols-12 gap-4 px-6 py-4 items-center pl-14 hover:bg-surface-container-high/30 cursor-pointer transition-colors",
                  cat.hidden && "opacity-50"
                )}
              >
                <div className="col-span-3 text-sm font-semibold text-on-surface">{cat.name}</div>
                <div className="col-span-4 text-sm text-on-surface-variant">{cat.description}</div>
                <div className="col-span-2 text-center">
                  {cat.treatAsIncome ? (
                    <span className="material-symbols-outlined text-[#4edea3]" style={{ fontVariationSettings: "'FILL' 1" }}>check_circle</span>
                  ) : (
                    <span className="material-symbols-outlined text-outline-variant">radio_button_unchecked</span>
                  )}
                </div>
                <div className="col-span-3 text-center">
                  {cat.hidden ? (
                    <span className="material-symbols-outlined text-error text-[20px]">visibility_off</span>
                  ) : (
                    <span className="material-symbols-outlined text-[#4edea3] text-[20px]" style={{ fontVariationSettings: "'FILL' 1" }}>visibility</span>
                  )}
                </div>
              </div>
            ))}
          </>
        )}
      </div>

      {/* Pagination */}
      <div className="mt-6 flex items-center justify-between text-on-surface-variant">
        <div className="flex items-center gap-4">
          <span className="text-xs font-medium">
            Showing {start + 1}-{end} of {total}
          </span>
          <div className="flex items-center gap-2">
            <span className="text-xs text-on-surface-variant">Rows</span>
            <div className="flex items-center bg-surface-container-lowest rounded-lg shadow-ambient">
              {[10, 20, 50].map((size) => (
                <button
                  key={size}
                  onClick={() => handlePageSizeChange(size)}
                  className={cn(
                    "px-3 py-1.5 text-xs font-medium rounded-lg transition-all",
                    pageSize === size
                      ? "bg-primary-container text-on-primary"
                      : "text-on-surface-variant hover:text-on-surface"
                  )}
                >
                  {size}
                </button>
              ))}
            </div>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-xs font-medium">
            Page {page} of {totalPages}
          </span>
          <div className="flex gap-2">
            <button
              onClick={() => setPage((p) => p - 1)}
              disabled={!hasPrev}
              className="p-2 bg-surface-container-lowest rounded-lg hover:bg-surface-container-high transition-all shadow-ambient disabled:bg-surface-dim disabled:text-on-surface-variant/40 disabled:shadow-none"
            >
              <span className="material-symbols-outlined text-[18px]">chevron_left</span>
            </button>
            <button
              onClick={() => setPage((p) => p + 1)}
              disabled={!hasNext}
              className="p-2 bg-surface-container-lowest rounded-lg hover:bg-surface-container-high transition-all shadow-ambient disabled:bg-surface-dim disabled:text-on-surface-variant/40 disabled:shadow-none"
            >
              <span className="material-symbols-outlined text-[18px]">chevron_right</span>
            </button>
          </div>
        </div>
      </div>
      </>
      )}

      {/* Modals */}
      <CategorySheet key="add-cat" open={addCategoryOpen} onOpenChange={setAddCategoryOpen} />
      <CategorySheet
        key={editCategory?.id ?? "edit-cat"}
        open={!!editCategory}
        onOpenChange={(v) => { if (!v) setEditCategory(null); }}
        category={editCategory}
        readOnly={!canUpdateCategory}
      />
      <CategoryGroupSheet key="add-group" open={addGroupOpen} onOpenChange={setAddGroupOpen} />
      <CategoryGroupSheet
        key={editGroup?.id ?? "edit-group"}
        open={!!editGroup}
        onOpenChange={(v) => { if (!v) setEditGroup(null); }}
        group={editGroup}
        readOnly={!canUpdateCategory}
      />
    </div>
  );
}
