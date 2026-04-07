"""Recurrent transaction domain filter sets and RBAC dependencies."""

from typing import ClassVar

from fastapi import Depends
from src.recurrent.constants import (
    CREATE_RECURRENT_PERMISSION,
    DELETE_RECURRENT_PERMISSION,
    READ_RECURRENT_PERMISSION,
    UPDATE_RECURRENT_PERMISSION,
)
from src.schemas import BaseFilterSet, FilterField
from src.security.dependencies import RBACAuthorizer


class RecurrentTransactionFilterSet(BaseFilterSet):
    merchant: ClassVar[FilterField] = FilterField(
        field_name="merchant", allowed_operators=["[eq]", "[ilike]"]
    )
    cadence: ClassVar[FilterField] = FilterField(
        field_name="cadence", allowed_operators=["[eq]", "[in]"]
    )
    status: ClassVar[FilterField] = FilterField(
        field_name="status", allowed_operators=["[eq]"]
    )
    category_id: ClassVar[FilterField] = FilterField(
        field_name="category_id", allowed_operators=["[eq]"]
    )
    account_id: ClassVar[FilterField] = FilterField(
        field_name="account_id", allowed_operators=["[eq]"]
    )
    anchor_date: ClassVar[FilterField] = FilterField(
        field_name="anchor_date",
        allowed_operators=["[eq]", "[gt]", "[lt]", "[ge]", "[le]"],
    )


require_read_recurrent = Depends(RBACAuthorizer(READ_RECURRENT_PERMISSION))
require_create_recurrent = Depends(RBACAuthorizer(CREATE_RECURRENT_PERMISSION))
require_update_recurrent = Depends(RBACAuthorizer(UPDATE_RECURRENT_PERMISSION))
require_delete_recurrent = Depends(RBACAuthorizer(DELETE_RECURRENT_PERMISSION))
