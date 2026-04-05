"""Data privacy service for GDPR compliance operations."""

import csv
import io
import logging
import zipfile
from datetime import UTC, date, datetime
from typing import Optional

from sqlalchemy import delete
from src.audit.constants import AuditAction
from src.audit.schemas import AuditEventIn
from src.audit.service import log_audit_event
from src.auth.models import AuthRefreshToken, AuthUser, UserSetting
from src.budget_allocation.models import Budget
from src.category.models import Category, CategoryGroup
from src.account.schemas import AccountOut
from src.auth.schemas import UserOut, UserSettingOut
from src.budget_allocation.schemas import BudgetOut
from src.category.schemas import CategoryGroupOut
from src.data_privacy.exceptions import ErasurePasswordMismatch
from src.data_privacy.schemas import ExportCategories, ExportProfile
from src.interfaces import IUnitOfWork
from src.notification.schemas import NotificationOut
from src.recurrent.schemas import RecurrentTransactionOut
from src.notification.models import Notification
from src.recurrent.models import RecurrentPayment, RecurrentTransaction
from src.tenant.models import Tenant, TenantInvitation
from src.transaction.models import Transaction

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
    session = uow.auth_users._session  # noqa: SLF001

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
    # 1. RecurrentPayments (depends on Transaction + RecurrentTransaction)
    await session.execute(
        delete(RecurrentPayment).where(RecurrentPayment.tenant_id == tenant_id)
    )

    # 2. Transactions (depends on Account, Category, RecurrentTransaction)
    await session.execute(delete(Transaction).where(Transaction.tenant_id == tenant_id))

    # 3. Budgets (depends on Category)
    await session.execute(delete(Budget).where(Budget.tenant_id == tenant_id))

    # 4. RecurrentTransactions (depends on Category, Account)
    await session.execute(
        delete(RecurrentTransaction).where(RecurrentTransaction.tenant_id == tenant_id)
    )

    # 5. Categories (depends on CategoryGroup)
    await session.execute(delete(Category).where(Category.tenant_id == tenant_id))

    # 6. CategoryGroups
    await session.execute(
        delete(CategoryGroup).where(CategoryGroup.tenant_id == tenant_id)
    )

    # 7. Accounts (referenced by Transaction — already deleted above)
    from src.account.models import Account

    await session.execute(delete(Account).where(Account.tenant_id == tenant_id))

    # 8. TenantInvitations
    await session.execute(
        delete(TenantInvitation).where(TenantInvitation.tenant_id == tenant_id)
    )

    # 9. Notifications
    await session.execute(
        delete(Notification).where(Notification.tenant_id == tenant_id)
    )

    # Hard delete user-scoped data
    # 10. UserSettings
    await session.execute(delete(UserSetting).where(UserSetting.user_id == user_id))

    # 11. RefreshTokens
    await session.execute(
        delete(AuthRefreshToken).where(AuthRefreshToken.user_id == user_id)
    )

    # 12. AuthUser
    await session.execute(delete(AuthUser).where(AuthUser.id == user_id))

    # 13. Delete tenant if no more members
    from sqlalchemy import func, select

    remaining_users = await session.execute(
        select(func.count()).where(AuthUser.tenant_id == tenant_id)
    )
    if remaining_users.scalar_one() == 0:
        await session.execute(delete(Tenant).where(Tenant.id == tenant_id))

    await session.flush()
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

    all_results = PaginationParams(page=1, page_size=10000)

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

    budgets_result = await uow.budgets.find_all(pagination=all_results)
    budgets = [
        BudgetOut.model_validate(b, from_attributes=True)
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
