"""Data privacy service for GDPR compliance operations."""

import csv
import io
import json
import logging
import zipfile
from datetime import UTC, date, datetime
from typing import Any, Optional

from sqlalchemy import delete
from src.audit.constants import AuditAction
from src.audit.schemas import AuditEventIn
from src.audit.service import log_audit_event
from src.auth.models import AuthRefreshToken, AuthUser, UserSetting
from src.budget_allocation.models import Budget
from src.category.models import Category, CategoryGroup
from src.data_privacy.exceptions import ErasurePasswordMismatch
from src.interfaces import IUnitOfWork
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


def _json_serial(obj: Any) -> str:
    """JSON serializer for objects not serializable by default."""
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    raise TypeError(f"Type {type(obj)} not serializable")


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

    # Gather data from all domains
    user = await uow.auth_users.get_by_id(user_id)
    settings = await uow.user_settings.find_one(
        filters=[],
    )

    # Profile
    profile = {
        "fullname": user.fullname,
        "email": user.email,
        "tenant_id": user.tenant_id,
        "created_at": user.created_at,
        "settings": {
            "language": settings.language if settings else "en",
            "budget_name": settings.budget_name if settings else "Cashu",
            "primary_currency": settings.primary_currency if settings else "USD",
            "supported_currencies": settings.supported_currencies if settings else [],
            "theme": settings.theme if settings else "system",
            "base_income": settings.base_income if settings else "expected",
        }
        if settings
        else None,
    }

    # Accounts
    accounts_result = await uow.accounts.find_all(pagination=all_results)
    accounts = [
        {
            "name": a.name,
            "type": a.type,
            "balance": float(a.balance),
            "currency": a.currency,
            "status": a.status,
            "created_at": a.created_at,
        }
        for a in accounts_result.items
    ]

    # Categories and groups
    groups_result = await uow.category_groups.find_all(pagination=all_results)
    categories_result = await uow.categories.find_all(pagination=all_results)
    categories = [
        {
            "name": c.name,
            "group": c.category_group.name if c.category_group else None,
            "treat_as_income": c.treat_as_income,
            "hidden": c.hidden,
        }
        for c in categories_result.items
    ]
    category_groups = [
        {
            "name": g.name,
            "treat_as_income": g.treat_as_income,
            "hidden": g.hidden,
        }
        for g in groups_result.items
    ]

    # Budgets
    budgets_result = await uow.budgets.find_all(pagination=all_results)
    budgets = [
        {
            "month": b.month,
            "budgeted": float(b.budgeted),
            "category": b.category.name if b.category else None,
        }
        for b in budgets_result.items
    ]

    # Recurrent transactions
    recurrents_result = await uow.recurrent_transactions.find_all(
        pagination=all_results
    )
    recurrents = [
        {
            "merchant": r.merchant,
            "cadence": r.cadence,
            "expected_amount": float(r.expected_amount),
            "currency": r.currency,
            "status": r.status,
            "start_date": r.start_date,
            "end_date": r.end_date,
            "category": r.category.name if r.category else None,
            "account": r.account.name if r.account else None,
        }
        for r in recurrents_result.items
    ]

    # Transactions as CSV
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

    # Notifications
    notifications_result = await uow.notifications.find_all(pagination=all_results)
    notifications = [
        {
            "title": n.title,
            "message": n.message,
            "category": n.category,
            "type": n.type,
            "is_read": n.is_read,
            "created_at": n.created_at,
        }
        for n in notifications_result.items
    ]

    # Build ZIP
    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("profile.json", json.dumps(profile, default=_json_serial, indent=2))
        zf.writestr(
            "accounts.json", json.dumps(accounts, default=_json_serial, indent=2)
        )
        zf.writestr(
            "categories.json",
            json.dumps(
                {"groups": category_groups, "categories": categories},
                default=_json_serial,
                indent=2,
            ),
        )
        zf.writestr("budgets.json", json.dumps(budgets, default=_json_serial, indent=2))
        zf.writestr(
            "recurrents.json", json.dumps(recurrents, default=_json_serial, indent=2)
        )
        zf.writestr("transactions.csv", txn_csv_buf.getvalue())
        zf.writestr(
            "notifications.json",
            json.dumps(notifications, default=_json_serial, indent=2),
        )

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
