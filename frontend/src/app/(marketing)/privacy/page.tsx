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
              Effective date: April 11, 2026 &middot; Version 1.2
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
              Cashu is the party responsible for handling your personal data. Our service providers
              (listed in Section 6) act as data processors on our behalf and only process data
              according to our instructions.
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
              "Password (stored as a bcrypt hash \u2014 we never store or see your actual password)",
              "The version of this Privacy Policy you accepted at registration",
            ]} />

            <h3 className="text-sm font-semibold text-on-surface mt-4">Financial Data</h3>
            <List items={[
              "Financial accounts (name, type, balance, currency, status)",
              "Transactions (date, payee, amount, currency, category, notes, attachments, exchange rate at time of entry)",
              "Budget allocations (monthly amounts per category)",
              "Recurring payments (merchant, amount, frequency, dates)",
              "Categories and category groups",
              "Exchange rates fetched from the European Central Bank (ECB) via the Frankfurter API \u2014 these are public market rates, not personal data",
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
              "Provide the Cashu service \u2014 displaying your accounts, transactions, budgets, and reports",
              "Authenticate your identity and maintain your session securely",
              "Send transactional emails (welcome, email verification, password reset, workspace invitations)",
              "Deliver in-app notifications based on your preferences",
              "Maintain audit logs for security and regulatory compliance",
              "Improve service reliability and fix issues",
            ]} />

            <h3 className="text-sm font-semibold text-on-surface mt-4">Legal Basis for Processing</h3>
            <P>Where data protection laws such as the GDPR apply, we rely on the following legal bases:</P>
            <List items={[
              "Contractual necessity \u2014 Processing required to provide the Cashu service you signed up for, including account data, financial data, and preferences",
              "Legitimate interest \u2014 Security monitoring, audit logging, rate limiting, abuse prevention, and service reliability, balanced against your privacy rights",
              "Legal obligation \u2014 Where we are required to retain or disclose data under applicable law",
            ]} />
            <P>
              We do not rely on &quot;consent&quot; as the legal basis for the processing necessary to
              operate the service. Accepting this Privacy Policy at registration is an acknowledgement
              of how we process your data, not a separate consent for optional processing.
            </P>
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
              "cashu-language \u2014 Your language preference (English or Spanish)",
              "cashu-theme \u2014 Your theme preference (light, dark, or system)",
            ]} />
            <P>
              We do not use any tracking cookies, advertising cookies, or third-party analytics cookies.
              All cookies listed above are strictly necessary for the service to function. Disabling
              authentication cookies in your browser will prevent you from logging in.
            </P>

            <h3 className="text-sm font-semibold text-on-surface mt-4">Do Not Track</h3>
            <P>
              Cashu does not track your browsing activity across third-party websites. We honor
              Do Not Track (DNT) browser signals, though since we do not perform any tracking
              whatsoever, no change in behavior is needed.
            </P>
          </Section>

          {/* Third-Party Services */}
          <Section title="6. Third-Party Services">
            <P>
              We use a minimal number of third-party services to run Cashu. We also operate a
              self-hosted internal service for attachment malware scanning, which is described below.
            </P>
            <List items={[
              "Resend (resend.com) \u2014 Email delivery service. We share your email address and name only for sending transactional emails (verification, password reset, invitations). Resend does not use your data for marketing.",
              "Google Fonts \u2014 When your browser loads the Material Symbols icon font from Google\u2019s CDN, Google may receive technical request data such as your IP address and user agent. IP addresses can constitute personal data under some laws. We do not share any account or financial data with Google.",
              "Cloudflare R2 \u2014 Object storage for transaction attachments. Files are stored with encryption at rest. We do not share any account or financial data with Cloudflare beyond the attachment file contents themselves.",
              "Frankfurter API (frankfurter.dev) \u2014 Currency exchange rate provider. We fetch daily exchange rates published by the European Central Bank (ECB). No personal data is sent to this service \u2014 we only request publicly available currency rates. These rates are used to convert multi-currency transactions and balances into your chosen primary currency.",
            ]} />
            <P>
              <strong className="text-on-surface">Attachment malware scanner (self-hosted).</strong>{" "}
              Uploaded attachments are scanned for malware by a separate service that we operate
              ourselves on the same infrastructure. The scanner runs an open-source antivirus engine
              (ClamAV) and does not share attachment contents with any third party.
            </P>
            <P>We do not use any other third-party services, integrations, or SDKs.</P>
          </Section>

          {/* International Data Transfer */}
          <Section title="7. Where Your Data Is Processed">
            <P>
              Cashu&apos;s servers, databases, and object storage may be hosted in regions outside your
              country of residence. When you access Cashu, your personal data will be transferred to
              and processed in those regions as part of normal service operation.
            </P>
            <P>
              <strong className="text-on-surface">EU/EEA and UK users:</strong> Cashu is not
              currently intended for users located in the European Economic Area (EEA), the United
              Kingdom, or Switzerland. We have not yet put in place the transfer mechanisms required
              under Chapter V of the GDPR (such as Standard Contractual Clauses). If you are located
              in one of these regions, please do not use Cashu until this notice is updated.
            </P>
          </Section>

          {/* Data Security */}
          <Section title="8. Data Security">
            <P>We take the security of your data seriously and implement the following measures:</P>
            <List items={[
              "Passwords are hashed using bcrypt with a unique salt \u2014 we never store plaintext passwords",
              "All data is encrypted in transit using TLS/HTTPS, enforced via HSTS headers",
              "Data at rest is encrypted at the database level",
              "Database backups are encrypted",
              "Authentication uses JWT tokens with short expiration (1 hour) and automatic rotation",
              "Cookies are HttpOnly and Secure (HTTPS-only in production) with SameSite protection",
              "Rate limiting protects against brute-force attacks on login, registration, and sensitive endpoints",
              "Maximum 5 active sessions per user \u2014 older sessions are automatically expired",
              "Security headers (X-Frame-Options, X-Content-Type-Options, Referrer-Policy) protect against common web attacks",
              "Multi-tenant data isolation ensures your workspace data is never accessible to other users",
            ]} />

            <h3 className="text-sm font-semibold text-on-surface mt-4">Data Breach Notification</h3>
            <P>
              In the unlikely event of a data breach that affects your personal data, we will notify
              affected users without undue delay where required by applicable law, by email and,
              where feasible, through an in-app notice. Where legally required, we will also notify
              the relevant supervisory authority without undue delay and, where feasible, within 72
              hours after becoming aware of the breach.
            </P>
          </Section>

          {/* Data Retention */}
          <Section title="9. Data Retention">
            <List items={[
              "Account and financial data \u2014 Retained for as long as your account is active. Database rows are removed when you request account deletion.",
              "Transactions \u2014 When you delete a transaction, it is marked as deleted and hidden from the application. Rows may remain in the database for a period of time before being purged.",
              "Notifications \u2014 Hidden from view after 90 days by a scheduled cleanup job and eventually purged.",
              "Audit logs \u2014 Retained for security and compliance purposes. When you delete your account, audit logs are anonymized (user reference is set to null) but the log entries remain.",
              "Refresh tokens \u2014 Automatically expire after 21 days of inactivity.",
              "Transaction attachments (files) \u2014 Attachment files stored in Cloudflare R2 are removed when you explicitly delete the attachment from the application. Files associated with deleted transactions or deleted accounts may remain in storage until a scheduled cleanup removes them. You can permanently remove an attachment at any time by deleting it directly from the transaction.",
            ]} />
          </Section>

          {/* Your Rights */}
          <Section title="10. Your Rights">
            <P>You have full control over your personal data:</P>

            <h3 className="text-sm font-semibold text-on-surface mt-4">Right to Access</h3>
            <P>You can view all your data within the application at any time.</P>

            <h3 className="text-sm font-semibold text-on-surface mt-4">Right to Data Portability</h3>
            <P>
              You can export a machine-readable copy of your data from
              Settings &gt; Security &gt; Export My Data. The export is a ZIP file containing your
              profile, accounts, categories, budgets, recurring payments, transactions (as CSV),
              and notifications. The current export does not include the binary contents of
              transaction attachment files; you can download individual attachments directly from
              the application.
            </P>

            <h3 className="text-sm font-semibold text-on-surface mt-4">Right to Erasure</h3>
            <P>
              You can delete your account and its associated personal data from
              Settings &gt; Security &gt; Danger Zone. This action requires your password for
              confirmation and is irreversible. Your user and tenant records, along with their
              financial data rows, are removed from our database. Audit logs are anonymized, and
              attachment files in object storage are removed on a scheduled basis. If you are the
              sole member of your workspace, the workspace is also deleted.
            </P>

            <h3 className="text-sm font-semibold text-on-surface mt-4">Right to Rectification</h3>
            <P>
              You can update your personal information (name, email, preferences) at any time
              through the Settings page.
            </P>

            <h3 className="text-sm font-semibold text-on-surface mt-4">Right to Restrict Processing</h3>
            <P>
              You may request that we restrict the processing of your personal data in certain
              circumstances, such as when you contest the accuracy of your data or object to
              processing. Contact us at privacy@cashu.app to make such a request.
            </P>

            <h3 className="text-sm font-semibold text-on-surface mt-4">Right to Object</h3>
            <P>
              You have the right to object to processing of your personal data based on legitimate
              interest. Contact us at privacy@cashu.app and we will cease processing unless we
              have compelling legitimate grounds.
            </P>

            <h3 className="text-sm font-semibold text-on-surface mt-4">Right to Lodge a Complaint</h3>
            <P>
              If you believe your data protection rights have been violated, you have the right to
              lodge a complaint with the data protection authority in your jurisdiction. For
              residents of Colombia, the competent authority is the Superintendencia de Industria y
              Comercio (SIC).
            </P>
          </Section>

          {/* Children's Privacy */}
          <Section title="11. Children&apos;s Privacy">
            <P>
              Cashu is not intended for use by children under the age of 13. We do not knowingly
              collect personal data from children under 13. If you believe someone under 13 has
              created an account, please contact us and we will promptly delete the account and
              associated data. Users between the ages of 13 and the age of majority in their
              jurisdiction should only use Cashu with the permission and supervision of a parent
              or legal guardian.
            </P>
          </Section>

          {/* Changes to This Policy */}
          <Section title="12. Changes to This Policy">
            <P>
              We may update this Privacy Policy from time to time. When we make material changes,
              we will update the &quot;Effective date&quot; and version number at the top of this page and,
              where appropriate, notify you via the application. If we make changes that materially
              affect how we handle your personal data, we may request your consent again. Your
              continued use of Cashu after changes constitutes acceptance of the updated policy.
            </P>
          </Section>

          {/* Contact */}
          <Section title="13. Contact">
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
