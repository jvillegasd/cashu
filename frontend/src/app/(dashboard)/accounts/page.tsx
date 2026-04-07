"use client";

import { useState, useMemo, Fragment } from "react";
import { useTranslation } from "react-i18next";
import { formatDistanceToNow } from "date-fns";
import { es } from "date-fns/locale";
import { PageHeader } from "@/components/layout/page-header";
import { AccountSheet } from "@/components/accounts/account-sheet";
import { DeleteAccountDialog } from "@/components/accounts/delete-account-dialog";
import { useAccountGroups } from "@/hooks/use-accounts";
import { usePermissions } from "@/hooks/use-permissions";
import { TableSkeleton, QueryError } from "@/components/shared/page-skeleton";
import { EmptyState } from "@/components/shared/empty-state";
import { formatCurrency } from "@/lib/currency";
import type { Account } from "@/types";

export default function AccountsPage() {
  const { t, i18n } = useTranslation();
  const { data: accountGroups = [], isLoading, isError, refetch } = useAccountGroups();
  const { canCreateAccount, canUpdateAccount, canDeleteAccount } = usePermissions();

  const [addOpen, setAddOpen] = useState(false);
  const [editAccount, setEditAccount] = useState<Account | null>(null);
  const [deleteAccount, setDeleteAccount] = useState<Account | null>(null);
  const allGroupLabels = useMemo(
    () => new Set(accountGroups.map((g) => g.label)),
    [accountGroups]
  );
  const [expandedGroups, setExpandedGroups] = useState<Set<string> | null>(null);
  const effectiveExpanded = expandedGroups ?? allGroupLabels;

  const toggleGroup = (label: string) => {
    const current = effectiveExpanded;
    const next = new Set(current);
    if (next.has(label)) next.delete(label);
    else next.add(label);
    setExpandedGroups(next);
  };

  const totalAccounts = accountGroups.reduce((sum, g) => sum + g.accounts.length, 0);
  const netWorth = accountGroups.reduce(
    (sum, group) => sum + group.accounts.reduce((s, a) => s + a.balance, 0),
    0
  );

  return (
    <div className="max-w-[1200px] mx-auto">
      <PageHeader
        title={t("accounts.title")}
        subtitle={t("accounts.subtitle")}
      />
      {canCreateAccount && (
        <div className="mb-6">
          <button
            onClick={() => setAddOpen(true)}
            className="flex items-center gap-2 px-5 py-2.5 bg-primary-container text-on-primary rounded-lg text-xs font-bold uppercase tracking-wider shadow-ambient hover:opacity-95 active:scale-[0.98] transition-all"
          >
            <span className="material-symbols-outlined text-sm">add</span>
            {t("accounts.addAccount")}
          </button>
        </div>
      )}

      {isLoading ? (
        <TableSkeleton rows={6} />
      ) : isError ? (
        <QueryError message="Failed to load accounts." onRetry={() => refetch()} />
      ) : accountGroups.length === 0 ? (
        <EmptyState
          icon="account_balance_wallet"
          title={t("accounts.emptyTitle")}
          description={t("accounts.emptyDescription")}
          action={
            canCreateAccount
              ? { label: t("accounts.addAccount"), onClick: () => setAddOpen(true) }
              : undefined
          }
        />
      ) : (
      <div className="grid grid-cols-12 gap-8 items-start">
        {/* Main table */}
        <div className="col-span-12 lg:col-span-8">
          <div className="bg-surface-container-lowest rounded-xl shadow-ambient overflow-hidden">
            <table className="w-full text-left border-separate border-spacing-y-0 table-fixed tabular-nums">
              <thead className="text-on-surface-variant text-xs font-semibold uppercase tracking-widest bg-surface-container-low/30">
                <tr>
                  <th className="py-4 pl-6 w-[30%]">{t("accounts.tableHeaders.accountName")}</th>
                  <th className="py-4 w-[22%] text-right pr-6">{t("accounts.tableHeaders.balance")}</th>
                  <th className="py-4 w-[24%] pl-4">{t("accounts.tableHeaders.lastUpdated")}</th>
                  <th className="py-4 pr-6 w-[24%] text-center">{t("accounts.tableHeaders.status")}</th>
                </tr>
              </thead>
              <tbody className="text-sm">
                {accountGroups.map((group) => {
                  const isExpanded = effectiveExpanded.has(group.label);

                  return (
                    <Fragment key={group.label}>
                      {/* Group Header */}
                      <tr
                        onClick={() => toggleGroup(group.label)}
                        className="bg-surface-container-low/50 cursor-pointer hover:bg-surface-container-low transition-colors"
                      >
                        <td className="px-6 py-3" colSpan={3}>
                          <div className="flex items-center gap-3">
                            <span
                              className="material-symbols-outlined text-on-surface-variant transition-transform duration-200"
                              style={{ transform: isExpanded ? "rotate(0deg)" : "rotate(-90deg)" }}
                            >
                              expand_more
                            </span>
                            <span className="font-bold text-sm uppercase tracking-wider text-on-surface">
                              {group.label}
                            </span>
                            <span className="px-2 py-0.5 bg-surface-container-high rounded-full text-[10px] text-on-surface-variant font-bold">
                              {group.accounts.length} {t("accounts.items")}
                            </span>
                          </div>
                        </td>
                        <td colSpan={2} />
                      </tr>
                      {/* Account Rows */}
                      {isExpanded && group.accounts.map((account) => (
                        <tr
                          key={account.id}
                          onClick={() => setEditAccount(account)}
                          className="hover:bg-surface-container-high/30 transition-all cursor-pointer group"
                        >
                          <td className="py-5 pl-14 font-semibold text-on-surface">
                            <div className="flex items-center gap-2">
                              {account.name}
                              {account.isDefault && (
                                <span
                                  className="material-symbols-outlined text-tertiary-fixed"
                                  style={{ fontSize: "14px", fontVariationSettings: "'FILL' 1" }}
                                >
                                  star
                                </span>
                              )}
                            </div>
                          </td>
                          <td className={`py-5 text-right pr-6 font-bold ${account.balance < 0 ? "text-error" : ""}`}>
                            {formatCurrency(account.balance)}
                          </td>
                          <td className="py-5 text-on-surface-variant pl-4">
                            {account.closedAt
                              ? t("accounts.closedOn", { date: new Date(account.closedAt).toLocaleDateString(i18n.language, { month: "short", day: "numeric", year: "numeric" }) })
                              : formatDistanceToNow(new Date(account.lastUpdated), {
                                  addSuffix: true,
                                  locale: i18n.language === "es" ? es : undefined,
                                })}
                          </td>
                          <td className="py-5 pr-6">
                            <div className="flex items-center">
                              <div className="flex-1 flex justify-center">
                                <span
                                  className="material-symbols-outlined"
                                  style={{
                                    fontVariationSettings: "'FILL' 1",
                                    color: account.status === "active" ? "#4edea3" : "#c6c6cd",
                                  }}
                                >
                                  {account.status === "active" ? "check_circle" : "cancel"}
                                </span>
                              </div>
                              {totalAccounts > 1 && canDeleteAccount && (
                                <button
                                  onClick={(e) => { e.stopPropagation(); setDeleteAccount(account); }}
                                  className="p-1.5 rounded-lg text-on-surface-variant opacity-0 group-hover:opacity-100 hover:bg-error-container/30 hover:text-error transition-all shrink-0"
                                >
                                  <span className="material-symbols-outlined text-[18px]">delete</span>
                                </button>
                              )}
                            </div>
                          </td>
                        </tr>
                      ))}
                    </Fragment>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        {/* Sidebar */}
        <div className="col-span-12 lg:col-span-4">
          <div className="bg-surface-container-lowest rounded-xl shadow-ambient flex flex-col overflow-hidden sticky top-24">
            {/* Net Worth (dark section) */}
            <div className="bg-primary-container p-6 text-on-primary relative overflow-hidden">
              <div className="relative z-10">
                <span className="text-[10px] font-bold text-on-primary/50 uppercase tracking-widest">
                  {t("accounts.estNetWorth")}
                </span>
                <h2 className="text-2xl font-bold tracking-tighter mt-1">
                  {formatCurrency(netWorth)}
                </h2>
                <div className="mt-4 flex items-center gap-2">
                  <div className="bg-[#059669]/20 text-[#34d399] px-2 py-1 text-[10px] font-bold flex items-center gap-1 rounded">
                    <span className="material-symbols-outlined text-xs">trending_up</span>
                    2.4%
                  </div>
                  <span className="text-[10px] text-on-primary/50">{t("accounts.thisMonth")}</span>
                </div>
              </div>
              <div className="absolute -bottom-6 -right-6 w-24 h-24 bg-on-primary/5 rounded-full blur-2xl" />
            </div>
            {/* Breakdown (white section) */}
            <div className="p-6">
              <h3 className="text-[10px] font-bold uppercase tracking-widest text-on-surface-variant mb-6">
                {t("accounts.breakdown")}
              </h3>
              <div className="space-y-4">
                {accountGroups.map((group) => {
                  const total = group.accounts.reduce((s, a) => s + a.balance, 0);
                  const percent = netWorth !== 0 ? Math.abs(Math.round((total / netWorth) * 100)) : 0;
                  const isNegative = total < 0;
                  return (
                    <div key={group.label} className="space-y-2">
                      <div className="flex justify-between items-center">
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-semibold text-on-surface">{group.label}</span>
                          <span className="text-[10px] text-on-surface-variant">{percent}%</span>
                        </div>
                        <span className={`text-sm font-bold tabular-nums ${isNegative ? "text-error" : ""}`}>
                          {formatCurrency(total)}
                        </span>
                      </div>
                      <div className="h-1.5 w-full bg-surface-container-low rounded-full overflow-hidden">
                        <div
                          className={`h-full rounded-full transition-all ${isNegative ? "bg-error/60" : "bg-primary-container"}`}
                          style={{ width: `${Math.min(percent, 100)}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      </div>
      )}

      {/* Modals */}
      <AccountSheet key="add" open={addOpen} onOpenChange={setAddOpen} />
      <AccountSheet
        key={editAccount?.id ?? "edit"}
        open={!!editAccount}
        onOpenChange={(v) => { if (!v) setEditAccount(null); }}
        account={editAccount}
        readOnly={!canUpdateAccount}
      />
      <DeleteAccountDialog open={!!deleteAccount} onOpenChange={(v) => { if (!v) setDeleteAccount(null); }} account={deleteAccount} />
    </div>
  );
}
