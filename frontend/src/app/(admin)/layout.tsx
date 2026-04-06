import { redirect } from "next/navigation";
import { getUser } from "@/lib/session";
import { AuthProvider } from "@/providers/auth-provider";
import { UserSettingsProvider } from "@/providers/user-settings-provider";
import { AdminNav } from "@/components/admin/admin-nav";

export default async function AdminLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const user = await getUser();

  if (!user || user.role.name !== "admin") {
    redirect("/dashboard");
  }

  return (
    <AuthProvider initialUser={user}>
      <UserSettingsProvider>
        <AdminNav />
        <main className="flex-1 p-4 md:p-8">{children}</main>
      </UserSettingsProvider>
    </AuthProvider>
  );
}
