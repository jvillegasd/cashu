"""Budget domain API endpoints."""

from typing import Annotated, List

from fastapi import APIRouter, Depends, status
from src.budget.dependencies import (
    AccountFilterSet,
    BudgetFilterSet,
    CategoryFilterSet,
    CategoryGroupFilterSet,
    RecurrentTransactionFilterSet,
    TransactionFilterSet,
)
from src.budget.schemas import (
    AccountCreateIn,
    AccountOut,
    AccountUpdateIn,
    BudgetCopyIn,
    BudgetCreateIn,
    BudgetOut,
    BudgetUpdateIn,
    CategoryCreateIn,
    CategoryGroupCreateIn,
    CategoryGroupOut,
    CategoryGroupUpdateIn,
    CategoryOut,
    CategoryUpdateIn,
    RecurrentTransactionCreateIn,
    RecurrentTransactionOut,
    RecurrentTransactionUpdateIn,
    TransactionCreateIn,
    TransactionOut,
    TransactionUpdateIn,
)
from src.dependencies import (
    PaginationDependency,
    TenantableUnitOfWorkDependency,
    get_filters_with_filter_set,
)
from src.pagination import PaginationResponse
from src.schemas import QueryFilter

# Filter dependencies
AccountFiltersDep = Annotated[
    list[QueryFilter], Depends(get_filters_with_filter_set(AccountFilterSet))
]
CategoryFiltersDep = Annotated[
    list[QueryFilter], Depends(get_filters_with_filter_set(CategoryFilterSet))
]
CategoryGroupFiltersDep = Annotated[
    list[QueryFilter], Depends(get_filters_with_filter_set(CategoryGroupFilterSet))
]
TransactionFiltersDep = Annotated[
    list[QueryFilter], Depends(get_filters_with_filter_set(TransactionFilterSet))
]
RecurrentTransactionFiltersDep = Annotated[
    list[QueryFilter], Depends(get_filters_with_filter_set(RecurrentTransactionFilterSet))
]
BudgetFiltersDep = Annotated[
    list[QueryFilter], Depends(get_filters_with_filter_set(BudgetFilterSet))
]


# ─── Accounts ───

account_router = APIRouter(prefix="/accounts", tags=["Accounts"])


@account_router.get("", response_model=PaginationResponse[AccountOut])
async def list_accounts(
    uow: TenantableUnitOfWorkDependency,
    pagination: PaginationDependency,
    filters: AccountFiltersDep,
):
    result = await uow.accounts.find_all(
        filters=filters,
        pagination=pagination,
        sort_by=pagination.sort_by,
        sort_order=pagination.sort_order,
    )
    return PaginationResponse.from_pagination_result(result, [AccountOut.model_validate(i, from_attributes=True) for i in result.items])


@account_router.post("", status_code=status.HTTP_201_CREATED, response_model=AccountOut)
async def create_account(
    data: AccountCreateIn,
    uow: TenantableUnitOfWorkDependency,
):
    account = await uow.accounts.create(**data.model_dump())
    return AccountOut.model_validate(account, from_attributes=True)


@account_router.get("/{account_id}", response_model=AccountOut)
async def get_account(
    account_id: int,
    uow: TenantableUnitOfWorkDependency,
):
    account = await uow.accounts.get_by_id(account_id)
    return AccountOut.model_validate(account, from_attributes=True)


@account_router.put("/{account_id}", response_model=AccountOut)
async def update_account(
    account_id: int,
    data: AccountUpdateIn,
    uow: TenantableUnitOfWorkDependency,
):
    account = await uow.accounts.update_by_id(
        account_id, **data.model_dump(exclude_unset=True)
    )
    return AccountOut.model_validate(account, from_attributes=True)


@account_router.delete("/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_account(
    account_id: int,
    uow: TenantableUnitOfWorkDependency,
):
    await uow.accounts.delete_by_id(account_id)


# ─── Category Groups ───

category_group_router = APIRouter(prefix="/category-groups", tags=["Categories"])


@category_group_router.get("", response_model=PaginationResponse[CategoryGroupOut])
async def list_category_groups(
    uow: TenantableUnitOfWorkDependency,
    pagination: PaginationDependency,
    filters: CategoryGroupFiltersDep,
):
    result = await uow.category_groups.find_all(
        filters=filters,
        pagination=pagination,
        sort_by=pagination.sort_by,
        sort_order=pagination.sort_order,
    )
    return PaginationResponse.from_pagination_result(result, [CategoryGroupOut.model_validate(i, from_attributes=True) for i in result.items])


