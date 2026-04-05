import Link from "next/link";
import { CashuLogo } from "@/components/shared/cashu-logo";

export const metadata = {
  title: "Terms of Service - Cashu",
  description: "Terms and conditions for using the Cashu budget tracking service.",
};

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="space-y-3">
      <h2 className="text-lg font-semibold text-on-surface">{title}</h2>
      {children}
    </section>
  );
}

function P({ children }: { children: React.ReactNode }) {
  return <p className="text-sm text-on-surface-variant leading-relaxed">{children}</p>;
}

function List({ items }: { items: string[] }) {
  return (
    <ul className="list-disc list-inside space-y-1 text-sm text-on-surface-variant leading-relaxed">
      {items.map((item) => (
        <li key={item}>{item}</li>
      ))}
    </ul>
  );
}

export default function TermsOfServicePage() {
  return (
    <div className="min-h-screen bg-surface">
      {/* Header */}
      <header className="px-6 md:px-12 py-6">
        <div className="max-w-3xl mx-auto">
          <Link href="/" className="flex items-center gap-2 text-sm text-on-surface-variant hover:text-on-surface transition-colors w-fit">
            <span className="material-symbols-outlined text-base">arrow_back</span>
            Back to home
          </Link>
        </div>
      </header>

      {/* Content */}
      <main className="px-6 md:px-12 pb-16">
        <div className="max-w-3xl mx-auto space-y-10">
          {/* Title */}
          <div className="space-y-3">
            <div className="flex items-center gap-3">
              <CashuLogo size={32} />
              <h1 className="text-3xl font-extrabold tracking-tighter text-on-surface">Terms of Service</h1>
            </div>
            <p className="text-sm text-on-surface-variant">
              Effective date: April 5, 2026 &middot; Version 1.0
            </p>
          </div>

          {/* Acceptance */}
          <Section title="1. Acceptance of Terms">
            <P>
              By creating an account or using Cashu, you agree to be bound by these Terms of Service
              (&quot;Terms&quot;). If you do not agree to these Terms, do not use the service.
              These Terms apply to all users of the Cashu application.
            </P>
          </Section>

          {/* Service Description */}
          <Section title="2. Service Description">
            <P>
              Cashu is a personal budget and expense tracking application that allows you to:
            </P>
            <List items={[
              "Track financial accounts, transactions, and balances",
              "Create and manage monthly budgets by category",
              "Monitor recurring payments and subscriptions",
              "Import transactions from CSV files",
              "Export your financial data",
              "Organize finances with categories and groups",
              "Receive in-app notifications about your finances",
            ]} />
            <P>
              Cashu is a self-tracking tool. We do not connect to your bank, process payments,
              or provide financial services of any kind.
            </P>
          </Section>

          {/* Account Responsibilities */}
          <Section title="3. Account Responsibilities">
            <P>When you create an account, you agree to:</P>
            <List items={[
              "Provide accurate and complete information during registration",
              "Keep your password secure and confidential",
              "Not share your account credentials with others",
              "Notify us immediately if you suspect unauthorized access to your account",
              "Be responsible for all activity that occurs under your account",
            ]} />
            <P>
              Your password must be at least 8 characters and include an uppercase letter,
              a lowercase letter, a digit, and a special character. You may have up to 5
              active sessions at a time.
            </P>
          </Section>

          {/* Acceptable Use */}
          <Section title="4. Acceptable Use">
            <P>You agree to use Cashu only for lawful purposes. You must not:</P>
            <List items={[
              "Use the service for any illegal or fraudulent activity",
              "Attempt to gain unauthorized access to other users' data or workspaces",
              "Use automated tools, bots, or scrapers to access the service",
              "Attempt to reverse-engineer, decompile, or disassemble the application",
              "Interfere with or disrupt the service, servers, or networks",
              "Upload malicious files or content through the CSV import feature",
              "Circumvent rate limiting or other security measures",
              "Create multiple accounts to abuse free-tier limits or circumvent restrictions",
            ]} />
          </Section>

          {/* Financial Disclaimer */}
          <Section title="5. Financial Disclaimer">
            <P>
              <strong className="text-on-surface">Cashu is not a financial advisor, bank, or financial institution.</strong>
            </P>
            <List items={[
              "The service is a personal bookkeeping tool. All data is entered manually by you.",
              "We do not provide financial advice, investment recommendations, or tax guidance.",
              "Budget calculations, projections, and summaries are based solely on the data you enter and may not reflect your actual financial situation.",
              "We do not verify the accuracy of any financial data you input.",
              "You should not rely solely on Cashu for financial decision-making. Consult qualified financial professionals for financial advice.",
              "We are not responsible for any financial decisions made based on information displayed in Cashu.",
            ]} />
          </Section>

          {/* Your Data */}
          <Section title="6. Your Data">
            <P>
              You retain full ownership of all financial data and content you enter into Cashu.
              We do not claim any intellectual property rights over your data.
            </P>
            <List items={[
              "You can export all your data at any time (Settings > Security > Export My Data)",
              "You can permanently delete your account and all data at any time (Settings > Security > Danger Zone)",
              "We do not sell, share, or monetize your personal or financial data",
              "Our data handling practices are described in detail in our Privacy Policy",
            ]} />
            <P>
              For full details on how we collect, use, and protect your data, please read our{" "}
              <Link href="/privacy" className="text-primary font-medium hover:underline">
                Privacy Policy
              </Link>.
            </P>
          </Section>

          {/* Multi-Tenant Workspaces */}
          <Section title="7. Workspaces">
            <P>
              When you create an account, a workspace is created for you. You may invite others
              to join your workspace. As the workspace owner, you are responsible for:
            </P>
            <List items={[
              "Managing access and permissions for workspace members",
              "The data entered by all members within your workspace",
              "Ensuring invited members agree to these Terms",
            ]} />
            <P>
              If you delete your account and are the sole member of a workspace, the workspace
              and all its data will also be permanently deleted.
            </P>
          </Section>

          {/* Intellectual Property */}
          <Section title="8. Intellectual Property">
            <P>
              The Cashu application, including its design, code, branding, and documentation, is the
              intellectual property of Cashu. You are granted a limited, non-exclusive, non-transferable
              license to use the service for personal budget tracking purposes.
            </P>
            <P>
              You may not copy, modify, distribute, or create derivative works of the application
              without prior written consent.
            </P>
          </Section>

          {/* Service Availability */}
          <Section title="9. Service Availability">
            <List items={[
              "We strive to keep Cashu available and reliable, but we do not guarantee uninterrupted service.",
              "The service may be temporarily unavailable for maintenance, updates, or due to circumstances beyond our control.",
              "We may modify, suspend, or discontinue features with reasonable notice when possible.",
              "We are not liable for any data loss resulting from service interruptions. We recommend exporting your data periodically.",
            ]} />
          </Section>

          {/* Termination */}
          <Section title="10. Termination">
            <h3 className="text-sm font-semibold text-on-surface mt-4">By You</h3>
            <P>
              You can delete your account at any time through Settings &gt; Security &gt; Danger Zone.
              Account deletion is permanent and irreversible. All your data will be hard-deleted
              from our database.
            </P>

            <h3 className="text-sm font-semibold text-on-surface mt-4">By Us</h3>
            <P>
              We may suspend or terminate your account if you violate these Terms, engage in abusive
              behavior, or use the service in a way that could harm other users or the platform.
              Where possible, we will provide notice before taking action.
            </P>
          </Section>

          {/* Limitation of Liability */}
          <Section title="11. Limitation of Liability">
            <P>
              To the maximum extent permitted by applicable law:
            </P>
            <List items={[
              "Cashu is provided \"as is\" and \"as available\" without warranties of any kind, express or implied.",
              "We do not warrant that the service will be error-free, secure, or available at all times.",
              "We are not liable for any indirect, incidental, special, consequential, or punitive damages arising from your use of the service.",
              "Our total liability to you for any claims arising from use of the service is limited to the amount you paid us in the 12 months preceding the claim (if applicable).",
              "Nothing in these Terms excludes liability that cannot be excluded under applicable law.",
            ]} />
          </Section>

          {/* Changes to Terms */}
          <Section title="12. Changes to These Terms">
            <P>
              We may update these Terms from time to time. When we make material changes, we will
              update the &quot;Effective date&quot; at the top of this page. Your continued use of
              Cashu after changes take effect constitutes acceptance of the updated Terms.
              If you disagree with the changes, you should stop using the service and delete your account.
            </P>
          </Section>

          {/* Governing Law */}
          <Section title="13. Governing Law">
            <P>
              These Terms are governed by and construed in accordance with the laws of the jurisdiction
              in which Cashu operates. Any disputes arising from these Terms or your use of the service
              will be subject to the exclusive jurisdiction of the courts in that jurisdiction.
            </P>
          </Section>

          {/* Contact */}
          <Section title="14. Contact">
            <P>
              If you have questions about these Terms of Service, please contact us at:
            </P>
            <P>
              Email: legal@cashu.app
            </P>
          </Section>
        </div>
      </main>
    </div>
  );
}
