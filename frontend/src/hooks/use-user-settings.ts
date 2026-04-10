import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { clientApi } from "@/lib/api-client";
import type { ApiUserSettings } from "@/types/api";
import type { UserSettings } from "@/types";

function toUserSettings(data: ApiUserSettings): UserSettings {
  return {
    language: data.language,
    budgetName: data.budget_name,
    primaryCurrency: data.primary_currency,
    supportedCurrencies: data.supported_currencies,
    currencyLocale: data.currency_locale,
    baseIncome: data.base_income,
    theme: data.theme,
    notifyPaymentReminders: data.notify_payment_reminders,
    notifyTransactionEvents: data.notify_transaction_events,
    notifyBudgetAlerts: data.notify_budget_alerts,
    notifyAccountEvents: data.notify_account_events,
    budgetAlertThresholdWarning: data.budget_alert_threshold_warning,
    budgetAlertThresholdCritical: data.budget_alert_threshold_critical,
    budgetPeriodType: data.budget_period_type ?? "monthly",
    budgetPeriodAnchor: data.budget_period_anchor ?? null,
    budgetPeriodInterval: data.budget_period_interval ?? 1,
  };
}

function toApiPayload(
  data: Partial<UserSettings>
): Partial<ApiUserSettings> {
  const payload: Record<string, unknown> = {};
  if (data.language !== undefined) payload.language = data.language;
  if (data.budgetName !== undefined) payload.budget_name = data.budgetName;
  if (data.primaryCurrency !== undefined) payload.primary_currency = data.primaryCurrency;
  if (data.supportedCurrencies !== undefined) payload.supported_currencies = data.supportedCurrencies;
  if (data.currencyLocale !== undefined) payload.currency_locale = data.currencyLocale;
  if (data.baseIncome !== undefined) payload.base_income = data.baseIncome;
  if (data.theme !== undefined) payload.theme = data.theme;
  if (data.notifyPaymentReminders !== undefined) payload.notify_payment_reminders = data.notifyPaymentReminders;
  if (data.notifyTransactionEvents !== undefined) payload.notify_transaction_events = data.notifyTransactionEvents;
  if (data.notifyBudgetAlerts !== undefined) payload.notify_budget_alerts = data.notifyBudgetAlerts;
  if (data.notifyAccountEvents !== undefined) payload.notify_account_events = data.notifyAccountEvents;
  if (data.budgetAlertThresholdWarning !== undefined) payload.budget_alert_threshold_warning = data.budgetAlertThresholdWarning;
  if (data.budgetAlertThresholdCritical !== undefined) payload.budget_alert_threshold_critical = data.budgetAlertThresholdCritical;
  if (data.budgetPeriodType !== undefined) payload.budget_period_type = data.budgetPeriodType;
  if (data.budgetPeriodAnchor !== undefined) payload.budget_period_anchor = data.budgetPeriodAnchor;
  if (data.budgetPeriodInterval !== undefined) payload.budget_period_interval = data.budgetPeriodInterval;
  return payload as Partial<ApiUserSettings>;
}

export function useUserSettings() {
  return useQuery({
    queryKey: ["user-settings"],
    queryFn: async (): Promise<UserSettings> => {
      const data = await clientApi.get<ApiUserSettings>("/auth/settings");
      return toUserSettings(data);
    },
  });
}

export function useUpdateUserSettings() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: Partial<UserSettings>) =>
      clientApi.patch<ApiUserSettings>("/auth/settings", toApiPayload(data)),
    onSuccess: (data) => {
      qc.setQueryData(["user-settings"], toUserSettings(data));
    },
  });
}
