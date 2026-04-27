"""Seed data fixtures for domain integration tests."""

from datetime import date

import pytest
import pytest_asyncio
from src.account.models import Account
from src.auth.models import AuthUser, UserSetting
from src.auth.security import hash_password
from src.budget.models import (
    Budget,
    BudgetCategory,
    BudgetCategoryAllocation,
    BudgetPeriod,
)
from src.category.models import Category, CategoryGroup
from src.recurrent.models import RecurrentTransaction
from src.security.models import (
    SecurityPermission,
    SecurityRole,
    SecurityRolePermission,
)
from src.tenant.models import Tenant
from src.transaction.models import Transaction

BUSINESS_PERMISSIONS = [
    "read_account",
    "create_account",
    "update_account",
    "delete_account",
    "read_category",
    "create_category",
    "update_category",
    "delete_category",
    "read_transaction",
    "create_transaction",
    "update_transaction",
    "delete_transaction",
    "export_transaction",
    "import_transaction",
    "read_budget",
    "create_budget",
    "update_budget",
    "delete_budget",
    "read_recurrent",
    "create_recurrent",
    "update_recurrent",
    "delete_recurrent",
    "read_dashboard",
    "manage_notifications",
]


@pytest_asyncio.fixture
async def domain_test_data(_test_session):
    """Seed the minimum data required for domain CRUD integration tests.

    Creates roles, tenant, user, and base domain objects (account, category group,
    category) so that endpoints have valid FK references. All data is rolled back
    after the test.
    """
    # Roles
    user_role = SecurityRole(name="user", detailed_name="Regular User")
    _test_session.add(user_role)
    await _test_session.flush()

    owner_role = SecurityRole(name="tenant_owner", detailed_name="Tenant Owner")
    _test_session.add(owner_role)
    await _test_session.flush()

    # Permissions: seed all business permissions and grant them to tenant_owner
    # so existing CRUD integration tests keep passing once RBAC is enforced.
    for permission_name in BUSINESS_PERMISSIONS:
        permission = SecurityPermission(
            name=permission_name,
            description=f"Test permission: {permission_name}",
        )
        _test_session.add(permission)
        await _test_session.flush()
        _test_session.add(
            SecurityRolePermission(
                role_id=owner_role.id,
                permission_id=permission.id,
            )
        )
    await _test_session.flush()

    # Tenant & user
    tenant = Tenant(name="Domain Test Corp")
    _test_session.add(tenant)
    await _test_session.flush()

    user = AuthUser(
        fullname="Domain Test User",
        email="domain@test.com",
        password=hash_password("TestPass123!"),
        role_id=owner_role.id,
        tenant_id=tenant.id,
    )
    _test_session.add(user)
    await _test_session.flush()

    # User settings (primary_currency is required for all endpoints)
    user_setting = UserSetting(user_id=user.id)
    _test_session.add(user_setting)
    await _test_session.flush()

    # Account (needed as FK for transactions)
    account = Account(
        name="Test Checking",
        type="cash",
        balance=10000,
        currency="USD",
        status="active",
        tenant_id=tenant.id,
    )
    _test_session.add(account)
    await _test_session.flush()

    # Category group + category (needed as FK for transactions/budgets)
    group = CategoryGroup(
        name="Housing",
        description="Housing expenses",
        treat_as_income=False,
        hidden=False,
        tenant_id=tenant.id,
    )
    _test_session.add(group)
    await _test_session.flush()

    category = Category(
        name="Rent",
        description="Monthly rent",
        treat_as_income=False,
        hidden=False,
        category_group_id=group.id,
        tenant_id=tenant.id,
    )
    _test_session.add(category)
    await _test_session.flush()

    return {
        "tenant_id": tenant.id,
        "user_id": user.id,
        "account_id": account.id,
        "category_group_id": group.id,
        "category_id": category.id,
    }


@pytest.fixture
def tenant_id(domain_test_data):
    return domain_test_data["tenant_id"]


@pytest.fixture
def user_id(domain_test_data):
    return domain_test_data["user_id"]


@pytest.fixture
def account_id(domain_test_data):
    return domain_test_data["account_id"]


@pytest.fixture
def category_group_id(domain_test_data):
    return domain_test_data["category_group_id"]


