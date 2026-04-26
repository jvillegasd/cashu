"""Budget domain constants."""

READ_BUDGET_PERMISSION = "read_budget"
CREATE_BUDGET_PERMISSION = "create_budget"
UPDATE_BUDGET_PERMISSION = "update_budget"
DELETE_BUDGET_PERMISSION = "delete_budget"


class BudgetRolloverType:
    NONE = "none"
    ENABLED = "enabled"


class BudgetBaseIncomeMode:
    EXPECTED = "expected"
    CURRENT = "current"
    LARGER = "larger"
