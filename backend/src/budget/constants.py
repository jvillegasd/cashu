"""Budget domain constants."""

from enum import Enum

READ_BUDGET_PERMISSION = "read_budget"
CREATE_BUDGET_PERMISSION = "create_budget"
UPDATE_BUDGET_PERMISSION = "update_budget"
DELETE_BUDGET_PERMISSION = "delete_budget"

DEFAULT_PRIMARY_CURRENCY = "USD"
DEFAULT_BUDGET_NAME = "Cashu"


class BudgetRolloverType(str, Enum):
    NONE = "none"
    ENABLED = "enabled"


class BudgetBaseIncomeMode(str, Enum):
    EXPECTED = "expected"
    CURRENT = "current"
    LARGER = "larger"
