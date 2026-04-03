"use client";

import { useState, useEffect, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { useTranslation } from "react-i18next";
import { PageHeader } from "@/components/layout/page-header";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import { useAuth } from "@/providers/auth-provider";
import { useSettings } from "@/providers/user-settings-provider";
import { useUpdateUserSettings } from "@/hooks/use-user-settings";
import { ThemeToggle } from "@/components/shared/theme-toggle";

const tabs = [
  { id: "profile", label: "settings.tabs.profile", icon: "person" },
  { id: "security", label: "settings.tabs.security", icon: "lock" },
  { id: "language", label: "settings.tabs.language", icon: "language" },
  { id: "appearance", label: "settings.tabs.appearance", icon: "palette" },
  { id: "notifications", label: "settings.tabs.notifications", icon: "notifications" },
  { id: "budget", label: "settings.tabs.budget", icon: "account_balance_wallet" },
] as const;

type Tab = typeof tabs[number]["id"];

const CURRENCIES = [
  { code: "USD", label: "United States Dollar (USD)" },
  { code: "EUR", label: "Euro (EUR)" },
  { code: "GBP", label: "British Pound (GBP)" },
  { code: "COP", label: "Colombian Peso (COP)" },
];

const CURRENCY_LOCALES = [
  { code: "en-US", label: "English (US): $1,234.56" },
  { code: "es-CO", label: "Espanol (CO): $1.234,56" },
  { code: "de-DE", label: "Deutsch (DE): 1.234,56 \u20AC" },
  { code: "en-GB", label: "English (UK): \u00A31,234.56" },
];


function showSaveToast(message: string) {
  toast.custom(() => (
    <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-[#4edea3]">
      <div className="w-10 h-10 bg-tertiary-fixed rounded-lg flex items-center justify-center shrink-0">
        <span className="material-symbols-outlined text-on-tertiary-fixed font-bold">check</span>
      </div>
      <div className="flex flex-col">
        <p className="text-on-surface font-bold text-sm tracking-tight">{message}</p>
      </div>
    </div>
  ), { position: "bottom-left", duration: 4000 });
}

const inputClass = "w-full bg-surface-container-low border border-outline-variant/20 rounded-lg py-4 px-5 text-on-surface focus:ring-2 focus:ring-primary transition-all outline-none font-medium";

function ProfileSection() {
  const { t } = useTranslation();
  const { user } = useAuth();
  const nameParts = user?.fullname?.split(" ") ?? ["", ""];

  return (
    <div className="space-y-8">
      <div className="flex items-center gap-6">
        <div className="w-16 h-16 rounded-full bg-secondary-container flex items-center justify-center text-xl font-bold text-on-surface">
          {user?.fullname?.split(" ").map((n) => n[0]).join("").toUpperCase().slice(0, 2) ?? "??"}
        </div>
        <div>
          <p className="text-sm font-semibold text-on-surface">{user?.fullname ?? "User"}</p>
          <p className="text-xs text-on-surface-variant">{user?.email ?? ""}</p>
        </div>
      </div>
      <div className="grid grid-cols-2 gap-6">
        <div className="space-y-3">
          <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">{t("settings.profile.firstName")}</label>
          <input type="text" defaultValue={nameParts[0]} className={inputClass} />
        </div>
        <div className="space-y-3">
          <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">{t("settings.profile.lastName")}</label>
          <input type="text" defaultValue={nameParts.slice(1).join(" ")} className={inputClass} />
        </div>
      </div>
      <div className="space-y-3">
        <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">{t("settings.profile.email")}</label>
        <input type="email" defaultValue={user?.email ?? ""} className={inputClass} />
      </div>
    </div>
  );
}

function SecuritySection() {
  const { t } = useTranslation();
  return (
    <div className="space-y-8">
      <div className="space-y-3">
        <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">{t("settings.security.currentPassword")}</label>
        <input type="password" placeholder={t("settings.security.currentPasswordPlaceholder")} className={inputClass} />
      </div>
      <div className="space-y-3">
        <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">{t("settings.security.newPassword")}</label>
        <input type="password" placeholder={t("settings.security.newPasswordPlaceholder")} className={inputClass} />
        <p className="text-[10px] text-on-surface-variant">{t("settings.security.passwordHint")}</p>
      </div>
      <div className="space-y-3">
        <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">{t("settings.security.confirmPassword")}</label>
        <input type="password" placeholder={t("settings.security.confirmPasswordPlaceholder")} className={inputClass} />
      </div>
    </div>
  );
}

function LanguageSection() {
  const { t } = useTranslation();
  const { settings } = useSettings();
  const updateSettings = useUpdateUserSettings();

  function handleLanguageChange(language: string) {
    updateSettings.mutate({ language }, {
      onSuccess: () => showSaveToast(t("settings.saved.language")),
    });
  }

  return (
    <div className="space-y-8">
      <div className="space-y-3">
        <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">{t("settings.language.appLanguage")}</label>
        <div className="relative">
          <select
            value={settings.language}
            onChange={(e) => handleLanguageChange(e.target.value)}
            className={cn(inputClass, "appearance-none cursor-pointer")}
          >
            <option value="en">English</option>
            <option value="es">Español</option>
          </select>
          <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-on-surface-variant">expand_more</span>
        </div>
      </div>
    </div>
  );
}

function AppearanceSection() {
  const { t } = useTranslation();
  const updateSettings = useUpdateUserSettings();

  function handleThemeChange(theme: string) {
    updateSettings.mutate(
      { theme: theme as "light" | "dark" | "system" },
      { onSuccess: () => showSaveToast(t("settings.saved.appearance")) }
    );
  }

  return (
    <div className="space-y-8">
      <div className="space-y-3">
        <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">
          {t("settings.appearance.theme")}
        </label>
        <ThemeToggle onThemeChange={handleThemeChange} />
        <p className="text-xs text-on-surface-variant mt-2">
          {t("settings.appearance.themeDescription")}
        </p>
      </div>
    </div>
  );
}

const notifToggles = [
  { key: "notifyPaymentReminders", labelKey: "settings.notifications.paymentReminders", descKey: "settings.notifications.paymentRemindersDesc" },
  { key: "notifyTransactionEvents", labelKey: "settings.notifications.transactionEvents", descKey: "settings.notifications.transactionEventsDesc" },
  { key: "notifyBudgetAlerts", labelKey: "settings.notifications.budgetAlerts", descKey: "settings.notifications.budgetAlertsDesc" },
  { key: "notifyAccountEvents", labelKey: "settings.notifications.accountEvents", descKey: "settings.notifications.accountEventsDesc" },
] as const;

function NotificationsSection() {
  const { t } = useTranslation();
  const { settings } = useSettings();
  const updateSettings = useUpdateUserSettings();
  const [warningThreshold, setWarningThreshold] = useState(settings.budgetAlertThresholdWarning);
  const [criticalThreshold, setCriticalThreshold] = useState(settings.budgetAlertThresholdCritical);

  useEffect(() => {
    setWarningThreshold(settings.budgetAlertThresholdWarning);
    setCriticalThreshold(settings.budgetAlertThresholdCritical);
  }, [settings.budgetAlertThresholdWarning, settings.budgetAlertThresholdCritical]);

  function handleToggle(key: string, value: boolean) {
    updateSettings.mutate(
      { [key]: value },
      { onSuccess: () => showSaveToast(t("settings.saved.notifications")) }
    );
  }

  function handleThresholdBlur(key: "budgetAlertThresholdWarning" | "budgetAlertThresholdCritical", value: number) {
    const clamped = Math.max(1, Math.min(200, value));
    if (clamped !== settings[key]) {
      updateSettings.mutate(
        { [key]: clamped },
        { onSuccess: () => showSaveToast(t("settings.saved.notifications")) }
      );
    }
  }

  return (
    <div className="space-y-6">
      {notifToggles.map(({ key, labelKey, descKey }) => (
        <div key={key} className="flex items-center justify-between py-2">
          <div>
            <p className="text-sm font-semibold text-on-surface">{t(labelKey)}</p>
            <p className="text-xs text-on-surface-variant mt-0.5">{t(descKey)}</p>
          </div>
          <button
            onClick={() => handleToggle(key, !settings[key as keyof typeof settings])}
            className={cn(
              "w-12 h-6 rounded-full relative transition-colors duration-200",
              settings[key as keyof typeof settings] ? "bg-primary" : "bg-surface-dim"
            )}
          >
            <div
              className={cn(
                "w-5 h-5 rounded-full bg-surface-container-lowest shadow-sm absolute top-0.5 transition-transform duration-200",
                settings[key as keyof typeof settings] ? "translate-x-6" : "translate-x-0.5"
              )}
            />
          </button>
        </div>
      ))}

      <div className="pt-4 border-t border-outline-variant/15">
        <p className="text-sm font-semibold text-on-surface mb-1">{t("settings.notifications.budgetThresholds")}</p>
        <p className="text-xs text-on-surface-variant mb-4">{t("settings.notifications.budgetThresholdsDesc")}</p>
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant mb-1.5 block">
              {t("settings.notifications.warningAt")}
            </label>
            <div className="relative">
              <input
                type="number"
                min={1}
                max={200}
                value={warningThreshold}
                onChange={(e) => setWarningThreshold(Number(e.target.value))}
                onBlur={() => handleThresholdBlur("budgetAlertThresholdWarning", warningThreshold)}
                className="w-full bg-surface-container-low border-none rounded-lg py-2.5 px-3 pr-8 text-sm text-on-surface focus:ring-2 focus:ring-primary-container/10 outline-none"
              />
              <span className="absolute right-3 top-1/2 -translate-y-1/2 text-xs text-on-surface-variant">%</span>
            </div>
          </div>
          <div>
            <label className="text-xs font-bold uppercase tracking-widest text-on-surface-variant mb-1.5 block">
              {t("settings.notifications.criticalAt")}
            </label>
            <div className="relative">
              <input
                type="number"
                min={1}
                max={200}
                value={criticalThreshold}
                onChange={(e) => setCriticalThreshold(Number(e.target.value))}
                onBlur={() => handleThresholdBlur("budgetAlertThresholdCritical", criticalThreshold)}
                className="w-full bg-surface-container-low border-none rounded-lg py-2.5 px-3 pr-8 text-sm text-on-surface focus:ring-2 focus:ring-primary-container/10 outline-none"
              />
              <span className="absolute right-3 top-1/2 -translate-y-1/2 text-xs text-on-surface-variant">%</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function BudgetSection() {
  const { t } = useTranslation();
  const { settings } = useSettings();
  const updateSettings = useUpdateUserSettings();
  const [budgetName, setBudgetName] = useState(settings.budgetName);

  function handleSaveBudgetName() {
    if (budgetName !== settings.budgetName) {
      updateSettings.mutate({ budgetName }, {
        onSuccess: () => showSaveToast(t("settings.saved.budget")),
      });
    }
  }

  function handlePrimaryCurrencyChange(code: string) {
    updateSettings.mutate({ primaryCurrency: code }, {
      onSuccess: () => showSaveToast(t("settings.saved.budget")),
    });
  }

  function handleCurrencyLocaleChange(code: string) {
    updateSettings.mutate({ currencyLocale: code }, {
      onSuccess: () => showSaveToast(t("settings.saved.budget")),
    });
  }

  function handleBaseIncomeChange(value: string) {
    updateSettings.mutate({ baseIncome: value as "expected" | "current" | "larger" }, {
      onSuccess: () => showSaveToast(t("settings.saved.budget")),
    });
  }

  function handleAddCurrency(code: string) {
    if (settings.supportedCurrencies.includes(code)) return;
    const updated = [...settings.supportedCurrencies, code];
    updateSettings.mutate({ supportedCurrencies: updated }, {
      onSuccess: () => showSaveToast(t("settings.saved.budget")),
    });
  }

  function handleRemoveCurrency(code: string) {
    const updated = settings.supportedCurrencies.filter((c) => c !== code);
    updateSettings.mutate({ supportedCurrencies: updated }, {
      onSuccess: () => showSaveToast(t("settings.saved.budget")),
    });
  }

  const availableCurrencies = CURRENCIES.filter(
    (c) => !settings.supportedCurrencies.includes(c.code)
  );

  return (
    <div className="space-y-8">
      <div className="space-y-3">
        <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">{t("settings.budget.budgetName")}</label>
        <input
          type="text"
          value={budgetName}
          onChange={(e) => setBudgetName(e.target.value)}
          onBlur={handleSaveBudgetName}
          className={inputClass}
        />
      </div>
      <div className="space-y-3">
        <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">{t("settings.budget.primaryCurrency")}</label>
        <div className="relative">
          <select
            value={settings.primaryCurrency}
            onChange={(e) => handlePrimaryCurrencyChange(e.target.value)}
            className={cn(inputClass, "appearance-none cursor-pointer")}
          >
            {CURRENCIES.map((c) => (<option key={c.code} value={c.code}>{c.label}</option>))}
          </select>
          <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-on-surface-variant">expand_more</span>
        </div>
      </div>
      <div className="space-y-3">
        <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">{t("settings.budget.supportedCurrencies")}</label>
        <div className="w-full bg-surface-container-low border border-outline-variant/20 rounded-lg p-4 flex flex-wrap gap-2 min-h-[56px] items-center">
          {settings.supportedCurrencies.map((code) => {
            const currency = CURRENCIES.find((c) => c.code === code);
            return (
              <div key={code} className="bg-primary text-on-primary px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-2">
                {currency?.label ?? code}
                <button onClick={() => handleRemoveCurrency(code)} className="material-symbols-outlined text-[14px] opacity-70 hover:opacity-100">close</button>
              </div>
            );
          })}
          {availableCurrencies.length > 0 && (
            <div className="relative">
              <select
                value=""
                onChange={(e) => { if (e.target.value) handleAddCurrency(e.target.value); }}
                className="bg-transparent border-none text-sm font-medium text-outline p-0 ml-2 outline-none cursor-pointer"
              >
                <option value="">{t("settings.budget.addMore")}</option>
                {availableCurrencies.map((c) => (<option key={c.code} value={c.code}>{c.label}</option>))}
              </select>
            </div>
          )}
        </div>
      </div>
      <div className="space-y-3">
        <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">{t("settings.budget.currencyLocale")}</label>
        <div className="relative">
          <select
            value={settings.currencyLocale}
            onChange={(e) => handleCurrencyLocaleChange(e.target.value)}
            className={cn(inputClass, "appearance-none cursor-pointer")}
          >
            {CURRENCY_LOCALES.map((l) => (<option key={l.code} value={l.code}>{l.label}</option>))}
          </select>
          <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-on-surface-variant">expand_more</span>
        </div>
      </div>
      <div className="space-y-3">
        <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">{t("settings.budget.baseIncome")}</label>
        <div className="relative">
          <select
            value={settings.baseIncome}
            onChange={(e) => handleBaseIncomeChange(e.target.value)}
            className={cn(inputClass, "appearance-none cursor-pointer")}
          >
            <option value="expected">{t("settings.budget.baseIncomeExpected")}</option>
            <option value="current">{t("settings.budget.baseIncomeCurrent")}</option>
            <option value="larger">{t("settings.budget.baseIncomeLarger")}</option>
          </select>
          <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-on-surface-variant">expand_more</span>
        </div>
      </div>
    </div>
  );
}

function SettingsContent() {
  const { t } = useTranslation();
  const searchParams = useSearchParams();
  const tabParam = searchParams.get("tab");
  const initialTab = tabParam && tabs.some((tab) => tab.id === tabParam) ? (tabParam as Tab) : "profile";
  const [activeTab, setActiveTab] = useState<Tab>(initialTab);

  const saveMessages: Record<Tab, string> = {
    profile: t("settings.saved.profile"),
    security: t("settings.saved.security"),
    language: t("settings.saved.language"),
    appearance: t("settings.saved.appearance"),
    notifications: t("settings.saved.notifications"),
    budget: t("settings.saved.budget"),
  };

  return (
    <div className="max-w-3xl mx-auto">
      <PageHeader
        title={t("settings.title")}
        subtitle={t("settings.subtitle")}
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
                  activeTab === tab.id
                    ? "bg-primary-container text-on-primary shadow-sm"
                    : "text-on-surface-variant hover:bg-surface-container-high"
                )}
              >
                <span className="material-symbols-outlined text-lg">{tab.icon}</span>
                {t(tab.label)}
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
                {t(tabs.find((tab) => tab.id === activeTab)?.label ?? "")}
              </h3>
            </div>

            {activeTab === "profile" && <ProfileSection />}
            {activeTab === "security" && <SecuritySection />}
            {activeTab === "language" && <LanguageSection />}
            {activeTab === "appearance" && <AppearanceSection />}
            {activeTab === "notifications" && <NotificationsSection />}
            {activeTab === "budget" && <BudgetSection />}

            {/* Save — hidden for auto-save tabs */}
            {activeTab !== "language" && activeTab !== "budget" && activeTab !== "appearance" && activeTab !== "notifications" && (
              <div className="mt-10 pt-6 border-t border-outline-variant/15 flex gap-4">
                <button
                  onClick={() => showSaveToast(saveMessages[activeTab])}
                  className="flex-1 bg-primary text-on-primary py-4 px-6 rounded-lg font-bold tracking-widest text-xs hover:opacity-95 active:scale-[0.98] transition-all shadow-xl shadow-primary/20 uppercase flex items-center justify-center gap-2"
                >
                  <span className="material-symbols-outlined text-sm">save</span>
                  {t("settings.save")}
                </button>
                <button className="px-6 py-4 rounded-lg font-bold tracking-widest text-xs text-on-surface-variant hover:bg-surface-container-low transition-all uppercase">
                  {t("settings.cancel")}
                </button>
              </div>
            )}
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
