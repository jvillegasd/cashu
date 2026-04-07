"""Transaction domain FastAPI dependencies."""

from typing import Annotated

from fastapi import Depends
from src.dependencies import get_filters_with_filter_set
from src.schemas import QueryFilter
from src.security.dependencies import RBACAuthorizer
from src.transaction.constants import (
    CREATE_TRANSACTION_PERMISSION,
    DELETE_TRANSACTION_PERMISSION,
    EXPORT_TRANSACTION_PERMISSION,
    IMPORT_TRANSACTION_PERMISSION,
    READ_TRANSACTION_PERMISSION,
    UPDATE_TRANSACTION_PERMISSION,
)
from src.transaction.schemas import TransactionFilterSet

TransactionFiltersDep = Annotated[
    list[QueryFilter], Depends(get_filters_with_filter_set(TransactionFilterSet))
]


require_read_transaction = Depends(RBACAuthorizer(READ_TRANSACTION_PERMISSION))
require_create_transaction = Depends(RBACAuthorizer(CREATE_TRANSACTION_PERMISSION))
require_update_transaction = Depends(RBACAuthorizer(UPDATE_TRANSACTION_PERMISSION))
require_delete_transaction = Depends(RBACAuthorizer(DELETE_TRANSACTION_PERMISSION))
require_export_transaction = Depends(RBACAuthorizer(EXPORT_TRANSACTION_PERMISSION))
require_import_transaction = Depends(RBACAuthorizer(IMPORT_TRANSACTION_PERMISSION))
