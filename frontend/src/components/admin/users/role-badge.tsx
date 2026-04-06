import { cn } from "@/lib/utils";

const ROLE_STYLES: Record<string, string> = {
  admin: "bg-primary-container/20 text-primary dark:bg-primary/20 dark:text-tertiary-fixed",
  tenant_owner: "bg-tertiary-fixed/10 text-on-tertiary-fixed-variant",
  user: "bg-surface-container-high text-on-surface-variant",
};

interface RoleBadgeProps {
  roleName: string | null | undefined;
  detailedName?: string | null;
}

export function RoleBadge({ roleName, detailedName }: RoleBadgeProps) {
  const style = ROLE_STYLES[roleName ?? ""] ?? ROLE_STYLES.user;
  const label = detailedName ?? roleName ?? "—";

  return (
    <span
      className={cn(
        "text-[10px] font-bold px-2 py-0.5 rounded uppercase tracking-wider",
        style
      )}
    >
      {label}
    </span>
  );
}
