"""Budget allocation domain HTTP exceptions."""

from fastapi import HTTPException, status


class BudgetNotFound(HTTPException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND, detail="Budget not found"
        )


class BudgetSettingsNotInitialized(HTTPException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                "Budget settings have not been initialized. "
                "Use PATCH /budgets/settings to create them."
            ),
        )
