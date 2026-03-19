import re
from collections.abc import Callable
from typing import Annotated, Any, AsyncGenerator, Type

from fastapi import Depends, Query, Request
from src.auth.schemas import UserOut
from src.constants import BRACKET_OPERATORS, DEFAULT_BRACKET_OPERATOR
from src.exceptions import (
    InvalidComplexQueryOperator,
    InvalidFilterField,
    InvalidFilterOperator,
)
from src.interfaces import IUnitOfWork
from src.pagination import PaginationParams
from src.schemas import BaseFilterSet, QueryFilter
from src.tenant.exceptions import TenantAccessDenied
from src.unit_of_work import UnitOfWork


def get_filters(request: Request, filter_set: Type[BaseFilterSet]) -> list[QueryFilter]:
    """Transform query params into validated QueryFilter objects.

    Parses HTTP query parameters and validates them against a FilterSet. Only fields
    defined in the FilterSet are allowed, providing secure Django-like filtering.

    Query format:
    - `?field=value` (uses default operator, typically `[eq]`)
    - `?field[operator]=value` (e.g., `?license_plate[ilike]=ABC%`)
    - `?field1=val1&field2[ne]=val2` (multiple filters)

    Available operators: See `src.constants.BRACKET_OPERATORS`
    Common: `[eq]`, `[ne]`, `[gt]`, `[lt]`, `[like]`, `[ilike]`, `[in]`, etc.

    Parameters
    ----------
    request : Request
        FastAPI Request object with query parameters.
    filter_set : Type[BaseFilterSet]
        FilterSet class defining allowed fields and operators. Only fields defined
        in this FilterSet will be processed.

    Returns
    -------
    list[QueryFilter]
        Validated QueryFilter objects ready for repository methods.

    Raises
    ------
    InvalidFilterField
        If query parameter field is not in FilterSet.
    InvalidFilterOperator
        If operator is not allowed for the field.

    Note
    ----
    Typically used via `get_filters_with_filter_set()` for FastAPI dependencies.
    """

    query_params: dict[str, Any] = dict(request.query_params)
    for pagination_param in PaginationParams.model_fields.keys():
        query_params.pop(pagination_param, None)

    filters: list[QueryFilter] = []

    for param, value in query_params.items():
        # Extract operator string from param for validation
        operator_str = _extract_operator_string(param)

        # Extract field name and operator Callable from param
        field_with_op, op_callable = _get_filter_operator(param)

        # Validate the field and operator against FilterSet
        filter_field = filter_set.get_field_by_query_param(param)

        if filter_field is None:
            # Field not found in FilterSet
            raise InvalidFilterField(
                detail=f"Field '{field_with_op}' is not allowed for filtering."
            )

        # Validate operator is allowed for this field
        if operator_str not in filter_field.allowed_operators:
            raise InvalidFilterOperator(
                detail=f"Operator '{operator_str}' is not allowed for field '{field_with_op}'. "
                f"Allowed operators: {', '.join(filter_field.allowed_operators)}"
            )

        # Use FilterField configuration
        field = filter_field.field_name
        relation_table_name = filter_field.relation_table_name
        # Use the operator Callable from FilterField's allowed operators
        op_callable = BRACKET_OPERATORS[operator_str]

        filters.append(
            QueryFilter(
                field_name=field,
                operation=op_callable,
                value=value,
                relation_table_name=relation_table_name,
            )
        )

    return filters


def _extract_operator_string(field: str) -> str:
    """Extract the operator string from a field parameter.

    Parameters
    ----------
    field: str
        Field that may contain bracket notation operator.

    Returns
    -------
    str:
        The operator string (e.g., "[eq]", "[ne]") or default operator.
    """
    complex_op_match: re.Match[str] | None = re.search(r"\[.*?\]", field)
    if not complex_op_match:
        return DEFAULT_BRACKET_OPERATOR

    operator: str = complex_op_match.group(0)
    if operator in BRACKET_OPERATORS:
        return operator

    raise InvalidComplexQueryOperator()


def _get_filter_operator(field: str) -> tuple[str, Callable[..., Any]]:
    """Infer query operator from field. If brackets notation is detected,
    the right operator will be returned. Check src.constants.BRACKET_OPERATORS
    to see available filters.

    Parameters
    ----------
    field: str
        Field that can contain bracket notation.

    Returns
    -------
        tuple[str, Callable]:
            Tuple with the field and query operator.
    """

    complex_op_match: re.Match[str] | None = re.search(r"\[.*?\]", field)
    if not complex_op_match:
        return field, BRACKET_OPERATORS[DEFAULT_BRACKET_OPERATOR]

    operator: str = complex_op_match.group(0)
    if operator in BRACKET_OPERATORS:
        field = field.replace(operator, "")
        return field, BRACKET_OPERATORS[operator]

    raise InvalidComplexQueryOperator()


def _get_valid_user():
    """Lazy import helper to avoid circular dependency.

    This function exists because:
    - src/dependencies.py needs valid_user for get_tenantable_* functions
    - src/auth/dependencies.py needs UnitOfWorkDependency from src/dependencies.py
    - Direct import would create a circular dependency

    By lazily importing valid_user only when needed, we break the cycle.
    """
    from src.auth.dependencies import valid_user

    return valid_user


