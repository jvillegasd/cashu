"use client";

import { I18nextProvider } from "react-i18next";
import i18n from "@/i18n/config";

export function I18nProvider({
  children,
  initialLanguage,
}: {
  children: React.ReactNode;
  initialLanguage?: string;
}) {
  // Set language synchronously before render so server and client match
  const target = initialLanguage || "en";
  if (i18n.language !== target) {
    i18n.changeLanguage(target);
  }

  return <I18nextProvider i18n={i18n}>{children}</I18nextProvider>;
}
