"use client";

import { useState } from "react";
import { useTranslation } from "react-i18next";
import { cn } from "@/lib/utils";
import { LANGUAGE_STORAGE_KEY } from "@/i18n/config";

const LANGUAGES = [
  { code: "en", label: "EN" },
  { code: "es", label: "ES" },
] as const;

export function LanguageSwitcher() {
  const { i18n } = useTranslation();
  const [open, setOpen] = useState(false);

  function handleChange(code: string) {
    i18n.changeLanguage(code);
    localStorage.setItem(LANGUAGE_STORAGE_KEY, code);
    setOpen(false);
  }

  const current = LANGUAGES.find((l) => l.code === i18n.language) ?? LANGUAGES[0];

  return (
    <div className="relative">
      <button
        onClick={() => setOpen(!open)}
        className="flex items-center gap-1 px-2.5 py-2 rounded-lg text-sm font-medium text-on-surface-variant hover:text-on-surface transition-colors"
      >
        <span className="material-symbols-outlined text-lg">language</span>
        <span className="text-xs font-semibold">{current.label}</span>
      </button>
      {open && (
        <>
          <div className="fixed inset-0 z-40" onClick={() => setOpen(false)} />
          <div className="absolute top-full right-0 mt-1 z-50 bg-surface-container-lowest rounded-xl shadow-[0px_12px_32px_rgba(11,28,48,0.15)] border border-outline-variant/10 overflow-hidden animate-in fade-in slide-in-from-top-2 duration-200 min-w-[100px]">
            {LANGUAGES.map((lang) => (
              <button
                key={lang.code}
                onClick={() => handleChange(lang.code)}
                className={cn(
                  "w-full text-left px-4 py-2.5 text-sm transition-colors",
                  lang.code === i18n.language
                    ? "font-semibold text-on-surface bg-surface-container-high/30"
                    : "text-on-surface-variant hover:bg-surface-container-high/30"
                )}
              >
                {lang.label === "EN" ? "English" : "Español"}
              </button>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
