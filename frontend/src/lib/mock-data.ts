import type {
  Transaction,
  AccountGroup,
  BudgetGroup,
  RecurrentTransaction,
  Category,
  CategoryGroup,
  PeriodSummary,
  UpcomingPayment,
  SpendingBreakdown,
} from "@/types";

export const periodSummary: PeriodSummary = {
  incomeEarned: 8450,
  incomeProjected: 12000,
  incomeRemaining: 3550,
  expensesRecurring: 3200,
  expensesOther: 1450,
  currentNet: 3800,
  projectedNet: 7350,
};

export const upcomingPayments: UpcomingPayment[] = [
  { id: 1, name: "Rent Payment", date: "2023-10-24", amount: 2400, isIncome: false, label: "Auto-Pay" },
  { id: 2, name: "Cloud Subscription", date: "2023-10-27", amount: 15.99, isIncome: false, label: "Card...4242" },
  { id: 3, name: "Salary Deposit", date: "2023-11-01", amount: 6200, isIncome: true, label: "Direct Dep." },
];

export const incomeBreakdown: SpendingBreakdown[] = [
  { category: "Salary", actual: 8450, budgeted: 9500, percentTotal: 58 },
  { category: "Freelance", actual: 2250, budgeted: 3000, percentTotal: 21 },
  { category: "Passive Income", actual: 850, budgeted: 2500, percentTotal: 14 },
  { category: "Dividends", actual: 450, budgeted: 500, percentTotal: 7 },
];

export const expenseBreakdown: SpendingBreakdown[] = [
  { category: "Housing", actual: 2550, budgeted: 2550, percentTotal: 55 },
  { category: "Lifestyle", actual: 1162, budgeted: 1200, percentTotal: 25 },
  { category: "Subscriptions", actual: 538, budgeted: 600, percentTotal: 12 },
  { category: "Transport", actual: 400, budgeted: 450, percentTotal: 8 },
];

// Generate dates relative to current month
function d(day: number): string {
  const now = new Date();
  const date = new Date(now.getFullYear(), now.getMonth(), day);
  return date.toISOString().split("T")[0];
}

