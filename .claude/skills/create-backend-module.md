---
name: create-backend-module
description: Scaffold a new backend domain module with models, schemas, router, tests, and verification
---

# Create Domain Module

Scaffold a complete backend domain module following the Cashu project conventions. The user provides a **domain name** (e.g., `invoice`) and describes the **fields** the model should have. You generate all files, register the module, and verify with tests.

## Inputs

Ask the user for:
1. **Domain name** (singular, snake_case) — e.g., `invoice`, `payment`, `goal`
2. **Model fields** — name, SQLAlchemy type, nullable, default, constraints
3. **Allowed enum-like values** for any string fields with restricted values (used in schema regex patterns and filter operators)

Derive these naming conventions from the domain name (example: domain = `invoice`):

| Token | Example |
|---|---|
| `{domain}` | `invoice` |
| `{Domain}` | `Invoice` |
| `{domains}` | `invoices` (plural, for URL prefix and UoW property) |
| `{DOMAIN}` | `INVOICE` |

If the plural is irregular (e.g., `category` -> `categories`), confirm with the user.

## Files to Generate

### 1. `src/{domain}/__init__.py`

Empty file.

```python
```

### 2. `src/{domain}/models.py`

Follow the exact pattern from `src/account/models.py`:

```python
"""{Domain} domain database models."""

from sqlalchemy import <needed types>
from sqlalchemy.orm import Mapped, mapped_column
from src.tenant.models import TenantableBase


class {Domain}(TenantableBase):
    """{Description from user}."""

    __tablename__ = "{domain}"

    # Add user-specified fields here using mapped_column
    # Example: name: Mapped[str] = mapped_column(String(255), nullable=False)
```

Rules:
- Always extend `TenantableBase` (provides `id`, `tenant_id`, `created_at`, `updated_at`, `deleted_at`)
- Use `mapped_column` with explicit `nullable` for every field
- Use `String(N)` with a length limit for all string columns
- Use `Numeric(19, 4)` for monetary/decimal fields
- Use `BigInteger` + `ForeignKey` for FK references
- Add a docstring describing the model purpose

### 3. `src/{domain}/schemas.py`

Follow the exact pattern from `src/account/schemas.py`:

```python
"""{Domain} domain Pydantic schemas."""

from typing import Optional

from pydantic import Field
from src.schemas import Schema, UTCDatetime


class {Domain}CreateIn(Schema):
    # Required fields with Field validators
    # Example: name: str = Field(min_length=1, max_length=255)
    # Enum-like fields use: type: str = Field(pattern=r"^(opt1|opt2|opt3)$")
    # Fields with defaults: currency: str = Field(default="USD", max_length=3)
    pass


class {Domain}UpdateIn(Schema):
    # All fields Optional with None default
    # Example: name: Optional[str] = Field(None, min_length=1, max_length=255)
    pass


class {Domain}Out(Schema):
    id: int
    # All model fields (non-optional, matching their actual types)
    created_at: UTCDatetime
    updated_at: Optional[UTCDatetime] = None
```

Rules:
- `{Domain}CreateIn`: required fields use `Field(...)` with validation; fields with defaults use `Field(default=..., ...)`
- `{Domain}UpdateIn`: every field is `Optional[T] = Field(None, ...)` with the same validators as CreateIn
- `{Domain}Out`: all fields present, non-optional (except `updated_at`), includes `id`, `created_at`, `updated_at`
- Import `Schema` and `UTCDatetime` from `src.schemas`
- Use `pattern=r"^(value1|value2)$"` for enum-like string fields
- Use `min_length`, `max_length`, `ge`, `le` as appropriate

### 4. `src/{domain}/repositories.py`

Follow the exact pattern from `src/account/repositories.py`:

```python
"""{Domain} domain repository."""

from sqlalchemy.ext.asyncio import AsyncSession
from src.{domain}.models import {Domain}
from src.tenant.repositories import TenantableRepository


class {Domain}Repository(TenantableRepository[{Domain}]):
    def __init__(self, session: AsyncSession, tenant_id: int):
        super().__init__({Domain}, session, tenant_id)
```

Rules:
- Always extend `TenantableRepository[{Domain}]`
- Constructor takes `session: AsyncSession` and `tenant_id: int`
- Call `super().__init__({Domain}, session, tenant_id)`

### 5. `src/{domain}/dependencies.py`

Follow the exact pattern from `src/account/dependencies.py`:

