"use client";

import { useState } from "react";
import { PageHeader } from "@/components/layout/page-header";
import { categoryGroups } from "@/lib/mock-data";

export default function CategoriesPage() {
  const [expandedGroups, setExpandedGroups] = useState<Set<number>>(
    new Set(categoryGroups.map((g) => g.id))
  );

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
        actions={
          <button className="bg-primary text-on-primary px-4 py-2 rounded text-xs font-bold uppercase tracking-widest hover:opacity-95 transition-all">
            <span className="material-symbols-outlined text-sm mr-1 align-middle">
              add
            </span>
            Add Category
          </button>
        }
      />
      <div className="bg-surface-container-lowest shadow-ambient rounded overflow-hidden">
        {/* Table header */}
        <div className="grid grid-cols-12 gap-4 px-6 py-3 text-[10px] font-black uppercase tracking-widest text-on-surface-variant border-b border-outline-variant/15">
          <div className="col-span-4">Name</div>
          <div className="col-span-5">Description</div>
          <div className="col-span-3 text-center">Treat as Income</div>
        </div>
        {/* Groups and categories */}
        {categoryGroups.map((group) => (
          <div key={group.id}>
            {/* Group row */}
            <div
              onClick={() => toggleGroup(group.id)}
              className="grid grid-cols-12 gap-4 px-6 py-4 items-center bg-surface-container-low cursor-pointer hover:bg-surface-container transition-colors"
            >
              <div className="col-span-4 flex items-center gap-2">
                <span className="material-symbols-outlined text-on-surface-variant text-sm">
                  {expandedGroups.has(group.id)
                    ? "expand_more"
                    : "chevron_right"}
                </span>
                <span className="text-sm font-bold">{group.name}</span>
              </div>
              <div className="col-span-5 text-sm text-on-surface-variant">
                {group.description}
              </div>
              <div className="col-span-3 text-center">
                {group.treatAsIncome && (
                  <span className="text-xs font-semibold px-2 py-1 rounded bg-tertiary-fixed/20 text-on-tertiary-fixed-variant">
                    Income
                  </span>
                )}
              </div>
            </div>
            {/* Child categories */}
            {expandedGroups.has(group.id) &&
              group.categories.map((cat) => (
                <div
                  key={cat.id}
                  className="grid grid-cols-12 gap-4 px-6 py-3 items-center pl-14 hover:bg-surface-container-high rounded-xl cursor-pointer transition-colors"
                >
                  <div className="col-span-4 text-sm font-medium">
                    {cat.name}
                  </div>
                  <div className="col-span-5 text-sm text-on-surface-variant">
                    {cat.description}
                  </div>
                  <div className="col-span-3 text-center">
                    {cat.treatAsIncome && (
                      <span className="text-xs font-semibold px-2 py-1 rounded bg-tertiary-fixed/20 text-on-tertiary-fixed-variant">
                        Income
                      </span>
                    )}
                  </div>
                </div>
              ))}
          </div>
        ))}
      </div>
    </div>
  );
}
