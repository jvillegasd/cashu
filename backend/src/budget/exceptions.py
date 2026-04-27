"""Budget domain HTTP exceptions."""

from decimal import Decimal

from fastapi import HTTPException, status


class BudgetCategoryNotFound(HTTPException):
    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Budget category not found.",
        )


class MoveBudgetSameCategory(HTTPException):
    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Source and target categories must be different.",
        )


class MoveBudgetIncomeCategory(HTTPException):
    def __init__(self) -> None:
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Move is only supported between outflow categories.",
        )


class MoveBudgetInsufficientFunds(HTTPException):
    def __init__(self, available: Decimal, requested: Decimal) -> None:
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Source category has {available:.2f} available, "
                f"cannot move {requested:.2f}."
            ),
        )
