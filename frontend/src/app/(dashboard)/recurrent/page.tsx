"use client";

import { useState, Fragment } from "react";
import { recurrentTransactions } from "@/lib/mock-data";
import { formatCurrency } from "@/lib/currency";
import { cn } from "@/lib/utils";
import { RecurrentItemSheet } from "@/components/recurrent/recurrent-item-sheet";
import { RecurrentFilterSheet } from "@/components/recurrent/recurrent-filter-sheet";
import type { RecurrentTransaction } from "@/types";

const PAGE_SIZE_OPTIONS = [10, 20, 50];

export default function RecurrentPage() {
  const [expandedGroups, setExpandedGroups] = useState<Set<string>>(
    new Set(Object.keys(
      recurrentTransactions.reduce((acc, tx) => { acc[tx.categoryGroup] = true; return acc; }, {} as Record<string, boolean>)
    ))
  );
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [addOpen, setAddOpen] = useState(false);
  const [filterOpen, setFilterOpen] = useState(false);
  const [editItem, setEditItem] = useState<RecurrentTransaction | null>(null);

  const toggleGroup = (name: string) => {
    setExpandedGroups((prev) => {
      const next = new Set(prev);
      if (next.has(name)) next.delete(name);
      else next.add(name);
      return next;
    });
  };

  // Pagination
  const total = recurrentTransactions.length;
  const totalPages = Math.ceil(total / pageSize);
  const start = (page - 1) * pageSize;
  const end = Math.min(start + pageSize, total);
  const visible = recurrentTransactions.slice(start, end);
  const hasPrev = page > 1;
  const hasNext = page < totalPages;

  // Group visible transactions
  const grouped = visible.reduce(
    (acc, tx) => {
      if (!acc[tx.categoryGroup]) acc[tx.categoryGroup] = [];
      acc[tx.categoryGroup].push(tx);
      return acc;
    },
    {} as Record<string, typeof recurrentTransactions>
  );

  const monthlyBurn = recurrentTransactions.reduce((s, t) => s + t.amount, 0);

  function handlePageSizeChange(newSize: number) {
    setPageSize(newSize);
    setPage(1);
  }

  return (
    <div className="max-w-7xl mx-auto">
      {/* Header & Summary */}
      <div className="flex flex-col md:flex-row justify-between items-end mb-12 gap-8">
        <div>
          <span className="text-on-surface-variant font-medium tracking-widest uppercase text-xs">
            Automated Finances
          </span>
          <h1 className="text-5xl font-bold tracking-tight mt-2 mb-4">Recurrent</h1>
          <p className="text-on-surface-variant max-w-md">
            Manage your subscriptions and recurring commitments in one view.
          </p>
        </div>
        <div className="w-full md:w-auto">
          <div className="bg-surface-container-lowest p-6 rounded-xl shadow-ambient min-w-[200px] relative overflow-hidden">
            <div className="absolute -top-4 -right-4 w-20 h-20 bg-error/5 rounded-full blur-2xl" />
            <div className="relative">
              <div className="flex items-center gap-2 mb-3">
                <div className="w-8 h-8 rounded-lg bg-error-container flex items-center justify-center">
                  <span className="material-symbols-outlined text-on-error-container text-base">local_fire_department</span>
                </div>
                <span className="text-xs font-bold uppercase tracking-widest text-on-surface-variant">Monthly Burn</span>
              </div>
              <span className="text-3xl font-black tracking-tight text-error">
                -{formatCurrency(monthlyBurn)}
              </span>
              <div className="mt-3 flex items-center gap-1.5">
                <div className="bg-error/10 text-error px-2 py-0.5 text-[10px] font-bold flex items-center gap-1 rounded">
                  <span className="material-symbols-outlined text-[12px]">trending_up</span>
                  3.2%
                </div>
                <span className="text-[10px] text-on-surface-variant">vs last month</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Actions */}
      <div className="flex flex-wrap items-center gap-4 mb-6 justify-end">
        <button
          onClick={() => setFilterOpen(true)}
          className="flex items-center gap-2 px-4 py-2 text-on-surface-variant bg-surface-container-lowest rounded-lg text-sm font-medium hover:bg-surface-container-high transition-colors shadow-ambient"
        >
          <span className="material-symbols-outlined text-sm">filter_list</span>
          Filter
        </button>
        <button
          onClick={() => setAddOpen(true)}
          className="flex items-center gap-2 px-5 py-2 bg-primary-container text-on-primary rounded-lg text-sm font-semibold shadow-ambient hover:opacity-90 transition-opacity"
        >
          <span className="material-symbols-outlined text-sm">add</span>
          New Item
        </button>
      </div>

      {/* Table */}
      <div className="bg-surface-container-lowest rounded-xl shadow-ambient overflow-hidden">
        <table className="w-full text-left border-separate border-spacing-y-0 table-fixed">
          <thead>
            <tr className="border-b border-outline-variant/10 text-on-surface-variant text-xs font-semibold uppercase tracking-widest bg-surface-container-low/30">
              <th className="px-6 py-4 w-[22%]">Merchant</th>
              <th className="px-6 py-4 w-[18%]">Description</th>
              <th className="px-6 py-4 w-[14%]">Repeats</th>
              <th className="px-6 py-4 w-[18%]">Next Billing Date</th>
              <th className="px-6 py-4 w-[16%]">Amount</th>
              <th className="px-6 py-4 w-[12%]">Paid</th>
            </tr>
          </thead>
          <tbody className="text-sm">
            {Object.entries(grouped).map(([groupName, items]) => {
              const groupTotal = items.reduce((s, t) => s + t.amount, 0);
              const isExpanded = expandedGroups.has(groupName);

              return (
                <Fragment key={groupName}>
                  {/* Group Header */}
                  <tr
                    onClick={() => toggleGroup(groupName)}
                    className="bg-surface-container-low/50 cursor-pointer hover:bg-surface-container-low transition-colors"
                  >
                    <td className="px-6 py-3" colSpan={4}>
                      <div className="flex items-center gap-3">
                        <span
                          className="material-symbols-outlined text-on-surface-variant transition-transform duration-200"
                          style={{ transform: isExpanded ? "rotate(0deg)" : "rotate(-90deg)" }}
                        >
                          expand_more
                        </span>
                        <span className="font-bold text-sm uppercase tracking-wider text-on-surface">
                          {groupName}
                        </span>
                        <span className="px-2 py-0.5 bg-surface-container-high rounded-full text-[10px] text-on-surface-variant font-bold">
                          {items.length} ITEMS
                        </span>
                      </div>
                    </td>
                    <td className="px-6 py-3 font-bold text-sm text-on-surface-variant text-right" colSpan={2}>
                      -{formatCurrency(groupTotal)} Total
                    </td>
                  </tr>
                  {/* Group Items */}
                  {isExpanded && items.map((tx) => (
                    <tr
                      key={tx.id}
                      onClick={() => setEditItem(tx)}
                      className="hover:bg-surface-container-high/30 transition-colors cursor-pointer"
                    >
                      <td className="px-6 py-5 font-semibold text-on-surface pl-14">
                        {tx.merchant}
                      </td>
                      <td className="px-6 py-5 text-on-surface-variant">
                        {tx.category}
                      </td>
                      <td className="px-6 py-5">
                        <span className="px-2 py-1 bg-surface-container text-on-surface-variant text-[11px] font-bold rounded uppercase">
                          {tx.cadence}
                        </span>
                      </td>
                      <td className="px-6 py-5 text-on-surface-variant">
                        {tx.nextBillingDate}
                      </td>
                      <td className="px-6 py-5 font-semibold">
                        <div className="flex items-center gap-1 text-on-surface">
                          - {formatCurrency(tx.amount)}
                          <span className="material-symbols-outlined text-sm text-outline">
                            arrow_forward
                          </span>
                        </div>
                      </td>
                      <td className="px-6 py-5">
                        <span
                          className="material-symbols-outlined"
                          style={{ fontVariationSettings: "'FILL' 1", color: tx.status === "active" ? "#4edea3" : "#c6c6cd" }}
                        >
                          {tx.status === "active" ? "check_circle" : "radio_button_unchecked"}
                        </span>
                      </td>
                    </tr>
                  ))}
                </Fragment>
              );
            })}
          </tbody>
        </table>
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
              {PAGE_SIZE_OPTIONS.map((size) => (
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

      {/* Modals */}
      <RecurrentItemSheet open={addOpen} onOpenChange={setAddOpen} />
      <RecurrentItemSheet open={!!editItem} onOpenChange={(v) => { if (!v) setEditItem(null); }} item={editItem} />
      <RecurrentFilterSheet open={filterOpen} onOpenChange={setFilterOpen} />
    </div>
  );
}