export const transactions: Transaction[] = [
  // Day 1
  { id: 1, date: d(1), category: "Salary", categoryGroup: "Income", payee: "Employer Inc.", amount: 6200, currency: "USD", account: "Checking", notes: "Monthly salary", isIncome: true, isTrackable: true, categoryId: null, accountId: 1, recurrentId: 18 },
  { id: 2, date: d(1), category: "Internet", categoryGroup: "Housing", payee: "Comcast", amount: -79.99, currency: "USD", account: "Checking", notes: "Monthly internet", isIncome: false, isTrackable: true, categoryId: null, accountId: 1, recurrentId: 4 },
  // Day 2
  { id: 3, date: d(2), category: "Groceries", categoryGroup: "Lifestyle", payee: "Trader Joe's", amount: -87.30, currency: "USD", account: "Credit Card", notes: "Weekly groceries", isIncome: false, isTrackable: true, categoryId: null, accountId: 1 },
  // Day 3
  { id: 4, date: d(3), category: "Dining", categoryGroup: "Lifestyle", payee: "Blue Bottle Coffee", amount: -12.50, currency: "USD", account: "Credit Card", notes: "Morning coffee", isIncome: false, isTrackable: true, categoryId: null, accountId: 1 },
  { id: 5, date: d(3), category: "Gas", categoryGroup: "Transport", payee: "Shell Station", amount: -52.40, currency: "USD", account: "Credit Card", notes: "Fill up", isIncome: false, isTrackable: true, categoryId: null, accountId: 1 },
  // Day 4
  { id: 6, date: d(4), category: "Freelance", categoryGroup: "Income", payee: "Client ABC", amount: 2250, currency: "USD", account: "Savings", notes: "Web project milestone", isIncome: true, isTrackable: true, categoryId: null, accountId: 1 },
  // Day 5
  { id: 7, date: d(5), category: "Dining", categoryGroup: "Lifestyle", payee: "Chipotle", amount: -14.85, currency: "USD", account: "Credit Card", notes: "Lunch", isIncome: false, isTrackable: true, categoryId: null, accountId: 1 },
  { id: 8, date: d(5), category: "Spotify", categoryGroup: "Subscriptions", payee: "Spotify", amount: -9.99, currency: "USD", account: "Credit Card", notes: "", isIncome: false, isTrackable: true, categoryId: null, accountId: 1 },
  // Day 7
  { id: 9, date: d(7), category: "Rent", categoryGroup: "Housing", payee: "Landlord", amount: -2400, currency: "USD", account: "Checking", notes: "Monthly rent", isIncome: false, isTrackable: true, categoryId: null, accountId: 1, recurrentId: 1 },
  // Day 8
  { id: 10, date: d(8), category: "Electricity", categoryGroup: "Housing", payee: "Power Co.", amount: -150, currency: "USD", account: "Checking", notes: "Monthly bill", isIncome: false, isTrackable: true, categoryId: null, accountId: 1 },
  { id: 11, date: d(8), category: "Groceries", categoryGroup: "Lifestyle", payee: "Whole Foods", amount: -124.50, currency: "USD", account: "Checking", notes: "Weekly groceries", isIncome: false, isTrackable: true, categoryId: null, accountId: 1 },
  // Day 10
  { id: 12, date: d(10), category: "Dining", categoryGroup: "Lifestyle", payee: "Olive Garden", amount: -62.30, currency: "USD", account: "Credit Card", notes: "Dinner with friends", isIncome: false, isTrackable: true, categoryId: null, accountId: 1 },
  { id: 13, date: d(10), category: "Gas", categoryGroup: "Transport", payee: "BP Station", amount: -38.70, currency: "USD", account: "Credit Card", notes: "", isIncome: false, isTrackable: true, categoryId: null, accountId: 1 },
  // Day 12
  { id: 14, date: d(12), category: "Netflix", categoryGroup: "Subscriptions", payee: "Netflix", amount: -15.99, currency: "USD", account: "Credit Card", notes: "", isIncome: false, isTrackable: true, categoryId: null, accountId: 1, recurrentId: 5 },
  { id: 15, date: d(12), category: "Gym", categoryGroup: "Subscriptions", payee: "Planet Fitness", amount: -24.99, currency: "USD", account: "Credit Card", notes: "Monthly membership", isIncome: false, isTrackable: true, categoryId: null, accountId: 1 },
  // Day 14
  { id: 16, date: d(14), category: "Groceries", categoryGroup: "Lifestyle", payee: "Costco", amount: -215.60, currency: "USD", account: "Checking", notes: "Bulk shopping", isIncome: false, isTrackable: true, categoryId: null, accountId: 1 },
  // Day 15
  { id: 17, date: d(15), category: "Freelance", categoryGroup: "Income", payee: "Client XYZ", amount: 1800, currency: "USD", account: "Checking", notes: "Design project", isIncome: true, isTrackable: true, categoryId: null, accountId: 1 },
  { id: 18, date: d(15), category: "Dining", categoryGroup: "Lifestyle", payee: "Sushi Zen", amount: -48.00, currency: "USD", account: "Credit Card", notes: "Celebration dinner", isIncome: false, isTrackable: true, categoryId: null, accountId: 1 },
  // Day 17
  { id: 19, date: d(17), category: "Transport", categoryGroup: "Transport", payee: "Uber", amount: -22.50, currency: "USD", account: "Credit Card", notes: "Airport ride", isIncome: false, isTrackable: true, categoryId: null, accountId: 1 },
  // Day 19
  { id: 20, date: d(19), category: "Groceries", categoryGroup: "Lifestyle", payee: "Trader Joe's", amount: -95.20, currency: "USD", account: "Credit Card", notes: "Weekly groceries", isIncome: false, isTrackable: true, categoryId: null, accountId: 1 },
  { id: 21, date: d(19), category: "Dining", categoryGroup: "Lifestyle", payee: "Starbucks", amount: -7.45, currency: "USD", account: "Credit Card", notes: "Latte", isIncome: false, isTrackable: true, categoryId: null, accountId: 1 },
  { id: 22, date: d(19), category: "Health", categoryGroup: "Subscriptions", payee: "Headspace", amount: -12.99, currency: "USD", account: "Credit Card", notes: "Annual plan", isIncome: false, isTrackable: true, categoryId: null, accountId: 1 },
  // Day 21
  { id: 23, date: d(21), category: "Dividends", categoryGroup: "Income", payee: "Vanguard", amount: 450, currency: "USD", account: "Brokerage", notes: "Quarterly dividends", isIncome: true, isTrackable: true, categoryId: null, accountId: 1 },
  // Day 23
  { id: 24, date: d(23), category: "Dining", categoryGroup: "Lifestyle", payee: "Thai Kitchen", amount: -35.20, currency: "USD", account: "Credit Card", notes: "Takeout", isIncome: false, isTrackable: true, categoryId: null, accountId: 1 },
  { id: 25, date: d(23), category: "Gas", categoryGroup: "Transport", payee: "Chevron", amount: -48.90, currency: "USD", account: "Credit Card", notes: "", isIncome: false, isTrackable: true, categoryId: null, accountId: 1 },
  // Day 25
  { id: 26, date: d(25), category: "Groceries", categoryGroup: "Lifestyle", payee: "Whole Foods", amount: -132.80, currency: "USD", account: "Checking", notes: "Weekly groceries", isIncome: false, isTrackable: true, categoryId: null, accountId: 1 },
  { id: 27, date: d(25), category: "Electricity", categoryGroup: "Housing", payee: "Water Utility", amount: -45.00, currency: "USD", account: "Checking", notes: "Water bill", isIncome: false, isTrackable: true, categoryId: null, accountId: 1 },
  // Day 27
  { id: 28, date: d(27), category: "Cloud", categoryGroup: "Subscriptions", payee: "AWS", amount: -49.00, currency: "USD", account: "Checking", notes: "Hosting", isIncome: false, isTrackable: true, categoryId: null, accountId: 1 },
];

