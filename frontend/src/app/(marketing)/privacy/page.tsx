import Link from "next/link";
import { CashuLogo } from "@/components/shared/cashu-logo";

export const metadata = {
  title: "Privacy Policy - Cashu",
  description: "How Cashu collects, uses, and protects your personal data.",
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

export default function PrivacyPolicyPage() {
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
              <h1 className="text-3xl font-extrabold tracking-tighter text-on-surface">Privacy Policy</h1>
            </div>
            <p className="text-sm text-on-surface-variant">
              Effective date: April 5, 2026 &middot; Version 1.0
            </p>
          </div>

          {/* Introduction */}
          <Section title="1. Introduction">
            <P>
              Cashu (&quot;we&quot;, &quot;our&quot;, or &quot;us&quot;) is a personal budget and expense tracking
              application. We are committed to protecting your privacy and handling your personal data
              transparently. This Privacy Policy explains what information we collect, why we collect it,
              how we use and protect it, and what rights you have over your data.
            </P>
            <P>
              By creating an account, you acknowledge that you have read and understood this Privacy Policy.
            </P>
          </Section>

          {/* Data We Collect */}
          <Section title="2. Data We Collect">
            <P>We collect only the data necessary to provide our service. Here is exactly what we store:</P>

            <h3 className="text-sm font-semibold text-on-surface mt-4">Account Information</h3>
            <List items={[
              "Full name",
              "Email address",
              "Password (stored as a bcrypt hash — we never store or see your actual password)",
              "Consent timestamps (when you accepted this Privacy Policy and our Terms of Service)",
            ]} />

            <h3 className="text-sm font-semibold text-on-surface mt-4">Financial Data</h3>
            <List items={[
              "Financial accounts (name, type, balance, currency, status)",
              "Transactions (date, payee, amount, currency, category, notes)",
              "Budget allocations (monthly amounts per category)",
              "Recurring payments (merchant, amount, frequency, dates)",
              "Categories and category groups",
            ]} />

            <h3 className="text-sm font-semibold text-on-surface mt-4">Preferences</h3>
            <List items={[
              "Language preference (English or Spanish)",
              "Currency and locale settings",
              "Theme preference (light, dark, or system)",
              "Notification preferences (which alerts you want to receive)",
              "Budget display name and alert thresholds",
            ]} />

            <h3 className="text-sm font-semibold text-on-surface mt-4">Technical Data (Audit Logs)</h3>
            <P>
              For security and compliance, we log certain actions along with your IP address and
              browser user agent string. Actions logged include: login, logout, password changes,
              data exports, account deletion requests, settings updates, and role changes.
              These logs are used exclusively for security monitoring and compliance.
            </P>
          </Section>

          {/* Data We Do Not Collect */}
          <Section title="3. Data We Do NOT Collect">
            <List items={[
              "We do not use analytics or tracking tools (no Google Analytics, no Mixpanel, no Sentry)",
              "We do not collect location data or device fingerprints",
              "We do not display advertising or share data with advertisers",
              "We do not integrate with social media platforms",
              "We do not sell, rent, or trade your personal data to any third party",
            ]} />
          </Section>

          {/* How We Use Your Data */}
          <Section title="4. How We Use Your Data">
            <P>Your data is used exclusively to:</P>
            <List items={[
              "Provide the Cashu service — displaying your accounts, transactions, budgets, and reports",
              "Authenticate your identity and maintain your session securely",
              "Send transactional emails (welcome, email verification, password reset, workspace invitations)",
              "Deliver in-app notifications based on your preferences",
              "Maintain audit logs for security and regulatory compliance",
              "Improve service reliability and fix issues",
            ]} />
          </Section>

          {/* Cookies and Local Storage */}
          <Section title="5. Cookies and Local Storage">
            <P>We use a minimal number of cookies and browser storage, all essential for the service to function:</P>

            <h3 className="text-sm font-semibold text-on-surface mt-4">Cookies</h3>
            <div className="overflow-x-auto">
              <table className="w-full text-sm mt-2">
                <thead>
                  <tr className="text-left text-on-surface-variant text-xs font-semibold uppercase tracking-widest">
                    <th className="py-2 pr-4">Name</th>
                    <th className="py-2 pr-4">Purpose</th>
                    <th className="py-2 pr-4">Duration</th>
                    <th className="py-2">HttpOnly</th>
                  </tr>
                </thead>
                <tbody className="text-on-surface-variant">
                  <tr className="border-t border-outline-variant/10">
                    <td className="py-2 pr-4 font-mono text-xs">access_token</td>
                    <td className="py-2 pr-4">Authentication session</td>
                    <td className="py-2 pr-4">1 day</td>
                    <td className="py-2">Yes</td>
                  </tr>
                  <tr className="border-t border-outline-variant/10">
                    <td className="py-2 pr-4 font-mono text-xs">refresh_token</td>
                    <td className="py-2 pr-4">Session renewal</td>
                    <td className="py-2 pr-4">21 days</td>
                    <td className="py-2">Yes</td>
                  </tr>
                  <tr className="border-t border-outline-variant/10">
                    <td className="py-2 pr-4 font-mono text-xs">cashu-theme</td>
                    <td className="py-2 pr-4">Theme preference</td>
                    <td className="py-2 pr-4">1 year</td>
                    <td className="py-2">No</td>
                  </tr>
                </tbody>
              </table>
            </div>

            <h3 className="text-sm font-semibold text-on-surface mt-4">Local Storage</h3>
            <List items={[
              "cashu-language — Your language preference (English or Spanish)",
              "cashu-theme — Your theme preference (light, dark, or system)",
            ]} />
            <P>
              We do not use any tracking cookies, advertising cookies, or third-party analytics cookies.
            </P>
          </Section>

          {/* Third-Party Services */}
          <Section title="6. Third-Party Services">
            <P>We use a minimal number of third-party services:</P>
            <List items={[
              "Resend (resend.com) — Email delivery service. We share your email address and name only for sending transactional emails (verification, password reset, invitations). Resend does not use your data for marketing.",
              "Google Fonts — We load the Material Symbols icon font from Google's CDN. Google may receive your IP address as part of standard web font delivery. No personal data is shared.",
            ]} />
            <P>We do not use any other third-party services, integrations, or SDKs.</P>
          </Section>

          {/* Data Security */}
          <Section title="7. Data Security">
            <P>We take the security of your data seriously and implement the following measures:</P>
            <List items={[
              "Passwords are hashed using bcrypt with a unique salt — we never store plaintext passwords",
              "Authentication uses JWT tokens with short expiration (1 hour) and automatic rotation",
              "Cookies are HttpOnly and Secure (HTTPS-only in production) with SameSite protection",
              "All connections are encrypted with TLS/HTTPS in production, enforced via HSTS headers",
              "Rate limiting protects against brute-force attacks on login, registration, and sensitive endpoints",
              "Maximum 5 active sessions per user — older sessions are automatically expired",
              "Security headers (X-Frame-Options, X-Content-Type-Options, Referrer-Policy) protect against common web attacks",
              "Multi-tenant data isolation ensures your workspace data is never accessible to other users",
            ]} />
          </Section>

          {/* Data Retention */}
          <Section title="8. Data Retention">
            <List items={[
              "Account and financial data — Retained for as long as your account is active. Deleted permanently when you request account deletion.",
              "Notifications — Automatically removed after 90 days.",
              "Audit logs — Retained indefinitely for security and compliance purposes. When you delete your account, audit logs are anonymized (user reference is set to null) but the log entries remain.",
              "Refresh tokens — Automatically expire after 21 days of inactivity.",
            ]} />
          </Section>

          {/* Your Rights */}
          <Section title="9. Your Rights">
            <P>You have full control over your personal data:</P>

            <h3 className="text-sm font-semibold text-on-surface mt-4">Right to Access</h3>
            <P>You can view all your data within the application at any time.</P>

            <h3 className="text-sm font-semibold text-on-surface mt-4">Right to Data Portability</h3>
            <P>
              You can export all your data as a ZIP file from Settings &gt; Security &gt; Export My Data.
              The export includes your profile, accounts, categories, budgets, recurring payments,
              transactions, and notifications.
            </P>

            <h3 className="text-sm font-semibold text-on-surface mt-4">Right to Erasure</h3>
            <P>
              You can permanently delete your account and all associated data from
              Settings &gt; Security &gt; Danger Zone. This action requires your password for
              confirmation and is irreversible. All personal data is hard-deleted from our database.
              If you are the sole member of your workspace, the workspace is also deleted.
            </P>

            <h3 className="text-sm font-semibold text-on-surface mt-4">Right to Rectification</h3>
            <P>
              You can update your personal information (name, email, preferences) at any time
              through the Settings page.
            </P>
          </Section>

          {/* Children's Privacy */}
          <Section title="10. Children's Privacy">
            <P>
              Cashu is not intended for use by individuals under the age of 16. We do not knowingly
              collect personal data from children. If you believe a child under 16 has created an
              account, please contact us and we will promptly delete the account and associated data.
            </P>
          </Section>

          {/* Changes to This Policy */}
          <Section title="11. Changes to This Policy">
            <P>
              We may update this Privacy Policy from time to time. When we make material changes,
              we will update the &quot;Effective date&quot; at the top of this page and, where
              appropriate, notify you via the application. Your continued use of Cashu after changes
              constitutes acceptance of the updated policy.
            </P>
          </Section>

          {/* Contact */}
          <Section title="12. Contact">
            <P>
              If you have questions about this Privacy Policy or wish to exercise your rights,
              please contact us at:
            </P>
            <P>
              Email: privacy@cashu.app
            </P>
          </Section>
        </div>
      </main>
    </div>
  );
}
