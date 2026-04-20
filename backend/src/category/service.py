"""Category domain business logic."""

from src.category.schemas import (
    CategoryCreateIn,
    CategoryGroupCreateIn,
    CategoryGroupUpdateIn,
    CategoryUpdateIn,
)
from src.constants import BRACKET_OPERATORS
from src.interfaces import IUnitOfWork
from src.schemas import QueryFilter


def _group_filter(group_id: int) -> list[QueryFilter]:
    return [
        QueryFilter(
            field_name="category_group_id",
            operation=BRACKET_OPERATORS["[eq]"],
            value=group_id,
        )
    ]


async def create_category(data: CategoryCreateIn, uow: IUnitOfWork):
    """Create a category."""
    return await uow.categories.create(**data.model_dump())


async def update_category(category_id: int, data: CategoryUpdateIn, uow: IUnitOfWork):
    """Update a category and clear any stale rollover snapshots."""
    from src.budget_allocation.service import invalidate_carryover_for_categories

    category = await uow.categories.update_by_id(
        category_id, **data.model_dump(exclude_unset=True)
    )

    rollover_sensitive_fields = {
        "rollover_type",
        "rollover_start_month",
        "hidden",
        "treat_as_income",
        "category_group_id",
    }
    if rollover_sensitive_fields & data.model_fields_set:
        await invalidate_carryover_for_categories(uow, [category.id])

    return category


async def delete_category(category_id: int, uow: IUnitOfWork):
    """Delete a category and drop derived rollover snapshots."""
    from src.budget_allocation.service import invalidate_carryover_for_categories

    category = await uow.categories.get_by_id(category_id)
    await invalidate_carryover_for_categories(uow, [category.id])
    await uow.categories.delete_by_id(category_id)
    return category


async def create_category_group(data: CategoryGroupCreateIn, uow: IUnitOfWork):
    """Create a category group."""
    return await uow.category_groups.create(**data.model_dump())


async def update_category_group(
    group_id: int, data: CategoryGroupUpdateIn, uow: IUnitOfWork
):
    """Update a category group and invalidate affected member snapshots."""
    from src.budget_allocation.service import invalidate_carryover_for_categories

    group = await uow.category_groups.update_by_id(
        group_id, **data.model_dump(exclude_unset=True)
    )
    if {"hidden", "treat_as_income"} & data.model_fields_set:
        categories = await uow.categories.find_all(filters=_group_filter(group_id))
        await invalidate_carryover_for_categories(
            uow, [category.id for category in categories.items]
        )
    return group


async def delete_category_group(group_id: int, uow: IUnitOfWork):
    """Delete a category group and invalidate member category snapshots."""
    from src.budget_allocation.service import invalidate_carryover_for_categories

    categories = await uow.categories.find_all(filters=_group_filter(group_id))
    await invalidate_carryover_for_categories(
        uow, [category.id for category in categories.items]
    )
    group = await uow.category_groups.get_by_id(group_id)
    await uow.category_groups.delete_by_id(group_id)
    return group