export const accountGroups: AccountGroup[] = [
  {
    label: "Cash & Banking",
    type: "cash",
    accounts: [
      { id: 1, name: "Main Checking", type: "cash", balance: 12450.32, currency: "USD", status: "active", lastUpdated: "2023-10-15" },
      { id: 2, name: "Savings Account", type: "cash", balance: 32749.80, currency: "USD", status: "active", lastUpdated: "2023-10-15" },
    ],
  },
  {
    label: "Credit Cards",
    type: "credit",
    accounts: [
      { id: 3, name: "Visa ****4242", type: "credit", balance: -2140.45, currency: "USD", status: "active", lastUpdated: "2023-10-14" },
    ],
  },
  {
    label: "Investments",
    type: "investment",
    accounts: [
      { id: 4, name: "Brokerage", type: "investment", balance: 98500, currency: "USD", status: "active", lastUpdated: "2023-10-13" },
      { id: 5, name: "401(k)", type: "investment", balance: 26000, currency: "USD", status: "active", lastUpdated: "2023-10-01" },
    ],
  },
  {
    label: "Loans",
    type: "loan",
    accounts: [
      { id: 6, name: "Student Loan", type: "loan", balance: -12500, currency: "USD", status: "active", lastUpdated: "2023-10-10" },
    ],
  },
];

export const budgetInflow: BudgetGroup[] = [
  {
    label: "Income",
    rows: [
      { id: 1, category: "Salary", budgeted: 9500, activity: 8450, available: 1050 },
      { id: 2, category: "Freelance", budgeted: 2500, activity: 2250, available: 250 },
    ],
  },
];

