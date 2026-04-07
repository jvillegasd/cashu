"use client";

import { useMemo } from "react";
import { useAuth } from "@/providers/auth-provider";

/**
 * Permission helper hook backed by the user object loaded from /auth/me.
 *
 * This is a UX layer only — the backend enforces RBAC on every endpoint via
 * RBACAuthorizer. Hiding write controls just avoids 403 toasts for read-only
 * users.
 */
export function usePermissions() {
  const { user } = useAuth();

  return useMemo(() => {
    const permissions = new Set(user?.permissions ?? []);
    const has = (name: string) => permissions.has(name);

    return {
      has,
      // Account
      canCreateAccount: has("create_account"),
      canUpdateAccount: has("update_account"),
      canDeleteAccount: has("delete_account"),
      // Category
      canCreateCategory: has("create_category"),
      canUpdateCategory: has("update_category"),
      canDeleteCategory: has("delete_category"),
      // Transaction
      canCreateTransaction: has("create_transaction"),
      canUpdateTransaction: has("update_transaction"),
      canDeleteTransaction: has("delete_transaction"),
      canExportTransaction: has("export_transaction"),
      canImportTransaction: has("import_transaction"),
      // Budget
      canCreateBudget: has("create_budget"),
      canUpdateBudget: has("update_budget"),
      canDeleteBudget: has("delete_budget"),
      // Recurrent
      canCreateRecurrent: has("create_recurrent"),
      canUpdateRecurrent: has("update_recurrent"),
      canDeleteRecurrent: has("delete_recurrent"),
    };
  }, [user]);
}