```python
"""{Domain} domain filter sets."""

from typing import ClassVar

from src.schemas import BaseFilterSet, FilterField


class {Domain}FilterSet(BaseFilterSet):
    # Define filterable fields
    # Example:
    # name: ClassVar[FilterField] = FilterField(
    #     field_name="name", allowed_operators=["[eq]", "[ilike]"]
    # )
    # status: ClassVar[FilterField] = FilterField(
    #     field_name="status", allowed_operators=["[eq]"]
    # )
    pass
```

Rules:
- Extend `BaseFilterSet`
- Each filterable field is a `ClassVar[FilterField]`
- `field_name` must match the model column name exactly
- Choose operators appropriately: `[eq]` for exact match, `[ilike]` for text search, `[in]` for multi-value, `[gt]`/`[lt]` for ranges

### 6. `src/{domain}/exceptions.py`

Follow the exact pattern from `src/account/exceptions.py`:

```python
"""{Domain} domain HTTP exceptions."""

from fastapi import HTTPException, status


class {Domain}NotFound(HTTPException):
    def __init__(self):
        super().__init__(status_code=status.HTTP_404_NOT_FOUND, detail="{Domain} not found")
```

### 7. `src/{domain}/router.py`

Follow the exact pattern from `src/account/router.py`:

```python
"""{Domain} domain API endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from src.{domain}.dependencies import {Domain}FilterSet
from src.{domain}.schemas import {Domain}CreateIn, {Domain}Out, {Domain}UpdateIn
from src.dependencies import (
    PaginationDependency,
    TenantableUnitOfWorkDependency,
    get_filters_with_filter_set,
)
from src.pagination import PaginationResponse
from src.schemas import QueryFilter

{Domain}FiltersDep = Annotated[
    list[QueryFilter], Depends(get_filters_with_filter_set({Domain}FilterSet))
]

router = APIRouter(prefix="/{domains}", tags=["{Domains}"])


@router.get("", response_model=PaginationResponse[{Domain}Out])
async def list_{domains}(
    uow: TenantableUnitOfWorkDependency,
    pagination: PaginationDependency,
    filters: {Domain}FiltersDep,
):
    result = await uow.{domains}.find_all(
        filters=filters, pagination=pagination,
        sort_by=pagination.sort_by, sort_order=pagination.sort_order,
    )
    return PaginationResponse.from_pagination_result(
        result, [{Domain}Out.model_validate(i, from_attributes=True) for i in result.items]
    )


@router.post("", status_code=status.HTTP_201_CREATED, response_model={Domain}Out)
async def create_{domain}(data: {Domain}CreateIn, uow: TenantableUnitOfWorkDependency):
    {domain} = await uow.{domains}.create(**data.model_dump())
    return {Domain}Out.model_validate({domain}, from_attributes=True)


@router.get("/{{domain}_id}", response_model={Domain}Out)
async def get_{domain}({domain}_id: int, uow: TenantableUnitOfWorkDependency):
    {domain} = await uow.{domains}.get_by_id({domain}_id)
    return {Domain}Out.model_validate({domain}, from_attributes=True)


@router.put("/{{domain}_id}", response_model={Domain}Out)
async def update_{domain}({domain}_id: int, data: {Domain}UpdateIn, uow: TenantableUnitOfWorkDependency):
    {domain} = await uow.{domains}.update_by_id({domain}_id, **data.model_dump(exclude_unset=True))
    return {Domain}Out.model_validate({domain}, from_attributes=True)


@router.delete("/{{domain}_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_{domain}({domain}_id: int, uow: TenantableUnitOfWorkDependency):
    await uow.{domains}.delete_by_id({domain}_id)
```

Rules:
- Import dependencies from `src.dependencies` (not defined locally)
- `TenantableUnitOfWorkDependency` for all endpoints (tenant-aware)
- Use `PaginationDependency` for list endpoint
- Create a `{Domain}FiltersDep` type alias at module level
- Router prefix is `"/{domains}"` (plural), tags is `["{Domains}"]` (capitalized plural)
- Path parameter uses `{domain}_id` (e.g., `invoice_id`)
- List returns `PaginationResponse[{Domain}Out]`
- Create returns HTTP 201
- Delete returns HTTP 204
- Use `model_dump(exclude_unset=True)` for update

## Registration Steps

### 8. Register router in `src/main.py`

Add two lines to `src/main.py`:

1. Import at the top with other router imports:
```python
from src.{domain}.router import router as {domain}_router
```

