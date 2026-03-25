import { TopNav } from "@/components/layout/top-nav";
import { EmailVerificationBanner } from "@/components/shared/email-verification-banner";
import { AuthProvider } from "@/providers/auth-provider";
import { getUser } from "@/lib/session";

export default async function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const user = await getUser();

  return (
    <AuthProvider initialUser={user}>
      <TopNav />
      <EmailVerificationBanner />
      <main className="flex-1 p-4 md:p-8">{children}</main>
    </AuthProvider>
  );
}
