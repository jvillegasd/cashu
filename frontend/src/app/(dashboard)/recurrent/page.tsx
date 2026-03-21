"use client";

import { useState, Fragment } from "react";
import { PageHeader } from "@/components/layout/page-header";
import { recurrentTransactions } from "@/lib/mock-data";
import { formatCurrency } from "@/lib/currency";

export default function RecurrentPage() {
  const [expandedGroups, setExpandedGroups] = useState<Set<string>>(
    new Set(Object.keys(
      recurrentTransactions.reduce((acc, tx) => { acc[tx.categoryGroup] = true; return acc; }, {} as Record<string, boolean>)
    ))
  );

  const toggleGroup = (name: string) => {
    setExpandedGroups((prev) => {
      const next = new Set(prev);
      if (next.has(name)) next.delete(name);
      else next.add(name);
      return next;
    });
  };

  const grouped = recurrentTransactions.reduce(
    (acc, tx) => {
      if (!acc[tx.categoryGroup]) acc[tx.categoryGroup] = [];
      acc[tx.categoryGroup].push(tx);
      return acc;
    },
    {} as Record<string, typeof recurrentTransactions>
  );

  const monthlyBurn = recurrentTransactions.reduce((s, t) => s + t.amount, 0);
  const activePlans = recurrentTransactions.filter((t) => t.status === "active").length;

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
        <div className="grid grid-cols-2 gap-4 w-full md:w-auto">
          <div className="bg-surface-container-lowest p-6 rounded-xl shadow-ambient min-w-[180px]">
            <span className="text-sm text-on-surface-variant block mb-1">Monthly Burn</span>
            <span className="text-2xl font-bold text-error">
              -{formatCurrency(monthlyBurn)}
            </span>
          </div>
          <div className="bg-primary p-6 rounded-xl shadow-ambient min-w-[180px] text-on-primary">
            <span className="text-sm text-on-primary/70 block mb-1">Active Plans</span>
            <span className="text-2xl font-bold">{activePlans}</span>
          </div>
        </div>
      </div>

      {/* Actions */}
      <div className="flex flex-wrap items-center gap-4 mb-6 justify-end">
        <button className="flex items-center gap-2 px-4 py-2 text-on-surface-variant bg-surface-container-lowest rounded-lg text-sm font-medium hover:bg-surface-container-high transition-colors shadow-ambient">
          <span className="material-symbols-outlined text-sm">filter_list</span>
          Filter
        </button>
        <button className="flex items-center gap-2 px-5 py-2 bg-primary-container text-on-primary rounded-lg text-sm font-semibold shadow-ambient hover:opacity-90 transition-opacity">
          <span className="material-symbols-outlined text-sm">add</span>
          New Subscription
        </button>
      </div>

      {/* Table */}
      <div className="bg-surface-container-lowest rounded-xl shadow-ambient overflow-hidden">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="border-b border-outline-variant/10 bg-surface-container-low/30">
              <th className="px-6 py-4 text-xs font-bold text-on-surface-variant uppercase tracking-widest">Merchant</th>
              <th className="px-6 py-4 text-xs font-bold text-on-surface-variant uppercase tracking-widest">Description</th>
              <th className="px-6 py-4 text-xs font-bold text-on-surface-variant uppercase tracking-widest">Repeats</th>
              <th className="px-6 py-4 text-xs font-bold text-on-surface-variant uppercase tracking-widest">Next Billing Date</th>
              <th className="px-6 py-4 text-xs font-bold text-on-surface-variant uppercase tracking-widest">Amount</th>
              <th className="px-6 py-4 text-xs font-bold text-on-surface-variant uppercase tracking-widest">Paid</th>
            </tr>
          </thead>
          <tbody>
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
                      className="hover:bg-surface-container-high/30 transition-colors cursor-pointer"
                    >
                      <td className="px-6 py-5 font-semibold text-on-surface pl-14">
                        {tx.merchant}
                      </td>
                      <td className="px-6 py-5 text-on-surface-variant text-sm">
                        {tx.category}
                      </td>
                      <td className="px-6 py-5">
                        <span className="px-2 py-1 bg-surface-container text-on-surface-variant text-[11px] font-bold rounded uppercase">
                          {tx.cadence}
                        </span>
                      </td>
                      <td className="px-6 py-5 text-sm text-on-surface-variant">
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
      <div className="mt-6 flex items-center justify-between text-sm text-on-surface-variant">
        <span className="text-xs font-medium">
          Showing 1-{recurrentTransactions.length} of {recurrentTransactions.length} recurrent transactions
        </span>
        <div className="flex gap-2">
          <button className="p-2 bg-surface-container-lowest rounded-lg shadow-ambient disabled:bg-surface-dim disabled:shadow-none transition-all" disabled>
            <span className="material-symbols-outlined text-[18px]">chevron_left</span>
          </button>
          <button className="p-2 bg-surface-container-lowest rounded-lg shadow-ambient disabled:bg-surface-dim disabled:shadow-none transition-all" disabled>
            <span className="material-symbols-outlined text-[18px]">chevron_right</span>
          </button>
        </div>
      </div>
    </div>
  );
}
