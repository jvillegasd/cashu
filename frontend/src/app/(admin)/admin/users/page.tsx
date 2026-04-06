"use client";

import { useTranslation } from "react-i18next";
import { PageHeader } from "@/components/layout/page-header";
import { UsersTable } from "@/components/admin/users/users-table";

export default function AdminUsersPage() {
  const { t } = useTranslation();

  return (
    <div>
      <PageHeader
        title={t("admin.users.title")}
        subtitle={t("admin.users.subtitle")}
      />
      <UsersTable />
    </div>
  );
}
