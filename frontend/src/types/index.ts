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
}

export interface Account {
  id: number;
  name: string;
  type: "cash" | "credit" | "investment" | "loan";
  balance: number;
  currency: string;
  status: "active" | "closed";
  isDefault: boolean;
  closedAt: string | null;
  lastUpdated: string;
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

export interface Category {
  id: number;
  name: string;
  description: string;
  treatAsIncome: boolean;
  hidden: boolean;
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
