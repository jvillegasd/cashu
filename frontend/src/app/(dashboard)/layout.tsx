import { TopNav } from "@/components/layout/top-nav";
import { EmailVerificationBanner } from "@/components/shared/email-verification-banner";

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <>
      <TopNav />
      <EmailVerificationBanner />
      <main className="flex-1 p-8">{children}</main>
    </>
  );
}
