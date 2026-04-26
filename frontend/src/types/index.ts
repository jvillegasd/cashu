export interface Transaction {
  id: number;
  date: string;
  category: string;
  categoryGroup: string;
  categoryId: number | null;
  payee: string;
  amount: number;
  currency: string;
  account: string;
  accountId: number;
  notes: string;
  isIncome: boolean;
  isTrackable: boolean;
  recurrentId: number | null;
  recurrent: { id: number; merchant: string; cadence: string; expectedAmount: number } | null;
  exchangeRateId: number | null;
  exchangeRateValue: number | null;
}

export type AttachmentScanStatus =
  | "pending"
  | "scanning"
  | "clean"
  | "infected"
  | "error";

export interface TransactionAttachment {
  id: number;
  transactionId: number;
  fileName: string;
  fileSize: number;
  mimeType: string;
  scanStatus: AttachmentScanStatus;
  scanDetails: string | null;
  scanCompletedAt: string | null;
  uploadedByUserId: number;
  createdAt: string;
}

export interface Account {
  id: number;
  name: string;
  type: "cash" | "credit" | "investment" | "loan";
  balance: number;
  currency: string;
  status: "active" | "closed";
  isDefault: boolean;
  convertedBalance: number | null;
  closedAt: string | null;
  lastUpdated: string;
}

export interface Currency {
  code: string;
  name: string;
}

export interface AccountGroup {
  label: string;
  type: Account["type"];
  accounts: Account[];
}

export interface BudgetRow {
  id: number | null;
  categoryId: number;
  category: string;
  budgeted: number;
  activity: number;
  available: number;
  carryover: number;
}

export interface BudgetGroup {
  label: string;
  rows: BudgetRow[];
}

export interface RecurrentCycle {
  billingDate: string;
  cycleStart: string;
  cycleEnd: string;
  isPaid: boolean;
  transactionId: number | null;
}

export interface RecurrentTransaction {
  id: number;
  merchant: string;
  cadence: "weekly" | "monthly" | "quarterly" | "yearly";
  anchorDate: string;
  amount: number;
  currency: string;
  status: "active" | "pending";
  category: string;
  categoryId: number | null;
  categoryGroup: string;
  account: string;
  accountId: number | null;
  isIncome: boolean;
  description: string;
  notes: string;
  startDate: string | null;
  endDate: string | null;
  cycles: RecurrentCycle[];
}

export type RolloverType = "none" | "same_category" | "general_pool";

export interface Category {
  id: number;
  name: string;
  description: string;
  treatAsIncome: boolean;
  hidden: boolean;
  rolloverType: RolloverType;
  rolloverStartMonth: string | null;
}

export interface CategoryGroup {
  id: number;
  name: string;
  description: string;
  treatAsIncome: boolean;
  hidden: boolean;
  categories: Category[];
}

export interface ExpenseGroup {
  group: string;
  amount: number;
  percentTotal: number;
}

export interface PeriodSummary {
  incomeEarned: number;
  incomeProjected: number;
  incomeRemaining: number;
  expensesRecurring: number;
  expensesOther: number;
  currentNet: number;
  projectedNet: number;
  expensesByGroup: ExpenseGroup[];
}

export interface UpcomingPayment {
  id: number;
  name: string;
  date: string;
  amount: number;
  isIncome: boolean;
  label: string;
}

export type BaseIncome = "expected" | "current" | "larger";

export type Theme = "light" | "dark" | "system";

export type BudgetPeriodType = "monthly" | "days";

export interface UserSettings {
  language: string;
  budgetName: string;
  primaryCurrency: string;
  supportedCurrencies: string[];
  currencyLocale: string;
  baseIncome: BaseIncome;
  theme: Theme;
  notifyPaymentReminders: boolean;
  notifyTransactionEvents: boolean;
  notifyBudgetAlerts: boolean;
  notifyAccountEvents: boolean;
  budgetAlertThresholdWarning: number;
  budgetAlertThresholdCritical: number;
}

export interface BudgetSettings {
  budgetPeriodType: BudgetPeriodType;
  budgetPeriodAnchor: string | null;
  budgetPeriodInterval: number;
}

export interface Notification {
  id: number;
  category: string;
  type: string;
  title: string;
  message: string | null;
  icon: string;
  iconColor: string;
  isRead: boolean;
  referenceType: string | null;
  referenceId: number | null;
  createdAt: string;
}

export interface ConsentStatus {
  privacyPolicyAcceptedAt: string | null;
  termsAcceptedAt: string | null;
  privacyPolicyVersion: string | null;
}

export interface SpendingBreakdown {
  category: string;
  actual: number;
  budgeted: number;
  percentTotal: number;
}

// Admin types
export interface AdminMetrics {
  total_users: number;
  active_users: number;
  total_tenants: number;
  total_transactions: number;
  total_accounts: number;
  total_budget_allocations: number;
}

export interface UserGrowthPoint {
  date: string;
  count: number;
}

export interface RecentActivity {
  id: number;
  action: string;
  resource_type: string;
  resource_id: number | null;
  user_name: string;
  tenant_name: string | null;
  details: Record<string, unknown> | null;
  performed_at: string;
}

export interface AdminRole {
  id: number;
  name: string;
  detailed_name: string;
  description: string | null;
}

export interface AdminPermission {
  id: number;
  name: string;
  description: string | null;
}

export interface AdminRoleWithPermissions extends AdminRole {
  permissions: AdminPermission[];
}

export interface AdminUser {
  id: number;
  fullname: string;
  email: string;
  role: AdminRole | null;
  tenant_id: number;
  tenant_name: string;
  email_verified_at: string | null;
  created_at: string;
  deleted_at: string | null;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}
