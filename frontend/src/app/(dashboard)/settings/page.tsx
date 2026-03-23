"use client";

import { useState, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { PageHeader } from "@/components/layout/page-header";
import { toast } from "sonner";
import { cn } from "@/lib/utils";

const tabs = [
  { id: "profile", label: "Profile", icon: "person" },
  { id: "security", label: "Security", icon: "lock" },
  { id: "language", label: "Language", icon: "language" },
  { id: "budget", label: "Budget", icon: "account_balance_wallet" },
] as const;

type Tab = typeof tabs[number]["id"];

const currencies = [
  "United States Dollar (USD)",
  "Euro (EUR)",
  "British Pound (GBP)",
  "Colombian Peso (COP)",
];

const locales = [
  "English (United States): $123,456,789.00",
  "Spanish (Colombia): $123.456.789,00",
  "German (Germany): 123.456.789,00 \u20AC",
];

const languages = [
  "English",
  "Spanish",
  "French",
  "German",
  "Portuguese",
];

function showSaveToast(message: string) {
  toast.custom(() => (
    <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-[#4edea3]">
      <div className="w-10 h-10 bg-tertiary-fixed rounded-lg flex items-center justify-center shrink-0">
        <span className="material-symbols-outlined text-on-tertiary-fixed font-bold">check</span>
      </div>
      <div className="flex flex-col">
        <p className="text-on-surface font-bold text-sm tracking-tight">Settings Saved</p>
        <p className="text-on-surface-variant text-xs font-medium">{message}</p>
      </div>
    </div>
  ), { position: "bottom-left", duration: 4000 });
}

const inputClass = "w-full bg-surface-container-low border border-outline-variant/20 rounded-lg py-4 px-5 text-on-surface focus:ring-2 focus:ring-primary transition-all outline-none font-medium";

function ProfileSection() {
  return (
    <div className="space-y-8">
      <div className="flex items-center gap-6">
        <div className="w-16 h-16 rounded-full bg-secondary-container flex items-center justify-center text-xl font-bold text-on-surface">
          JD
        </div>
        <div>
          <p className="text-sm font-semibold text-on-surface">John Doe</p>
          <p className="text-xs text-on-surface-variant">john@example.com</p>
        </div>
      </div>
      <div className="grid grid-cols-2 gap-6">
        <div className="space-y-3">
          <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">First Name</label>
          <input type="text" defaultValue="John" className={inputClass} />
        </div>
        <div className="space-y-3">
          <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">Last Name</label>
          <input type="text" defaultValue="Doe" className={inputClass} />
        </div>
      </div>
      <div className="space-y-3">
        <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">Email</label>
        <input type="email" defaultValue="john@example.com" className={inputClass} />
      </div>
    </div>
  );
}

function SecuritySection() {
  return (
    <div className="space-y-8">
      <div className="space-y-3">
        <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">Current Password</label>
        <input type="password" placeholder="Enter current password" className={inputClass} />
      </div>
      <div className="space-y-3">
        <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">New Password</label>
        <input type="password" placeholder="Enter new password" className={inputClass} />
        <p className="text-[10px] text-on-surface-variant">Min 8 characters, one uppercase, one number, one special character.</p>
      </div>
      <div className="space-y-3">
        <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">Confirm New Password</label>
        <input type="password" placeholder="Confirm new password" className={inputClass} />
      </div>
    </div>
  );
}

function LanguageSection() {
  return (
    <div className="space-y-8">
      <div className="space-y-3">
        <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">App Language</label>
        <div className="relative">
          <select className={cn(inputClass, "appearance-none cursor-pointer")}>
            {languages.map((l) => (
              <option key={l}>{l}</option>
            ))}
          </select>
          <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-on-surface-variant">expand_more</span>
        </div>
      </div>
      <div className="space-y-3">
        <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">Date Format</label>
        <div className="relative">
          <select className={cn(inputClass, "appearance-none cursor-pointer")}>
            <option>MM/DD/YYYY</option>
            <option>DD/MM/YYYY</option>
            <option>YYYY-MM-DD</option>
          </select>
          <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-on-surface-variant">expand_more</span>
        </div>
      </div>
      <div className="space-y-3">
        <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">Timezone</label>
        <div className="relative">
          <select className={cn(inputClass, "appearance-none cursor-pointer")}>
            <option>America/New_York (EST)</option>
            <option>America/Chicago (CST)</option>
            <option>America/Los_Angeles (PST)</option>
            <option>America/Bogota (COT)</option>
            <option>Europe/London (GMT)</option>
          </select>
          <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-on-surface-variant">expand_more</span>
        </div>
      </div>
    </div>
  );
}

function BudgetSection() {
  return (
    <div className="space-y-8">
      <div className="space-y-3">
        <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">Budget&apos;s Name</label>
        <input type="text" defaultValue="Cashu" className={inputClass} />
      </div>
      <div className="space-y-3">
        <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">Primary Currency</label>
        <div className="relative">
          <select className={cn(inputClass, "appearance-none cursor-pointer")}>
            {currencies.map((c) => (<option key={c}>{c}</option>))}
          </select>
          <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-on-surface-variant">expand_more</span>
        </div>
      </div>
      <div className="space-y-3">
        <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">Supported Currencies</label>
        <div className="w-full bg-surface-container-low border border-outline-variant/20 rounded-lg p-4 flex flex-wrap gap-2 min-h-[56px] items-center">
          {["United States Dollar (USD)", "Colombian Peso (COP)"].map((c) => (
            <div key={c} className="bg-primary text-on-primary px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-2">
              {c}
              <button className="material-symbols-outlined text-[14px] opacity-70 hover:opacity-100">close</button>
            </div>
          ))}
          <input className="bg-transparent border-none focus:ring-0 text-sm font-medium placeholder:text-outline p-0 ml-2 outline-none" placeholder="Add more..." type="text" />
        </div>
      </div>
      <div className="space-y-3">
        <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">Currency Locale</label>
        <div className="relative">
          <select className={cn(inputClass, "appearance-none cursor-pointer")}>
            {locales.map((l) => (<option key={l}>{l}</option>))}
          </select>
          <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-on-surface-variant">expand_more</span>
        </div>
      </div>
    </div>
  );
}

function SettingsContent() {
  const searchParams = useSearchParams();
  const tabParam = searchParams.get("tab");
  const tabFromUrl = tabParam && tabs.some((t) => t.id === tabParam) ? (tabParam as Tab) : null;
  const [activeTab, setActiveTab] = useState<Tab>(tabFromUrl ?? "profile");
  // Sync tab when URL changes (e.g., navigation from user menu links)
  const effectiveTab = tabFromUrl ?? activeTab;

  const saveMessages: Record<Tab, string> = {
    profile: "Profile updated successfully",
    security: "Password changed successfully",
    language: "Language preferences updated",
    budget: "Budget settings updated",
  };

  return (
    <div className="max-w-3xl mx-auto">
      <PageHeader
        title="Settings"
        subtitle="Configure your workspace and ledger preferences."
      />

      <div className="grid grid-cols-12 gap-8">
        {/* Sidebar tabs */}
        <div className="col-span-12 md:col-span-3">
          <nav className="space-y-1">
            {tabs.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={cn(
                  "w-full flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium transition-all text-left",
                  effectiveTab === tab.id
                    ? "bg-primary-container text-on-primary shadow-sm"
                    : "text-on-surface-variant hover:bg-surface-container-high"
                )}
              >
                <span className="material-symbols-outlined text-lg">{tab.icon}</span>
                {tab.label}
              </button>
            ))}
          </nav>
        </div>

        {/* Content */}
        <div className="col-span-12 md:col-span-9">
          <div className="bg-surface-container-lowest rounded-xl shadow-ambient p-8">
            {/* Section header */}
            <div className="flex items-center gap-3 mb-8">
              <span className="w-1 h-6 bg-primary rounded-full" />
              <h3 className="text-xs font-bold uppercase tracking-[0.2em] text-on-surface-variant">
                {tabs.find((t) => t.id === effectiveTab)?.label}
              </h3>
            </div>

            {effectiveTab === "profile" && <ProfileSection />}
            {effectiveTab === "security" && <SecuritySection />}
            {effectiveTab === "language" && <LanguageSection />}
            {effectiveTab === "budget" && <BudgetSection />}

            {/* Save */}
            <div className="mt-10 pt-6 border-t border-outline-variant/15 flex gap-4">
              <button
                onClick={() => showSaveToast(saveMessages[effectiveTab])}
                className="flex-1 bg-primary text-on-primary py-4 px-6 rounded-lg font-bold tracking-widest text-xs hover:opacity-95 active:scale-[0.98] transition-all shadow-xl shadow-primary/20 uppercase flex items-center justify-center gap-2"
              >
                <span className="material-symbols-outlined text-sm">save</span>
                Save Changes
              </button>
              <button className="px-6 py-4 rounded-lg font-bold tracking-widest text-xs text-on-surface-variant hover:bg-surface-container-low transition-all uppercase">
                Cancel
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function SettingsPage() {
  return (
    <Suspense>
      <SettingsContent />
    </Suspense>
  );
}
