"use client";

import { useTheme } from "next-themes";
import { useTranslation } from "react-i18next";
import { cn } from "@/lib/utils";

const options = [
  { value: "light", icon: "light_mode", labelKey: "theme.light" },
  { value: "dark", icon: "dark_mode", labelKey: "theme.dark" },
  { value: "system", icon: "contrast", labelKey: "theme.system" },
] as const;

interface ThemeToggleProps {
  onThemeChange?: (theme: string) => void;
}

export function ThemeToggle({ onThemeChange }: ThemeToggleProps) {
  const { theme, setTheme } = useTheme();
  const { t } = useTranslation();

  function handleChange(value: string) {
    setTheme(value);
    onThemeChange?.(value);
  }

  return (
    <div className="flex gap-2">
      {options.map((opt) => (
        <button
          key={opt.value}
          onClick={() => handleChange(opt.value)}
          className={cn(
            "flex items-center gap-2 px-4 py-2.5 rounded-lg text-sm font-medium transition-all",
            theme === opt.value
              ? "bg-primary text-primary-foreground shadow-sm"
              : "bg-surface-container-low text-on-surface-variant hover:bg-surface-container-high"
          )}
        >
          <span className="material-symbols-outlined text-lg">{opt.icon}</span>
          {t(opt.labelKey)}
        </button>
      ))}
    </div>
  );
}

export function ThemeToggleCompact() {
  const { theme, setTheme } = useTheme();
  const cycle = { light: "dark", dark: "system", system: "light" } as const;
  const icons = { light: "light_mode", dark: "dark_mode", system: "contrast" } as const;
  const current = (theme ?? "system") as keyof typeof cycle;

  return (
    <button
      onClick={() => setTheme(cycle[current])}
      className="p-2 rounded-lg text-on-surface-variant hover:text-on-surface transition-colors"
    >
      <span className="material-symbols-outlined">{icons[current]}</span>
    </button>
  );
}