async def get_tenantable_tenant_id(
    user: UserOut = Depends(_get_valid_user),
) -> int:
    """
    Dependency to get tenant ID from authenticated user for tenantable endpoints.

    This dependency is required for endpoints that need tenant ID for tenantable
    resources. It ensures:
    - Tenant ID comes from authenticated user's record (not HTTP header)
    - User actually belongs to a tenant
    - Prevents unauthorized access to other tenants' data

    Args:
        user: Authenticated user (from JWT token)

    Returns:
        int: The tenant ID from authenticated user

    Raises:
        TenantAccessDenied: If user has no tenant_id or is not authenticated
    """
    if not user.tenant_id:
        raise TenantAccessDenied()
    return user.tenant_id


async def get_unit_of_work() -> AsyncGenerator[IUnitOfWork, None]:
    """
    Dependency injection for IUnitOfWork.

    This function provides a IUnitOfWork instance for FastAPI endpoints.
    The UnitOfWork is automatically managed with proper transaction handling.

    ⚠️  WARNING: This dependency does not include tenant context.
    For tenantable endpoints (models extending TenantableBase), use
    get_tenantable_unit_of_work() instead which sets tenant_id from authenticated user.

    Yields:
        IUnitOfWork instance ready for use

    Examples:
        @router.post("/users")
        async def create_user(
            user_data: UserCreateIn,
            uow: IUnitOfWork = Depends(get_unit_of_work)
        ):
            user = await uow.auth_users.create(**user_data.dict())
            return UserOut.model_validate(user)
    """
    uow = UnitOfWork()

    try:
        await uow.begin()
        yield uow
        await uow.commit()
    except Exception:
        await uow.rollback()
        raise
    finally:
        await uow.close()


async def get_tenantable_unit_of_work(
    user: UserOut = Depends(_get_valid_user),
) -> AsyncGenerator[IUnitOfWork, None]:
    """
    Dependency injection for IUnitOfWork for tenantable endpoints.

    This dependency is required for endpoints that operate on tenantable resources
    (models that extend TenantableBase). It ensures:
    - Tenant ID comes from authenticated user's record (not HTTP header)
    - User actually belongs to a tenant
    - Prevents unauthorized access to other tenants' data
    - Automatically filters all tenantable repository operations by tenant

    Args:
        user: Authenticated user (from JWT token)

    Yields:
        IUnitOfWork instance with tenant_id from authenticated user

    Raises:
        TenantAccessDenied: If user has no tenant_id

    Examples:
        @router.get("/items/{item_id}")
        async def get_item(
            item_id: int,
            uow: IUnitOfWork = Depends(get_tenantable_unit_of_work)
        ):
            item = await uow.items.get_by_id(item_id)
            return ItemOut.model_validate(item)
    """
    if not user.tenant_id:
        raise TenantAccessDenied()

    uow = UnitOfWork(tenant_id=user.tenant_id)

    try:
        await uow.begin()
        yield uow
        await uow.commit()
    except Exception:
        await uow.rollback()
        raise
    finally:
        await uow.close()


def get_filters_with_filter_set(
    filter_set: Type[BaseFilterSet],
) -> Callable[[Request], list[QueryFilter]]:
    """Create a FastAPI dependency that validates filters using a FilterSet.

    Factory function returning a dependency callable that validates query parameters
    against the provided FilterSet.

    Parameters
    ----------
    filter_set : Type[BaseFilterSet]
        FilterSet class defining allowed fields and operators.

    Returns
    -------
    Callable[[Request], list[QueryFilter]]
        FastAPI dependency function. Validates query params and returns QueryFilter
        objects. Raises InvalidFilterField or InvalidFilterOperator on validation errors.

    Examples
    --------
    **Basic usage:**

    ```python
    @router.get("/items")
    async def get_items(
        filters: Annotated[
            list[QueryFilter],
            Depends(get_filters_with_filter_set(ItemFilterSet))
        ],
        uow: UnitOfWorkDependency,
    ):
        return await uow.items.find_all(filters=filters)
    ```

    **Recommended: Module-specific dependency**

    ```python
    # src/item/dependencies.py
    ItemFiltersDependency = Annotated[
        list[QueryFilter],
        Depends(get_filters_with_filter_set(ItemFilterSet))
    ]

    # src/item/router.py
    @router.get("/items")
    async def get_items(filters: ItemFiltersDependency):
        ...
    ```
    """

    def _get_filters(request: Request) -> list[QueryFilter]:
        return get_filters(request, filter_set=filter_set)

    return _get_filters


# Type alias for easier use in endpoints
PaginationDependency = Annotated[PaginationParams, Query()]
UnitOfWorkDependency = Annotated[IUnitOfWork, Depends(get_unit_of_work)]

# Dependencies for tenantable endpoints (use these for models extending TenantableBase)
TenantableUnitOfWorkDependency = Annotated[
    IUnitOfWork, Depends(get_tenantable_unit_of_work)
]
TenantableTenantDependency = Annotated[int, Depends(get_tenantable_tenant_id)]