@category_group_router.post("", status_code=status.HTTP_201_CREATED, response_model=CategoryGroupOut)
async def create_category_group(
    data: CategoryGroupCreateIn,
    uow: TenantableUnitOfWorkDependency,
):
    group = await uow.category_groups.create(**data.model_dump())
    return CategoryGroupOut.model_validate(group, from_attributes=True)


@category_group_router.get("/{group_id}", response_model=CategoryGroupOut)
async def get_category_group(
    group_id: int,
    uow: TenantableUnitOfWorkDependency,
):
    group = await uow.category_groups.get_by_id(group_id)
    return CategoryGroupOut.model_validate(group, from_attributes=True)


@category_group_router.put("/{group_id}", response_model=CategoryGroupOut)
async def update_category_group(
    group_id: int,
    data: CategoryGroupUpdateIn,
    uow: TenantableUnitOfWorkDependency,
):
    group = await uow.category_groups.update_by_id(
        group_id, **data.model_dump(exclude_unset=True)
    )
    return CategoryGroupOut.model_validate(group, from_attributes=True)


@category_group_router.delete("/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category_group(
    group_id: int,
    uow: TenantableUnitOfWorkDependency,
):
    await uow.category_groups.delete_by_id(group_id)


# ─── Categories ───

category_router = APIRouter(prefix="/categories", tags=["Categories"])


@category_router.get("", response_model=PaginationResponse[CategoryOut])
async def list_categories(
    uow: TenantableUnitOfWorkDependency,
    pagination: PaginationDependency,
    filters: CategoryFiltersDep,
):
    result = await uow.categories.find_all(
        filters=filters,
        pagination=pagination,
        sort_by=pagination.sort_by,
        sort_order=pagination.sort_order,
    )
    return PaginationResponse.from_pagination_result(result, [CategoryOut.model_validate(i, from_attributes=True) for i in result.items])


@category_router.post("", status_code=status.HTTP_201_CREATED, response_model=CategoryOut)
async def create_category(
    data: CategoryCreateIn,
    uow: TenantableUnitOfWorkDependency,
):
    category = await uow.categories.create(**data.model_dump())
    return CategoryOut.model_validate(category, from_attributes=True)


@category_router.get("/{category_id}", response_model=CategoryOut)
async def get_category(
    category_id: int,
    uow: TenantableUnitOfWorkDependency,
):
    category = await uow.categories.get_by_id(category_id)
    return CategoryOut.model_validate(category, from_attributes=True)


@category_router.put("/{category_id}", response_model=CategoryOut)
async def update_category(
    category_id: int,
    data: CategoryUpdateIn,
    uow: TenantableUnitOfWorkDependency,
):
    category = await uow.categories.update_by_id(
        category_id, **data.model_dump(exclude_unset=True)
    )
    return CategoryOut.model_validate(category, from_attributes=True)


@category_router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(
    category_id: int,
    uow: TenantableUnitOfWorkDependency,
):
    await uow.categories.delete_by_id(category_id)


# ─── Transactions ───

transaction_router = APIRouter(prefix="/transactions", tags=["Transactions"])


@transaction_router.get("", response_model=PaginationResponse[TransactionOut])
async def list_transactions(
    uow: TenantableUnitOfWorkDependency,
    pagination: PaginationDependency,
    filters: TransactionFiltersDep,
):
    result = await uow.transactions.find_all(
        filters=filters,
        pagination=pagination,
        sort_by=pagination.sort_by or "date",
        sort_order=pagination.sort_order,
    )
    return PaginationResponse.from_pagination_result(result, [TransactionOut.model_validate(i, from_attributes=True) for i in result.items])


@transaction_router.post("", status_code=status.HTTP_201_CREATED, response_model=TransactionOut)
async def create_transaction(
    data: TransactionCreateIn,
    uow: TenantableUnitOfWorkDependency,
):
    transaction = await uow.transactions.create(**data.model_dump())
    return TransactionOut.model_validate(transaction, from_attributes=True)


@transaction_router.get("/{transaction_id}", response_model=TransactionOut)
async def get_transaction(
    transaction_id: int,
    uow: TenantableUnitOfWorkDependency,
):
    transaction = await uow.transactions.get_by_id(transaction_id)
    return TransactionOut.model_validate(transaction, from_attributes=True)