@pytest.fixture
def category_id(domain_test_data):
    return domain_test_data["category_id"]


@pytest_asyncio.fixture
async def dashboard_test_data(domain_test_data, _test_session):
    """Extended seed data for dashboard, linkage, and burn tests.

    Builds on domain_test_data (tenant, user, account, Housing group, Rent category).
    Adds income/hidden categories, recurrent transactions, transactions, and a budget.
    """
    tid = domain_test_data["tenant_id"]
    acct_id = domain_test_data["account_id"]
    expense_cat_id = domain_test_data["category_id"]

    # Income category group + category
    income_group = CategoryGroup(
        name="Employment",
        description="Income sources",
        treat_as_income=True,
        hidden=False,
        tenant_id=tid,
    )
    _test_session.add(income_group)
    await _test_session.flush()

    income_cat = Category(
        name="Salary",
        description="Monthly salary",
        treat_as_income=True,
        hidden=False,
        category_group_id=income_group.id,
        tenant_id=tid,
    )
    _test_session.add(income_cat)
    await _test_session.flush()

    # Hidden category group + category
    hidden_group = CategoryGroup(
        name="Internal",
        description="Internal transfers",
        treat_as_income=False,
        hidden=True,
        tenant_id=tid,
    )
    _test_session.add(hidden_group)
    await _test_session.flush()

    hidden_cat = Category(
        name="Transfer",
        description="Internal transfer",
        treat_as_income=False,
        hidden=True,
        category_group_id=hidden_group.id,
        tenant_id=tid,
    )
    _test_session.add(hidden_cat)
    await _test_session.flush()

    # Expense recurrent (Netflix, monthly)
    expense_rec = RecurrentTransaction(
        merchant="Netflix",
        cadence="monthly",
        anchor_date=date(2024, 3, 15),
        expected_amount=-15.99,
        currency="USD",
        status="active",
        start_date=date(2024, 1, 1),
        category_id=expense_cat_id,
        account_id=acct_id,
        tenant_id=tid,
    )
    _test_session.add(expense_rec)
    await _test_session.flush()

    # Income recurrent (Paycheck, monthly)
    income_rec = RecurrentTransaction(
        merchant="Paycheck",
        cadence="monthly",
        anchor_date=date(2024, 3, 1),
        expected_amount=5000,
        currency="USD",
        status="active",
        start_date=date(2024, 1, 1),
        category_id=income_cat.id,
        account_id=acct_id,
        tenant_id=tid,
    )
    _test_session.add(income_rec)
    await _test_session.flush()

    # Transactions in March 2024
    salary_txn = Transaction(
        date=date(2024, 3, 1),
        payee="Employer Inc",
        amount=5000,
        currency="USD",
        account_id=acct_id,
        category_id=income_cat.id,
        tenant_id=tid,
    )
    _test_session.add(salary_txn)
    await _test_session.flush()

    rent_txn = Transaction(
        date=date(2024, 3, 5),
        payee="Landlord",
        amount=-1500,
        currency="USD",
        account_id=acct_id,
        category_id=expense_cat_id,
        recurrent_id=expense_rec.id,
        tenant_id=tid,
    )
    _test_session.add(rent_txn)
    await _test_session.flush()

    groceries_txn = Transaction(
        date=date(2024, 3, 10),
        payee="Grocery Store",
        amount=-200,
        currency="USD",
        account_id=acct_id,
        category_id=expense_cat_id,
        tenant_id=tid,
    )
    _test_session.add(groceries_txn)
    await _test_session.flush()

    # Budget allocation for Rent category in March
    budget = Budget(
        tenant_id=tid,
        name="Cashu",
        period_type="monthly",
        period_interval=1,
        base_income_mode="expected",
        starts_on=date(2024, 3, 1),
        primary_currency="USD",
    )
    _test_session.add(budget)
    await _test_session.flush()
    budget_period = BudgetPeriod(
        budget_id=budget.id,
        period_start=date(2024, 3, 1),
        period_end=date(2024, 3, 31),
    )
    _test_session.add(budget_period)
    await _test_session.flush()
    budget_category = BudgetCategory(
        budget_id=budget.id,
        category_id=expense_cat_id,
    )
    _test_session.add(budget_category)
    await _test_session.flush()
    allocation = BudgetCategoryAllocation(
        budget_period_id=budget_period.id,
        budget_category_id=budget_category.id,
        budgeted=1500,
    )
    _test_session.add(allocation)
    await _test_session.flush()

    return {
        **domain_test_data,
        "income_category_group_id": income_group.id,
        "income_category_id": income_cat.id,
        "hidden_category_id": hidden_cat.id,
        "expense_recurrent_id": expense_rec.id,
        "income_recurrent_id": income_rec.id,
        "salary_transaction_id": salary_txn.id,
        "rent_transaction_id": rent_txn.id,
    }


