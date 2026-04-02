import type { Metadata } from "next";
import { LandingContent } from "@/components/landing/landing-content";

export const metadata: Metadata = {
  title: "Cashu — Budget & Expense Tracker",
  description:
    "Take control of your finances with Cashu. Track expenses, manage budgets, monitor recurring payments, and gain clarity over your money — all in one place.",
  keywords: [
    "budget tracker",
    "expense tracker",
    "personal finance",
    "money management",
    "budgeting app",
    "financial planner",
    "recurring payments",
    "spending tracker",
  ],
  openGraph: {
    title: "Cashu — Budget & Expense Tracker",
    description:
      "Track expenses, manage budgets, and gain clarity over your finances.",
    type: "website",
    locale: "en_US",
    alternateLocale: "es_ES",
  },
  robots: { index: true, follow: true },
  alternates: {
    languages: {
      en: "/",
      es: "/",
    },
  },
};

export default function LandingPage() {
  return <LandingContent />;
}
