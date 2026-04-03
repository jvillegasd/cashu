"use client";

import { createContext, useContext, useEffect } from "react";
import { useTranslation } from "react-i18next";
import { useTheme } from "next-themes";
import { useUserSettings } from "@/hooks/use-user-settings";
import type { UserSettings } from "@/types";

interface UserSettingsContextType {
  settings: UserSettings;
  isLoading: boolean;
}

const DEFAULTS: UserSettings = {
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
  const { i18n } = useTranslation();
  const { theme: currentTheme, setTheme } = useTheme();

  const settings = data ?? DEFAULTS;

  // Sync language to i18next when settings change
  useEffect(() => {
    if (settings.language && settings.language !== i18n.language) {
      i18n.changeLanguage(settings.language);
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
    <UserSettingsContext.Provider value={{ settings, isLoading }}>
      {children}
    </UserSettingsContext.Provider>
  );
}
