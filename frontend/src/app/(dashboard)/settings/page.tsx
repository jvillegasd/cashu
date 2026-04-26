"use client";

import { useState, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { useTranslation } from "react-i18next";
import { PageHeader } from "@/components/layout/page-header";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import { useAuth } from "@/providers/auth-provider";
import { useSettings } from "@/providers/user-settings-provider";
import { useUpdateBudgetSettings } from "@/hooks/use-budget-settings";
import { useUpdateUserSettings } from "@/hooks/use-user-settings";
import { useCurrencies } from "@/hooks/use-currencies";
import { useConsentStatus, useExportData, useDeleteAccount } from "@/hooks/use-privacy";
import { ThemeToggle } from "@/components/shared/theme-toggle";
import { ApiError } from "@/lib/api-client";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog";
import { logout } from "@/lib/actions/auth";

const tabs = [
  { id: "profile", label: "settings.tabs.profile", icon: "person" },
  { id: "security", label: "settings.tabs.security", icon: "lock" },
  { id: "language", label: "settings.tabs.language", icon: "language" },
  { id: "appearance", label: "settings.tabs.appearance", icon: "palette" },
  { id: "notifications", label: "settings.tabs.notifications", icon: "notifications" },
  { id: "budget", label: "settings.tabs.budget", icon: "account_balance_wallet" },
] as const;

type Tab = typeof tabs[number]["id"];

const FALLBACK_CURRENCIES = [
  { code: "USD", name: "US Dollar" },
  { code: "EUR", name: "Euro" },
  { code: "GBP", name: "British Pound" },
  { code: "COP", name: "Colombian Peso" },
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
  const { data: consent, isLoading: consentLoading } = useConsentStatus();
  const exportData = useExportData();
  const deleteAccount = useDeleteAccount();
  const [showDeleteDialog, setShowDeleteDialog] = useState(false);
  const [deletePassword, setDeletePassword] = useState("");
  const [deleteError, setDeleteError] = useState("");

  function formatDate(dateStr: string | null) {
    if (!dateStr) return t("settings.security.notAccepted");
    return t("settings.security.acceptedOn", {
      date: new Date(dateStr).toLocaleDateString(undefined, {
        year: "numeric", month: "long", day: "numeric",
      }),
    });
  }

  function handleExport() {
    exportData.mutate(undefined, {
      onSuccess: () => {
        toast.custom(() => (
          <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-[#4edea3]">
            <div className="w-10 h-10 bg-tertiary-fixed rounded-lg flex items-center justify-center shrink-0">
              <span className="material-symbols-outlined text-on-tertiary-fixed font-bold">check</span>
            </div>
            <div className="flex flex-col">
              <p className="text-on-surface font-bold text-sm tracking-tight">{t("settings.security.exportSuccess")}</p>
              <p className="text-on-surface-variant text-xs font-medium">{t("settings.security.exportSuccessMessage")}</p>
            </div>
          </div>
        ), { position: "bottom-left", duration: 4000 });
      },
      onError: (err) => {
        let message = t("settings.security.exportFailed");
        if (err instanceof ApiError && err.status === 429) {
          message = t("common.rateLimitedMessage", { seconds: err.retryAfter || 60 });
        }
        toast.custom(() => (
          <div className="flex items-center gap-4 bg-surface-container-lowest shadow-ambient p-4 pr-6 rounded-xl border-l-4 border-error">
            <div className="w-10 h-10 bg-error-container rounded-lg flex items-center justify-center shrink-0">
              <span className="material-symbols-outlined text-on-error-container font-bold">error</span>
            </div>
            <div className="flex flex-col">
              <p className="text-on-surface font-bold text-sm tracking-tight">{t("settings.security.exportFailed")}</p>
              <p className="text-on-surface-variant text-xs font-medium">{message}</p>
            </div>
          </div>
        ), { position: "bottom-left", duration: 4000 });
      },
    });
  }

  function handleDeleteAccount() {
    if (!deletePassword) return;
    setDeleteError("");

    deleteAccount.mutate(deletePassword, {
      onSuccess: async () => {
        setShowDeleteDialog(false);
        await logout();
      },
      onError: (err) => {
        if (err instanceof ApiError && err.status === 429) {
          setDeleteError(t("common.rateLimitedMessage", { seconds: err.retryAfter || 60 }));
        } else {
          setDeleteError(t("settings.security.deleteFailed"));
        }
      },
    });
  }

  return (
    <div className="space-y-8">
      {/* Consent Status (read-only) */}
      <div className="space-y-4">
        <div>
          <h4 className="text-sm font-semibold text-on-surface">{t("settings.security.consentStatus")}</h4>
          <p className="text-xs text-on-surface-variant mt-0.5">{t("settings.security.consentDescription")}</p>
        </div>
        {consentLoading ? (
          <p className="text-xs text-on-surface-variant">{t("common.loading")}</p>
        ) : (
          <div className="space-y-3">
            <div className="flex items-center justify-between bg-surface-container-low rounded-lg p-4">
              <div className="flex items-center gap-3">
                <span className="material-symbols-outlined text-on-surface-variant text-lg">policy</span>
                <span className="text-sm font-medium text-on-surface">{t("settings.security.privacyPolicyConsent")}</span>
              </div>
              <div className="text-right">
                <p className="text-xs text-on-surface-variant">{formatDate(consent?.privacyPolicyAcceptedAt ?? null)}</p>
                {consent?.privacyPolicyVersion && (
                  <p className="text-[10px] text-on-surface-variant/70">{t("settings.security.version", { version: consent.privacyPolicyVersion })}</p>
                )}
              </div>
            </div>
            <div className="flex items-center justify-between bg-surface-container-low rounded-lg p-4">
              <div className="flex items-center gap-3">
                <span className="material-symbols-outlined text-on-surface-variant text-lg">gavel</span>
                <span className="text-sm font-medium text-on-surface">{t("settings.security.termsConsent")}</span>
              </div>
              <p className="text-xs text-on-surface-variant">{formatDate(consent?.termsAcceptedAt ?? null)}</p>
            </div>
          </div>
        )}
      </div>

      {/* Data Export */}
      <div className="pt-6 border-t border-outline-variant/15 space-y-4">
        <div>
          <h4 className="text-sm font-semibold text-on-surface">{t("settings.security.dataExport")}</h4>
          <p className="text-xs text-on-surface-variant mt-0.5">{t("settings.security.dataExportDescription")}</p>
        </div>
        <button
          onClick={handleExport}
          disabled={exportData.isPending}
          className="flex items-center gap-2 bg-secondary-container text-on-secondary-container px-5 py-3 rounded-lg font-medium text-sm hover:opacity-80 active:scale-[0.98] transition-all disabled:opacity-50"
        >
          <span className="material-symbols-outlined text-sm">
            {exportData.isPending ? "progress_activity" : "download"}
          </span>
          {exportData.isPending ? t("settings.security.exporting") : t("settings.security.exportData")}
        </button>
      </div>

      {/* Danger Zone */}
      <div className="pt-6 border-t border-outline-variant/15">
        <div className="bg-error/5 rounded-xl p-6 border border-error/10 space-y-4">
          <div>
            <h4 className="text-sm font-semibold text-error">{t("settings.security.dangerZone")}</h4>
            <p className="text-xs text-on-surface-variant mt-1">{t("settings.security.deleteAccountDescription")}</p>
          </div>
          <button
            onClick={() => setShowDeleteDialog(true)}
            className="flex items-center gap-2 bg-error text-on-primary px-5 py-3 rounded-lg font-medium text-sm hover:opacity-90 active:scale-[0.98] transition-all"
          >
            <span className="material-symbols-outlined text-sm">delete_forever</span>
            {t("settings.security.deleteAccountButton")}
          </button>
        </div>
      </div>

      {/* Delete Confirmation Dialog */}
      <Dialog open={showDeleteDialog} onOpenChange={(v) => { if (!v) { setShowDeleteDialog(false); setDeletePassword(""); setDeleteError(""); } }}>
        <DialogContent className="bg-surface-container-lowest rounded-xl max-w-md p-0 border-none shadow-ambient">
          <DialogHeader className="p-8 pb-4">
            <DialogTitle className="text-xl font-bold tracking-tight text-on-surface">
              {t("settings.security.deleteConfirmTitle")}
            </DialogTitle>
            <DialogDescription className="text-on-surface-variant text-sm mt-2">
              {t("settings.security.deleteConfirmMessage")}
            </DialogDescription>
          </DialogHeader>
          <div className="px-8 pb-4 space-y-4">
            <div className="space-y-2">
              <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">
                {t("settings.security.deleteConfirmPassword")}
              </label>
              <input
                type="password"
                value={deletePassword}
                onChange={(e) => setDeletePassword(e.target.value)}
                className={cn(inputClass, deleteError && "ring-2 ring-error/30")}
                autoFocus
              />
              {deleteError && (
                <p className="text-xs font-medium text-error">{deleteError}</p>
              )}
            </div>
          </div>
          <div className="p-8 pt-4 border-t border-outline-variant/10 flex gap-3">
            <button
              onClick={() => { setShowDeleteDialog(false); setDeletePassword(""); setDeleteError(""); }}
              disabled={deleteAccount.isPending}
              className="flex-1 py-3 bg-secondary-container text-on-secondary-container font-medium rounded-lg hover:opacity-80 active:scale-[0.98] transition-all"
            >
              {t("common.cancel")}
            </button>
            <button
              onClick={handleDeleteAccount}
              disabled={!deletePassword || deleteAccount.isPending}
              className="flex-1 py-3 bg-error text-on-primary font-medium rounded-lg hover:opacity-90 active:scale-[0.98] transition-all disabled:opacity-50 flex items-center justify-center gap-2"
            >
              {deleteAccount.isPending && (
                <span className="material-symbols-outlined text-sm animate-spin">progress_activity</span>
              )}
              {deleteAccount.isPending ? t("settings.security.deleting") : t("settings.security.deleteConfirmButton")}
            </button>
          </div>
        </DialogContent>
      </Dialog>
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
  const [localWarning, setLocalWarning] = useState<number | null>(null);
  const [localCritical, setLocalCritical] = useState<number | null>(null);

  const warningThreshold = localWarning ?? settings.budgetAlertThresholdWarning;
  const criticalThreshold = localCritical ?? settings.budgetAlertThresholdCritical;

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
                onChange={(e) => setLocalWarning(Number(e.target.value))}
                onBlur={() => { handleThresholdBlur("budgetAlertThresholdWarning", warningThreshold); setLocalWarning(null); }}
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
                onChange={(e) => setLocalCritical(Number(e.target.value))}
                onBlur={() => { handleThresholdBlur("budgetAlertThresholdCritical", criticalThreshold); setLocalCritical(null); }}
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
  const updateBudgetSettings = useUpdateBudgetSettings();
  const { data: apiCurrencies } = useCurrencies();
  const currencies = (apiCurrencies ?? FALLBACK_CURRENCIES).map((c) => ({
    code: c.code,
    label: `${c.name} (${c.code})`,
  }));
  const [budgetName, setBudgetName] = useState(settings.budgetName);
  const [intervalDraft, setIntervalDraft] = useState(String(settings.budgetPeriodInterval ?? 1));

  // Resync intervalDraft when the stored interval changes (e.g. settings
  // load async after provider defaults, or a preset change persisted a
  // new interval). Without this the blur handler can overwrite the stored
  // value with a stale initial draft.
  const [lastKnownInterval, setLastKnownInterval] = useState(settings.budgetPeriodInterval);
  if (lastKnownInterval !== settings.budgetPeriodInterval) {
    setLastKnownInterval(settings.budgetPeriodInterval);
    setIntervalDraft(String(settings.budgetPeriodInterval ?? 1));
  }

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

  // ── Period preset logic ──
  // Presets map to base type + interval. "custom" reveals raw interval input.
  type PeriodPreset = "weekly" | "biweekly" | "monthly" | "quarterly" | "custom";

  function derivePreset(): PeriodPreset {
    const { budgetPeriodType: pt, budgetPeriodInterval: iv } = settings;
    if (pt === "monthly" && (iv ?? 1) === 1) return "monthly";
    if (pt === "monthly" && iv === 3) return "quarterly";
    if (pt === "days" && iv === 7) return "weekly";
    if (pt === "days" && iv === 14) return "biweekly";
    return "custom";
  }

  const currentPreset = derivePreset();

  function handlePresetChange(preset: string) {
    const todayStr = (() => {
      const now = new Date();
      return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
    })();

    // Preserve days-based interval only when switching within day-based cycles;
    // coming from monthly/quarterly (interval=1/3) to "custom" would otherwise
    // persist a nonsensical 1- or 3-day cycle before the user can enter a value.
    const customInterval =
      settings.budgetPeriodType === "days"
        ? (settings.budgetPeriodInterval ?? 7)
        : 7;

    const presetMap: Record<string, { budgetPeriodType: "monthly" | "days"; budgetPeriodInterval: number; budgetPeriodAnchor?: string | null }> = {
      weekly:    { budgetPeriodType: "days", budgetPeriodInterval: 7, budgetPeriodAnchor: settings.budgetPeriodAnchor || todayStr },
      biweekly:  { budgetPeriodType: "days", budgetPeriodInterval: 14, budgetPeriodAnchor: settings.budgetPeriodAnchor || todayStr },
      monthly:   { budgetPeriodType: "monthly", budgetPeriodInterval: 1, budgetPeriodAnchor: null },
      quarterly: { budgetPeriodType: "monthly", budgetPeriodInterval: 3, budgetPeriodAnchor: null },
      custom:    { budgetPeriodType: "days", budgetPeriodInterval: customInterval, budgetPeriodAnchor: settings.budgetPeriodAnchor || todayStr },
    };

    const payload = presetMap[preset];
    if (!payload) return;
    setIntervalDraft(String(payload.budgetPeriodInterval));
    updateBudgetSettings.mutate(payload, {
      onSuccess: () => showSaveToast(t("settings.saved.budget")),
      onError: () => toast.error(t("common.error")),
    });
  }

  function handlePeriodAnchorChange(value: string) {
    updateBudgetSettings.mutate({ budgetPeriodAnchor: value || null }, {
      onSuccess: () => showSaveToast(t("settings.saved.budget")),
      onError: () => toast.error(t("common.error")),
    });
  }

  function handleSavePeriodInterval() {
    const num = parseInt(intervalDraft, 10);
    if (num > 0 && num !== (settings.budgetPeriodInterval ?? 1)) {
      updateBudgetSettings.mutate({ budgetPeriodInterval: num }, {
        onSuccess: () => showSaveToast(t("settings.saved.budget")),
        onError: () => toast.error(t("common.error")),
      });
    }
  }

  function buildPeriodSummary(): string {
    const iv = settings.budgetPeriodInterval ?? 1;
    const anchorStr = settings.budgetPeriodAnchor?.slice(0, 10);
    if (settings.budgetPeriodType === "monthly") {
      if (iv === 1) return t("settings.budget.summaryMonthly");
      return t("settings.budget.summaryMultiMonth", { count: iv });
    }
    // days type
    const anchorLabel = anchorStr
      ? new Date(anchorStr + "T00:00:00").toLocaleDateString(undefined, { weekday: "long", year: "numeric", month: "long", day: "numeric" })
      : "—";
    if (iv === 7) return t("settings.budget.summaryWeekly", { date: anchorLabel });
    if (iv === 14) return t("settings.budget.summaryBiweekly", { date: anchorLabel });
    return t("settings.budget.summaryCustom", { count: iv, date: anchorLabel });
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

  const availableCurrencies = currencies.filter(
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
            {currencies.map((c) => (<option key={c.code} value={c.code}>{c.label}</option>))}
          </select>
          <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-on-surface-variant">expand_more</span>
        </div>
      </div>
      <div className="space-y-3">
        <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">{t("settings.budget.supportedCurrencies")}</label>
        <div className="w-full bg-surface-container-low border border-outline-variant/20 rounded-lg p-4 flex flex-wrap gap-2 min-h-[56px] items-center">
          {settings.supportedCurrencies.map((code) => {
            const currency = currencies.find((c) => c.code === code);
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
      {/* Budget Period — preset dropdown */}
      <div className="space-y-3">
        <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">{t("settings.budget.periodType")}</label>
        <div className="relative">
          <select
            value={currentPreset}
            onChange={(e) => handlePresetChange(e.target.value)}
            className={cn(inputClass, "appearance-none cursor-pointer")}
          >
            <option value="monthly">{t("settings.budget.presetMonthly")}</option>
            <option value="weekly">{t("settings.budget.presetWeekly")}</option>
            <option value="biweekly">{t("settings.budget.presetBiweekly")}</option>
            <option value="quarterly">{t("settings.budget.presetQuarterly")}</option>
            <option value="custom">{t("settings.budget.presetCustom")}</option>
          </select>
          <span className="material-symbols-outlined absolute right-4 top-1/2 -translate-y-1/2 pointer-events-none text-on-surface-variant">expand_more</span>
        </div>
        <p className="text-[11px] text-on-surface-variant/80 italic">{buildPeriodSummary()}</p>
      </div>
      {/* Anchor date — shown for days-based presets */}
      {settings.budgetPeriodType === "days" && (
        <div className="space-y-3">
          <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">{t("settings.budget.periodAnchor")}</label>
          <input
            type="date"
            value={settings.budgetPeriodAnchor?.slice(0, 10) ?? ""}
            onChange={(e) => handlePeriodAnchorChange(e.target.value)}
            className={inputClass}
          />
          <p className="text-[10px] text-on-surface-variant">{t("settings.budget.periodAnchorHelp")}</p>
        </div>
      )}
      {/* Custom interval — shown only for "custom" preset */}
      {currentPreset === "custom" && (
        <div className="space-y-3">
          <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">{t("settings.budget.periodInterval")}</label>
          <input
            type="number"
            min={1}
            max={365}
            value={intervalDraft}
            onChange={(e) => setIntervalDraft(e.target.value)}
            onBlur={handleSavePeriodInterval}
            className={inputClass}
          />
          <p className="text-[10px] text-on-surface-variant">{t("settings.budget.periodIntervalHelp")}</p>
        </div>
      )}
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
            {activeTab !== "language" && activeTab !== "budget" && activeTab !== "appearance" && activeTab !== "notifications" && activeTab !== "security" && (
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