2. Register after the last `app.include_router(...)` call:
```python
app.include_router({domain}_router)
```

### 9. Register repository in `src/unit_of_work.py`

Make three changes to `src/unit_of_work.py`:

1. Add import at the top with other repository imports:
```python
from src.{domain}.repositories import {Domain}Repository
```

2. Add `_{domains}` field in `__init__` after the last `self._<repo>` line:
```python
self._{domains}: {Domain}Repository | None = None
```

3. Add property after the last tenantable repository property:
```python
@property
def {domains}(self) -> {Domain}Repository:
    if self._tenant_id is None:
        raise TenantNotFound()
    if self._{domains} is None:
        self._{domains} = {Domain}Repository(self.session, self._tenant_id)
    return self._{domains}
```

## Test Files to Generate

### 10. `tests/unit/{domain}/__init__.py`

Empty file.

### 11. `tests/unit/{domain}/test_{domain}_schemas.py`

Follow the exact pattern from `tests/unit/account/test_account_schemas.py`:

```python
"""Unit tests for {domain} domain schemas."""

import pytest
from pydantic import ValidationError
from src.{domain}.schemas import {Domain}CreateIn, {Domain}UpdateIn


class Test{Domain}CreateIn:
    def test_valid_{domain}(self):
        """Test creating a valid {domain} with minimum required fields."""
        data = {Domain}CreateIn(<minimum required fields>)
        assert data.<field> == <expected>
        # Assert defaults are set correctly
        pass

    def test_all_fields(self):
        """Test creating a {domain} with all fields specified."""
        data = {Domain}CreateIn(<all fields>)
        # Assert all values
        pass

    def test_invalid_<field>_rejected(self):
        """Test that invalid <field> values are rejected."""
        with pytest.raises(ValidationError):
            {Domain}CreateIn(<data with invalid field>)

    def test_empty_name_rejected(self):
        """Test that empty name is rejected (if name field exists)."""
        with pytest.raises(ValidationError):
            {Domain}CreateIn(name="", <other required fields>)

    def test_name_too_long_rejected(self):
        """Test that name exceeding max length is rejected (if name field exists)."""
        with pytest.raises(ValidationError):
            {Domain}CreateIn(name="x" * 256, <other required fields>)

    def test_each_valid_<enum_field>(self):
        """Test each valid value for enum-like fields."""
        for val in (<valid values tuple>):
            data = {Domain}CreateIn(<required fields>, <enum_field>=val)
            assert data.<enum_field> == val


class Test{Domain}UpdateIn:
    def test_all_none_by_default(self):
        """Test that all fields default to None (partial update)."""
        data = {Domain}UpdateIn()
        assert data.<field> is None
        # Assert all fields are None

    def test_partial_update(self):
        """Test partial update with subset of fields."""
        data = {Domain}UpdateIn(<subset of fields>)
        assert data.<set_field> == <value>
        assert data.<unset_field> is None

    def test_invalid_<field>_rejected(self):
        """Test that invalid values are rejected in updates too."""
        with pytest.raises(ValidationError):
            {Domain}UpdateIn(<field>=<invalid value>)
```

Rules:
- Test each validation constraint (min_length, max_length, pattern, etc.)
- Test default values are applied correctly
- Test all valid enum values individually
- Test `UpdateIn` accepts empty (all-None) input
- Test `UpdateIn` partial updates
- No database or async needed -- these are pure Pydantic tests

### 12. `tests/integration/domain/test_{domains}.py`

Follow the exact pattern from `tests/integration/domain/test_accounts.py`:

```python
"""Integration tests for {domain} CRUD endpoints."""

import pytest


@pytest.mark.integration
async def test_create_{domain}(integration_client):
    """POST /{domains} creates a new {domain} and returns 201."""
    resp = await integration_client.post("/{domains}", json={
        <valid create payload>
    })
    assert resp.status_code == 201
    body = resp.json()
    assert body[<field>] == <expected>
    assert "id" in body
    assert "created_at" in body


@pytest.mark.integration
async def test_list_{domains}(integration_client):
    """GET /{domains} returns paginated list including seeded {domain}."""
    resp = await integration_client.get("/{domains}")
    assert resp.status_code == 200
    body = resp.json()
    assert "items" in body
    assert body["total"] >= 1
    assert body["items"][0][<identifying_field>] == <seeded_value>


@pytest.mark.integration
async def test_get_{domain}_by_id(integration_client, {domain}_id):
    """GET /{domains}/{{id}} returns the specific {domain}."""
    resp = await integration_client.get(f"/{domains}/{{domain}_id}")
    assert resp.status_code == 200
    assert resp.json()["id"] == {domain}_id


@pytest.mark.integration
async def test_update_{domain}(integration_client, {domain}_id):
    """PUT /{domains}/{{id}} updates fields and returns the updated {domain}."""
    resp = await integration_client.put(f"/{domains}/{{domain}_id}", json={
        <partial update payload>
    })
    assert resp.status_code == 200
    body = resp.json()
    assert body[<updated_field>] == <new_value>


@pytest.mark.integration
async def test_delete_{domain}(integration_client, {domain}_id):
    """DELETE /{domains}/{{id}} soft-deletes and returns 204."""
    resp = await integration_client.delete(f"/{domains}/{{domain}_id}")
    assert resp.status_code == 204

    # Should no longer appear in list (soft-deleted)
    resp = await integration_client.get("/{domains}")
    ids = [item["id"] for item in resp.json()["items"]]
    assert {domain}_id not in ids


@pytest.mark.integration
async def test_create_{domain}_invalid_<field>(integration_client):
    """POST /{domains} with invalid <field> returns 422."""
    resp = await integration_client.post("/{domains}", json={
        <payload with invalid field value>
    })
    assert resp.status_code == 422
```

Rules:
- Every test function is `async` and marked `@pytest.mark.integration`
- Use `integration_client` fixture (from `tests/conftest.py`)
- Use `{domain}_id` fixture for get/update/delete (from domain conftest)
- Test all five CRUD operations: create, list, get-by-id, update, delete
- Test at least one validation error case (422)
- Delete test verifies soft-delete by checking the item is absent from list

### 13. Update `tests/integration/domain/conftest.py`

Add seed data for the new domain if needed. Make these changes:

1. Import the new model at the top:
```python
from src.{domain}.models import {Domain}
```

2. Inside the `domain_test_data` fixture, add a seed record after existing seeds:
```python
    # {Domain}
    {domain} = {Domain}(
        <fields with test values>,
        tenant_id=tenant.id,
    )
    _test_session.add({domain})
    await _test_session.flush()
```

3. Add `{domain}_id` to the returned dict:
```python
    return {
        ...existing keys...,
        "{domain}_id": {domain}.id,
    }
```

4. Add a fixture for `{domain}_id`:
```python
@pytest.fixture
def {domain}_id(domain_test_data):
    return domain_test_data["{domain}_id"]
```

## Verification

After generating all files and making all edits:

### Run unit tests
```bash
cd backend && uv run pytest tests/unit/{domain}/ -v
```

All schema unit tests must pass. Fix any failures before proceeding.

### Run integration tests (requires running database)
```bash
cd backend && uv run pytest tests/integration/domain/test_{domains}.py -v -m integration
```

If the database is not running, inform the user that integration tests require:
```bash
make up  # from project root, or docker compose up db
```

### Run linting
```bash
cd backend && uv run ruff check src/{domain}/ tests/unit/{domain}/
cd backend && uv run ruff format --check src/{domain}/ tests/unit/{domain}/
```

Fix any linting or formatting issues.

## Checklist

Before reporting completion, verify:

- [ ] `src/{domain}/__init__.py` exists (empty)
- [ ] `src/{domain}/models.py` — model extends `TenantableBase`
- [ ] `src/{domain}/schemas.py` — `CreateIn`, `UpdateIn`, `Out` schemas
- [ ] `src/{domain}/repositories.py` — repository extends `TenantableRepository`
- [ ] `src/{domain}/dependencies.py` — `FilterSet` with appropriate fields
- [ ] `src/{domain}/exceptions.py` — `{Domain}NotFound` exception
- [ ] `src/{domain}/router.py` — full CRUD router with pagination and filtering
- [ ] `src/main.py` — router imported and registered
- [ ] `src/unit_of_work.py` — repository import, `_{domains}` field, lazy property added
- [ ] `tests/unit/{domain}/__init__.py` exists (empty)
- [ ] `tests/unit/{domain}/test_{domain}_schemas.py` — schema validation tests
- [ ] `tests/integration/domain/test_{domains}.py` — CRUD endpoint tests
- [ ] `tests/integration/domain/conftest.py` — seed data and `{domain}_id` fixture
- [ ] Unit tests pass: `uv run pytest tests/unit/{domain}/ -v`
- [ ] Linting passes: `uv run ruff check src/{domain}/`