@transaction_router.put("/{transaction_id}", response_model=TransactionOut)
async def update_transaction(
    transaction_id: int,
    data: TransactionUpdateIn,
    uow: TenantableUnitOfWorkDependency,
):
    transaction = await uow.transactions.update_by_id(
        transaction_id, **data.model_dump(exclude_unset=True)
    )
    return TransactionOut.model_validate(transaction, from_attributes=True)


@transaction_router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_transaction(
    transaction_id: int,
    uow: TenantableUnitOfWorkDependency,
):
    await uow.transactions.delete_by_id(transaction_id)


# ─── Recurrent Transactions ───

recurrent_router = APIRouter(prefix="/recurrent-transactions", tags=["Recurrent Transactions"])


@recurrent_router.get("", response_model=PaginationResponse[RecurrentTransactionOut])
async def list_recurrent_transactions(
    uow: TenantableUnitOfWorkDependency,
    pagination: PaginationDependency,
    filters: RecurrentTransactionFiltersDep,
):
    result = await uow.recurrent_transactions.find_all(
        filters=filters,
        pagination=pagination,
        sort_by=pagination.sort_by or "next_billing_date",
        sort_order=pagination.sort_order,
    )
    return PaginationResponse.from_pagination_result(result, [RecurrentTransactionOut.model_validate(i, from_attributes=True) for i in result.items])


@recurrent_router.post("", status_code=status.HTTP_201_CREATED, response_model=RecurrentTransactionOut)
async def create_recurrent_transaction(
    data: RecurrentTransactionCreateIn,
    uow: TenantableUnitOfWorkDependency,
):
    recurrent = await uow.recurrent_transactions.create(**data.model_dump())
    return RecurrentTransactionOut.model_validate(recurrent, from_attributes=True)


@recurrent_router.get("/{recurrent_id}", response_model=RecurrentTransactionOut)
async def get_recurrent_transaction(
    recurrent_id: int,
    uow: TenantableUnitOfWorkDependency,
):
    recurrent = await uow.recurrent_transactions.get_by_id(recurrent_id)
    return RecurrentTransactionOut.model_validate(recurrent, from_attributes=True)


@recurrent_router.put("/{recurrent_id}", response_model=RecurrentTransactionOut)
async def update_recurrent_transaction(
    recurrent_id: int,
    data: RecurrentTransactionUpdateIn,
    uow: TenantableUnitOfWorkDependency,
):
    recurrent = await uow.recurrent_transactions.update_by_id(
        recurrent_id, **data.model_dump(exclude_unset=True)
    )
    return RecurrentTransactionOut.model_validate(recurrent, from_attributes=True)


@recurrent_router.delete("/{recurrent_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_recurrent_transaction(
    recurrent_id: int,
    uow: TenantableUnitOfWorkDependency,
):
    await uow.recurrent_transactions.delete_by_id(recurrent_id)


# ─── Budgets ───

budget_router = APIRouter(prefix="/budgets", tags=["Budgets"])


@budget_router.get("", response_model=PaginationResponse[BudgetOut])
async def list_budgets(
    uow: TenantableUnitOfWorkDependency,
    pagination: PaginationDependency,
    filters: BudgetFiltersDep,
):
    result = await uow.budgets.find_all(
        filters=filters,
        pagination=pagination,
        sort_by=pagination.sort_by or "month",
        sort_order=pagination.sort_order,
    )
    return PaginationResponse.from_pagination_result(result, [BudgetOut.model_validate(i, from_attributes=True) for i in result.items])


@budget_router.post("", status_code=status.HTTP_201_CREATED, response_model=BudgetOut)
async def create_budget(
    data: BudgetCreateIn,
    uow: TenantableUnitOfWorkDependency,
):
    budget = await uow.budgets.create(**data.model_dump())
    return BudgetOut.model_validate(budget, from_attributes=True)


@budget_router.put("/{budget_id}", response_model=BudgetOut)
async def update_budget(
    budget_id: int,
    data: BudgetUpdateIn,
    uow: TenantableUnitOfWorkDependency,
):
    budget = await uow.budgets.update_by_id(
        budget_id, **data.model_dump(exclude_unset=True)
    )
    return BudgetOut.model_validate(budget, from_attributes=True)


@budget_router.post("/copy", response_model=List[BudgetOut])
async def copy_budget(
    data: BudgetCopyIn,
    uow: TenantableUnitOfWorkDependency,
):
    from src.budget import service

    return await service.copy_budget(data, uow)


@budget_router.delete("/{budget_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_budget(
    budget_id: int,
    uow: TenantableUnitOfWorkDependency,
):
    await uow.budgets.delete_by_id(budget_id)
