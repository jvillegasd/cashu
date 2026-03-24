"""Transaction domain FastAPI dependencies."""

from typing import Annotated

from fastapi import Depends
from src.dependencies import get_filters_with_filter_set
from src.schemas import QueryFilter
from src.transaction.schemas import TransactionFilterSet

TransactionFiltersDep = Annotated[
    list[QueryFilter], Depends(get_filters_with_filter_set(TransactionFilterSet))
]
