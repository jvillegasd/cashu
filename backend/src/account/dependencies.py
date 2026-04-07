"""Account domain filter sets and RBAC dependencies."""

from typing import ClassVar

from fastapi import Depends
from src.account.constants import (
    CREATE_ACCOUNT_PERMISSION,
    DELETE_ACCOUNT_PERMISSION,
    READ_ACCOUNT_PERMISSION,
    UPDATE_ACCOUNT_PERMISSION,
)
from src.schemas import BaseFilterSet, FilterField
from src.security.dependencies import RBACAuthorizer


class AccountFilterSet(BaseFilterSet):
    name: ClassVar[FilterField] = FilterField(
        field_name="name", allowed_operators=["[eq]", "[ilike]"]
    )
    type: ClassVar[FilterField] = FilterField(
        field_name="type", allowed_operators=["[eq]", "[in]"]
    )
    status: ClassVar[FilterField] = FilterField(
        field_name="status", allowed_operators=["[eq]"]
    )
    currency: ClassVar[FilterField] = FilterField(
        field_name="currency", allowed_operators=["[eq]"]
    )
    is_default: ClassVar[FilterField] = FilterField(
        field_name="is_default", allowed_operators=["[eq]"]
    )


require_read_account = Depends(RBACAuthorizer(READ_ACCOUNT_PERMISSION))
require_create_account = Depends(RBACAuthorizer(CREATE_ACCOUNT_PERMISSION))
require_update_account = Depends(RBACAuthorizer(UPDATE_ACCOUNT_PERMISSION))
require_delete_account = Depends(RBACAuthorizer(DELETE_ACCOUNT_PERMISSION))