@pytest.fixture
def income_category_id(dashboard_test_data):
    return dashboard_test_data["income_category_id"]


@pytest.fixture
def expense_recurrent_id(dashboard_test_data):
    return dashboard_test_data["expense_recurrent_id"]


@pytest.fixture
def income_recurrent_id(dashboard_test_data):
    return dashboard_test_data["income_recurrent_id"]


@pytest_asyncio.fixture
async def dashboard_aggregation_data(dashboard_test_data, _test_session):
    """Extended data for testing income detection, hidden exclusion, and trackability.

    Adds:
    - A transaction on the hidden group (should be excluded from totals)
    - A hidden category inside a visible group (should be excluded)
    - A visible category with no group (should be trackable)
    """
    tid = dashboard_test_data["tenant_id"]
    acct_id = dashboard_test_data["account_id"]
    hidden_cat_id = dashboard_test_data["hidden_category_id"]

    # Transaction on hidden group — must be excluded from all totals
    hidden_txn = Transaction(
        date=date(2024, 3, 12),
        payee="Hidden Transfer",
        amount=-999,
        currency="USD",
        account_id=acct_id,
        category_id=hidden_cat_id,
        tenant_id=tid,
    )
    _test_session.add(hidden_txn)
    await _test_session.flush()

    # Hidden category inside the visible "Housing" group
    housing_group_id = dashboard_test_data["category_group_id"]
    secret_cat = Category(
        name="Secret Expense",
        description="Hidden category in visible group",
        treat_as_income=False,
        hidden=True,
        category_group_id=housing_group_id,
        tenant_id=tid,
    )
    _test_session.add(secret_cat)
    await _test_session.flush()

    secret_txn = Transaction(
        date=date(2024, 3, 14),
        payee="Secret Vendor",
        amount=-777,
        currency="USD",
        account_id=acct_id,
        category_id=secret_cat.id,
        tenant_id=tid,
    )
    _test_session.add(secret_txn)
    await _test_session.flush()

    # Visible category with no group (ungrouped, should still be trackable)
    ungrouped_cat = Category(
        name="Ungrouped Expense",
        description="No group assigned",
        treat_as_income=False,
        hidden=False,
        category_group_id=None,
        tenant_id=tid,
    )
    _test_session.add(ungrouped_cat)
    await _test_session.flush()

    ungrouped_txn = Transaction(
        date=date(2024, 3, 16),
        payee="Random Store",
        amount=-50,
        currency="USD",
        account_id=acct_id,
        category_id=ungrouped_cat.id,
        tenant_id=tid,
    )
    _test_session.add(ungrouped_txn)
    await _test_session.flush()

    return {
        **dashboard_test_data,
        "hidden_transaction_id": hidden_txn.id,
        "secret_category_id": secret_cat.id,
        "ungrouped_category_id": ungrouped_cat.id,
    }


@pytest_asyncio.fixture
async def dashboard_uncategorized_data(dashboard_test_data, _test_session):
    """Data with an uncategorized transaction (category_id=None)."""
    tid = dashboard_test_data["tenant_id"]
    acct_id = dashboard_test_data["account_id"]

    uncategorized_txn = Transaction(
        date=date(2024, 3, 20),
        payee="Unknown Vendor",
        amount=-300,
        currency="USD",
        account_id=acct_id,
        category_id=None,
        tenant_id=tid,
    )
    _test_session.add(uncategorized_txn)
    await _test_session.flush()

    return {
        **dashboard_test_data,
        "uncategorized_transaction_id": uncategorized_txn.id,
    }
