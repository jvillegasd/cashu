"use client";

import { createContext, useContext, useEffect } from "react";
import { useTranslation } from "react-i18next";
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

  const settings = data ?? DEFAULTS;

  // Sync language to i18next when settings change
  useEffect(() => {
    if (settings.language && settings.language !== i18n.language) {
      i18n.changeLanguage(settings.language);
    }
  }, [settings.language, i18n]);

  return (
    <UserSettingsContext.Provider value={{ settings, isLoading }}>
      {children}
    </UserSettingsContext.Provider>
  );
}
