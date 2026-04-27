"""Data privacy service for GDPR compliance operations."""

import csv
import io
import logging
import zipfile
from datetime import UTC, date, datetime
from typing import Optional

from src.account.schemas import AccountOut
from src.audit.constants import AuditAction
from src.audit.schemas import AuditEventIn
from src.audit.service import log_audit_event
from src.auth.schemas import UserOut, UserSettingOut
from src.budget.schemas import BudgetOut
from src.category.schemas import CategoryGroupOut
from src.data_privacy.exceptions import ErasurePasswordMismatch
from src.data_privacy.schemas import ExportCategories, ExportProfile
from src.interfaces import IUnitOfWork
from src.notification.schemas import NotificationOut
from src.recurrent.schemas import RecurrentTransactionOut

logger = logging.getLogger(__name__)


async def erase_user_data(
    user_id: int,
    password: str,
    uow: IUnitOfWork,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> None:
    """Permanently delete all personal data for a user (GDPR Art. 17).

    Hard deletes all tenant-scoped data in FK order, then user-scoped data,
    then the user record itself. If the user is the sole member of their
    tenant, the tenant is also deleted.

    Requires password re-entry for confirmation.
    """
    # Verify identity
    user = await uow.auth_users.get_by_id(user_id)
    if not user.check_password(password):
        raise ErasurePasswordMismatch()

    tenant_id = user.tenant_id

    # Log audit event BEFORE deletion (with anonymized reference)
    await log_audit_event(
        uow,
        AuditEventIn(
            action=AuditAction.DATA_ERASURE,
            resource_type="user",
            user_id=user_id,
            tenant_id=tenant_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"erasure_requested_at": datetime.now(UTC).isoformat()},
        ),
    )

    # Hard delete all tenant-scoped data in FK dependency order
    await uow.recurrent_payments.hard_delete_all()
    await uow.transactions.hard_delete_all()
    await uow.budget_category_allocations.hard_delete_all()
    await uow.budget_categories.hard_delete_all()
    await uow.budget_periods.hard_delete_all()
    await uow.budgets.hard_delete_all()
    await uow.recurrent_transactions.hard_delete_all()
    await uow.categories.hard_delete_all()
    await uow.category_groups.hard_delete_all()
    await uow.accounts.hard_delete_all()
    await uow.tenant_invitations.hard_delete_all()
    await uow.notifications.hard_delete_all()

    # Hard delete user-scoped data
    await uow.user_settings.hard_delete_by_user_id(user_id)
    await uow.auth_refresh_tokens.hard_delete_by_user_id(user_id)
    await uow.auth_users.hard_delete_by_id(user_id)

    # Delete tenant if no more members
    if await uow.auth_users.count_by_tenant(tenant_id) == 0:
        await uow.tenants.hard_delete_by_id(tenant_id)

    logger.info("GDPR erasure completed for tenant_id=%s", tenant_id)


async def export_user_data(
    user_id: int,
    uow: IUnitOfWork,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> bytes:
    """Export all personal data as a ZIP archive (GDPR Art. 20).

    Returns a bytes object containing a ZIP file with JSON/CSV files
    for every data domain the user owns.
    """
    from src.pagination import PaginationParams

    all_results = PaginationParams(page=-1)

    # Gather data from all domains using existing schemas
    user = await uow.auth_users.get_by_id(user_id)
    user_out = UserOut.model_validate(user, from_attributes=True)
    settings = await uow.user_settings.find_one(filters=[])
    settings_out = (
        UserSettingOut.model_validate(settings, from_attributes=True)
        if settings
        else None
    )
    profile = ExportProfile(user=user_out, settings=settings_out)

    accounts_result = await uow.accounts.find_all(pagination=all_results)
    accounts = [
        AccountOut.model_validate(a, from_attributes=True)
        for a in accounts_result.items
    ]

    groups_result = await uow.category_groups.find_all(pagination=all_results)
    categories_export = ExportCategories(
        groups=[
            CategoryGroupOut.model_validate(g, from_attributes=True)
            for g in groups_result.items
        ],
    )

    budgets_result = await uow.budget_category_allocations.find_all(
        pagination=all_results
    )
    budgets = [
        BudgetOut(
            id=b.id,
            month=b.budget_period.period_start,
            budgeted=float(b.budgeted),
            activity=float(b.activity),
            category_id=b.budget_category.category_id,
            created_at=b.created_at,
            updated_at=b.updated_at,
        )
        for b in budgets_result.items
    ]

    recurrents_result = await uow.recurrent_transactions.find_all(
        pagination=all_results
    )
    recurrents = [
        RecurrentTransactionOut.model_validate(r, from_attributes=True)
        for r in recurrents_result.items
    ]

    # Transactions as CSV (flat row output)
    txn_result = await uow.transactions.find_all(
        pagination=all_results, sort_by="date", sort_order="desc"
    )
    txn_csv_buf = io.StringIO()
    writer = csv.writer(txn_csv_buf)
    writer.writerow(
        ["date", "payee", "amount", "currency", "category", "account", "notes"]
    )
    for tx in txn_result.items:
        writer.writerow(
            [
                tx.date.isoformat() if isinstance(tx.date, date) else tx.date,
                tx.payee,
                float(tx.amount),
                tx.currency,
                tx.category.name if tx.category else "",
                tx.account.name if tx.account else "",
                tx.notes or "",
            ]
        )

    notifications_result = await uow.notifications.find_all(pagination=all_results)
    notifications = [
        NotificationOut.model_validate(n, from_attributes=True)
        for n in notifications_result.items
    ]

    # Build ZIP using Pydantic's model_dump_json for serialization
    def _dump(model_or_list):
        """Serialize a Pydantic model or list of models to JSON string."""
        if isinstance(model_or_list, list):
            return f"[{', '.join(m.model_dump_json(indent=2) for m in model_or_list)}]"
        return model_or_list.model_dump_json(indent=2)

    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("profile.json", _dump(profile))
        zf.writestr("accounts.json", _dump(accounts))
        zf.writestr("categories.json", _dump(categories_export))
        zf.writestr("budgets.json", _dump(budgets))
        zf.writestr("recurrents.json", _dump(recurrents))
        zf.writestr("transactions.csv", txn_csv_buf.getvalue())
        zf.writestr("notifications.json", _dump(notifications))

    # Log the export event
    await log_audit_event(
        uow,
        AuditEventIn(
            action=AuditAction.DATA_EXPORT,
            resource_type="user",
            user_id=user_id,
            tenant_id=user.tenant_id,
            ip_address=ip_address,
            user_agent=user_agent,
        ),
    )

    zip_buf.seek(0)
    return zip_buf.getvalue()