export const budgetOutflow: BudgetGroup[] = [
  {
    label: "Fixed Expenses",
    rows: [
      { id: 3, category: "Rent", budgeted: 2400, activity: 2400, available: 0 },
      { id: 4, category: "Electricity", budgeted: 150, activity: 150, available: 0 },
      { id: 5, category: "Internet", budgeted: 79.99, activity: 79.99, available: 0 },
    ],
  },
  {
    label: "Variable Expenses",
    rows: [
      { id: 6, category: "Groceries", budgeted: 600, activity: 452.30, available: 147.70 },
      { id: 7, category: "Dining Out", budgeted: 300, activity: 218.50, available: 81.50 },
      { id: 8, category: "Transport", budgeted: 450, activity: 400, available: 50 },
    ],
  },
  {
    label: "Savings & Investments",
    rows: [
      { id: 9, category: "Emergency Fund", budgeted: 500, activity: 500, available: 0 },
      { id: 10, category: "401(k)", budgeted: 1000, activity: 1000, available: 0 },
    ],
  },
];

export const recurrentTransactions: RecurrentTransaction[] = [
  // Housing
  { id: 1, merchant: "Landlord", cadence: "monthly", nextBillingDate: "2023-11-01", amount: 2400, currency: "USD", status: "active", category: "Rent", categoryGroup: "Housing", account: "Checking" },
  { id: 2, merchant: "Power Co.", cadence: "monthly", nextBillingDate: "2023-11-08", amount: 150, currency: "USD", status: "active", category: "Electricity", categoryGroup: "Housing", account: "Checking" },
  { id: 3, merchant: "Water Utility", cadence: "monthly", nextBillingDate: "2023-11-10", amount: 45, currency: "USD", status: "active", category: "Water", categoryGroup: "Housing", account: "Checking" },
  { id: 4, merchant: "Comcast", cadence: "monthly", nextBillingDate: "2023-11-01", amount: 79.99, currency: "USD", status: "active", category: "Internet", categoryGroup: "Housing", account: "Checking" },
  // Subscriptions
  { id: 5, merchant: "Netflix", cadence: "monthly", nextBillingDate: "2023-11-12", amount: 15.99, currency: "USD", status: "active", category: "Streaming", categoryGroup: "Subscriptions", account: "Credit Card" },
  { id: 6, merchant: "Spotify", cadence: "monthly", nextBillingDate: "2023-11-05", amount: 9.99, currency: "USD", status: "active", category: "Music", categoryGroup: "Subscriptions", account: "Credit Card" },
  { id: 7, merchant: "Adobe Creative Cloud", cadence: "yearly", nextBillingDate: "2024-03-20", amount: 599.88, currency: "USD", status: "active", category: "Software", categoryGroup: "Subscriptions", account: "Credit Card" },
  { id: 8, merchant: "Gym Membership", cadence: "monthly", nextBillingDate: "2023-11-15", amount: 49.99, currency: "USD", status: "active", category: "Health", categoryGroup: "Subscriptions", account: "Credit Card" },
  { id: 9, merchant: "Headspace", cadence: "yearly", nextBillingDate: "2024-06-01", amount: 69.99, currency: "USD", status: "active", category: "Wellness", categoryGroup: "Subscriptions", account: "Credit Card" },
  { id: 10, merchant: "iCloud+", cadence: "monthly", nextBillingDate: "2023-11-03", amount: 2.99, currency: "USD", status: "active", category: "Storage", categoryGroup: "Subscriptions", account: "Credit Card" },
  // Fixed Expenses
  { id: 11, merchant: "Tesla Insurance", cadence: "monthly", nextBillingDate: "2023-11-05", amount: 185, currency: "USD", status: "active", category: "Auto Insurance", categoryGroup: "Fixed Expenses", account: "Checking" },
  { id: 12, merchant: "T-Mobile", cadence: "monthly", nextBillingDate: "2023-11-18", amount: 85, currency: "USD", status: "active", category: "Phone", categoryGroup: "Fixed Expenses", account: "Checking" },
  { id: 13, merchant: "Student Loan Corp", cadence: "monthly", nextBillingDate: "2023-11-25", amount: 350, currency: "USD", status: "active", category: "Loan Payment", categoryGroup: "Fixed Expenses", account: "Checking" },
  // Retainers & Payouts
  { id: 14, merchant: "AWS", cadence: "monthly", nextBillingDate: "2023-10-27", amount: 49, currency: "USD", status: "pending", category: "Cloud Hosting", categoryGroup: "Retainers & Payouts", account: "Checking" },
  { id: 15, merchant: "Figma", cadence: "monthly", nextBillingDate: "2023-11-14", amount: 15, currency: "USD", status: "active", category: "Design Tools", categoryGroup: "Retainers & Payouts", account: "Credit Card" },
  { id: 16, merchant: "Vercel", cadence: "monthly", nextBillingDate: "2023-11-01", amount: 20, currency: "USD", status: "active", category: "Hosting", categoryGroup: "Retainers & Payouts", account: "Credit Card" },
  { id: 17, merchant: "Linear", cadence: "monthly", nextBillingDate: "2023-11-07", amount: 8, currency: "USD", status: "pending", category: "Project Management", categoryGroup: "Retainers & Payouts", account: "Credit Card" },
  // Income
  { id: 18, merchant: "Employer Inc.", cadence: "monthly", nextBillingDate: "2023-11-01", amount: -6200, currency: "USD", status: "active", category: "Salary", categoryGroup: "Income", account: "Checking" },
  { id: 19, merchant: "Client ABC", cadence: "monthly", nextBillingDate: "2023-11-15", amount: -2250, currency: "USD", status: "active", category: "Freelance", categoryGroup: "Income", account: "Savings" },
  { id: 20, merchant: "Rental Property", cadence: "monthly", nextBillingDate: "2023-11-01", amount: -850, currency: "USD", status: "active", category: "Rental Income", categoryGroup: "Income", account: "Savings" },
];

