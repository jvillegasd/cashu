"use client";

import { createContext, useContext, useEffect, useRef } from "react";
import { useTranslation } from "react-i18next";
import { useTheme } from "next-themes";
import { useBudgetSettings } from "@/hooks/use-budget-settings";
import { useUserSettings, useUpdateUserSettings } from "@/hooks/use-user-settings";
import { LANGUAGE_STORAGE_KEY, SUPPORTED_LANGUAGES, type Language } from "@/i18n/config";
import type { BudgetSettings, UserSettings } from "@/types";

interface UserSettingsContextType {
  settings: UserSettings & BudgetSettings;
  isLoading: boolean;
}

const DEFAULTS: UserSettings & BudgetSettings = {
  language: "en",
  budgetName: "Cashu",
  primaryCurrency: "USD",
  supportedCurrencies: [],
  currencyLocale: "en-US",
  baseIncome: "expected",
  theme: "system",
  notifyPaymentReminders: true,
  notifyTransactionEvents: true,
  notifyBudgetAlerts: true,
  notifyAccountEvents: true,
  budgetAlertThresholdWarning: 80,
  budgetAlertThresholdCritical: 100,
  budgetPeriodType: "monthly",
  budgetPeriodAnchor: null,
  budgetPeriodInterval: 1,
};

const UserSettingsContext = createContext<UserSettingsContextType>({
  settings: DEFAULTS,
  isLoading: true,
});

export function useSettings() {
  return useContext(UserSettingsContext);
}

export function UserSettingsProvider({
  children,
}: {
  children: React.ReactNode;
}) {
  const { data, isLoading } = useUserSettings();
  const { data: budgetData, isLoading: isBudgetLoading } = useBudgetSettings();
  const updateSettings = useUpdateUserSettings();
  const { i18n } = useTranslation();
  const { theme: currentTheme, setTheme } = useTheme();
  const preLoginSynced = useRef(false);

  const settings = { ...DEFAULTS, ...data, ...budgetData };

  // On first load, check if user chose a language/theme before logging in
  // and sync that choice TO the backend instead of overriding it
  useEffect(() => {
    if (isLoading || isBudgetLoading || preLoginSynced.current) return;
    preLoginSynced.current = true;

    const updates: Partial<UserSettings> = {};

    const storedLang = localStorage.getItem(LANGUAGE_STORAGE_KEY);
    if (storedLang && SUPPORTED_LANGUAGES.includes(storedLang as Language) && storedLang !== settings.language) {
      updates.language = storedLang;
      i18n.changeLanguage(storedLang);
    }

    if (currentTheme && currentTheme !== settings.theme) {
      updates.theme = currentTheme as UserSettings["theme"];
    }

    if (Object.keys(updates).length > 0) {
      updateSettings.mutate(updates);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isLoading, isBudgetLoading]);

  // Sync language to i18next when settings change (after initial load)
  useEffect(() => {
    if (!preLoginSynced.current) return;
    if (settings.language && settings.language !== i18n.language) {
      i18n.changeLanguage(settings.language);
      localStorage.setItem(LANGUAGE_STORAGE_KEY, settings.language);
    }
  }, [settings.language, i18n]);

  // Sync theme to next-themes when settings change (skip if already set)
  useEffect(() => {
    if (settings.theme && settings.theme !== currentTheme) {
      setTheme(settings.theme);
    }
    // Only react to settings.theme changes, not currentTheme
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [settings.theme, setTheme]);

  return (
    <UserSettingsContext.Provider value={{ settings, isLoading: isLoading || isBudgetLoading }}>
      {children}
    </UserSettingsContext.Provider>
  );
}
