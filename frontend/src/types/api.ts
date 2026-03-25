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
  created_at: string;
  updated_at: string | null;
}

export interface ApiCategory {
  id: number;
  name: string;
  description: string;
  treat_as_income: boolean;
  hidden: boolean;
  category_group_id: number | null;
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
  account: { id: number; name: string };
  category: { id: number; name: string; treat_as_income: boolean; hidden: boolean; category_group: { id: number; name: string; treat_as_income: boolean; hidden: boolean } | null } | null;
  recurrent: { id: number; merchant: string; cadence: string; expected_amount: number } | null;
  created_at: string;
  updated_at: string | null;
}

export interface ApiRecurrentTransaction {
  id: number;
  merchant: string;
  cadence: string;
  next_billing_date: string;
  expected_amount: number;
  currency: string;
  status: string;
  category_id: number | null;
  account_id: number | null;
  description: string;
  notes: string;
  last_day_of_month: boolean;
  start_month: string | null;
  end_month: string | null;
  linked_transaction_id: number | null;
  created_at: string;
  updated_at: string | null;
}

export interface ApiBudget {
  id: number;
  month: string;
  budgeted: number;
  activity: number;
  available: number;
  category_id: number;
  created_at: string;
  updated_at: string | null;
}