export const categoryGroups: CategoryGroup[] = [
  {
    id: 1,
    name: "Housing",
    description: "Rent, utilities, and home maintenance",
    treatAsIncome: false,
    hidden: false,
    categories: [
      { id: 1, name: "Rent", description: "Monthly rent payment", treatAsIncome: false, hidden: false },
      { id: 2, name: "Electricity", description: "Electric bill", treatAsIncome: false, hidden: false },
      { id: 3, name: "Internet", description: "Internet service", treatAsIncome: false, hidden: false },
    ],
  },
  {
    id: 2,
    name: "Income",
    description: "All income sources",
    treatAsIncome: true,
    hidden: false,
    categories: [
      { id: 4, name: "Salary", description: "Monthly salary", treatAsIncome: false, hidden: false },
      { id: 5, name: "Freelance", description: "Freelance income", treatAsIncome: false, hidden: false },
      { id: 6, name: "Passive Income", description: "Dividends, interest", treatAsIncome: false, hidden: false },
    ],
  },
  {
    id: 3,
    name: "Subscriptions",
    description: "Recurring subscriptions and memberships",
    treatAsIncome: false,
    hidden: false,
    categories: [
      { id: 7, name: "Streaming", description: "Netflix, Spotify, etc.", treatAsIncome: false, hidden: false },
      { id: 8, name: "Music", description: "Music services", treatAsIncome: false, hidden: false },
      { id: 9, name: "Health", description: "Gym, wellness apps", treatAsIncome: false, hidden: false },
    ],
  },
  {
    id: 4,
    name: "Lifestyle",
    description: "Day-to-day living expenses",
    treatAsIncome: false,
    hidden: false,
    categories: [
      { id: 10, name: "Groceries", description: "Food and household supplies", treatAsIncome: false, hidden: false },
      { id: 11, name: "Dining Out", description: "Restaurants and takeout", treatAsIncome: false, hidden: false },
      { id: 12, name: "Transport", description: "Gas, transit, rideshare", treatAsIncome: false, hidden: false },
    ],
  },
];

export const standaloneCategories: Category[] = [
  { id: 100, name: "Gifts", description: "Birthday, holiday, and special occasion gifts", treatAsIncome: false, hidden: false },
  { id: 101, name: "Education", description: "Courses, books, and learning materials", treatAsIncome: false, hidden: false },
  { id: 102, name: "Donations", description: "Charitable contributions", treatAsIncome: false, hidden: true },
  { id: 103, name: "Miscellaneous", description: "Uncategorized expenses", treatAsIncome: false, hidden: false },
];
