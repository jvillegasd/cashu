"use client";

import { useTranslation } from "react-i18next";
import { PageHeader } from "@/components/layout/page-header";
import { RolesManager } from "@/components/admin/roles/roles-list";

export default function AdminRolesPage() {
  const { t } = useTranslation();

  return (
    <div>
      <PageHeader
        title={t("admin.roles.title")}
        subtitle={t("admin.roles.subtitle")}
      />
      <RolesManager />
    </div>
  );
}
