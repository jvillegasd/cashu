/** API response types matching backend schemas exactly (snake_case). */

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface ApiAccount {
  id: number;
  name: string;
  type: string;
  balance: number;
  currency: string;
  status: string;
  is_default: boolean;
  converted_balance: number | null;
  closed_at: string | null;
  created_at: string;
  updated_at: string | null;
}

export interface ApiDeletePreview {
  transactions_count: number;
  recurrent_count: number;
}

export interface ApiCloseResult {
  account: ApiAccount;
}

export interface ApiDeleteResult {
  transferred_transactions: number;
  transferred_recurrent: number;
  deleted_transactions: number;
  deleted_recurrent: number;
}

export interface ApiCategory {
  id: number;
  name: string;
  description: string;
  treat_as_income: boolean;
  hidden: boolean;
  category_group_id: number | null;
  rollover_type: "none" | "same_category" | "general_pool";
  rollover_start_month: string | null;
  created_at: string;
  updated_at: string | null;
}

export interface ApiCategoryGroup {
  id: number;
  name: string;
  description: string;
  treat_as_income: boolean;
  hidden: boolean;
  categories: ApiCategory[];
  created_at: string;
  updated_at: string | null;
}

export interface ApiTransaction {
  id: number;
  date: string;
  payee: string;
  amount: number;
  currency: string;
  notes: string;
  account_id: number;
  category_id: number | null;
  recurrent_id: number | null;
  exchange_rate_id: number | null;
  exchange_rate_value: number | null;
  account: { id: number; name: string };
  category: { id: number; name: string; treat_as_income: boolean; hidden: boolean; category_group: { id: number; name: string; treat_as_income: boolean; hidden: boolean } | null } | null;
  recurrent: { id: number; merchant: string; cadence: string; expected_amount: number } | null;
  created_at: string;
  updated_at: string | null;
}

export interface ApiRecurrentCycle {
  billing_date: string;
  cycle_start: string;
  cycle_end: string;
  is_paid: boolean;
  transaction_id: number | null;
}

export interface ApiRecurrentTransaction {
  id: number;
  merchant: string;
  cadence: string;
  anchor_date: string;
  expected_amount: number;
  currency: string;
  status: string;
  category_id: number | null;
  account_id: number | null;
  description: string;
  notes: string;
  start_date: string | null;
  end_date: string | null;
  cycles: ApiRecurrentCycle[];
  created_at: string;
  updated_at: string | null;
}

export interface ApiUserSettings {
  language: string;
  budget_name: string;
  primary_currency: string;
  supported_currencies: string[];
  currency_locale: string;
  base_income: "expected" | "current" | "larger";
  theme: "light" | "dark" | "system";
  notify_payment_reminders: boolean;
  notify_transaction_events: boolean;
  notify_budget_alerts: boolean;
  notify_account_events: boolean;
  budget_alert_threshold_warning: number;
  budget_alert_threshold_critical: number;
}

export interface ApiBudgetSettings {
  budget_period_type: "monthly" | "days";
  budget_period_anchor: string | null;
  budget_period_interval: number;
}

export interface ApiNotification {
  id: number;
  category: string;
  type: string;
  title: string;
  message: string | null;
  icon: string;
  icon_color: string;
  is_read: boolean;
  reference_type: string | null;
  reference_id: number | null;
  created_at: string;
}

export interface ApiUnreadCount {
  count: number;
}

export interface ApiBudget {
  id: number;
  month: string;
  budgeted: number;
  activity: number;
  category_id: number;
  created_at: string;
  updated_at: string | null;
}

export interface ApiBudgetSummaryTotals {
  budgeted: number;
  activity: number;
  available: number;
  carryover: number;
  recurring_activity: number;
  other_activity: number;
}

export interface ApiBudgetSummaryCategoryInfo {
  id: number;
  name: string;
  group_id: number | null;
  group_name: string | null;
  is_income: boolean;
}

export interface ApiBudgetSummaryCategoryTotals {
  budget_id: number | null;
  budgeted: number;
  activity: number;
  available: number;
  carryover: number;
  recurring_activity: number;
  other_activity: number;
}

export interface ApiBudgetSummaryCategory {
  category: ApiBudgetSummaryCategoryInfo;
  totals: ApiBudgetSummaryCategoryTotals;
}

export interface ApiBudgetSummary {
  month: string;
  period_start: string | null;
  period_end: string | null;
  totals: {
    inflow: ApiBudgetSummaryTotals;
    outflow: ApiBudgetSummaryTotals;
  };
  categories: ApiBudgetSummaryCategory[];
  general_pool_carryover: number;
}

export interface ApiImportRowError {
  row: number;
  reason: string;
}

export interface ApiImportResult {
  imported: number;
  skipped: number;
  errors: ApiImportRowError[];
}
