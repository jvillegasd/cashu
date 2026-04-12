"""Transaction domain API endpoints."""

import codecs
import csv
import io
from datetime import date
from typing import Optional

from fastapi import APIRouter, File, Form, UploadFile, status
from fastapi.responses import StreamingResponse
from src.account.exceptions import AccountClosed
from src.account.service import recalculate_balance
from src.audit.constants import AuditAction, AuditResource
from src.audit.context import AuditContextDependency
from src.audit.service import log_audit_event
from src.dependencies import (
    PaginationDependency,
    TenantableUnitOfWorkDependency,
)
from src.pagination import PaginationParams, PaginationResponse
from src.recurrent.service import create_payment, delete_payment_by_transaction
from src.transaction.constants import ALLOWED_CSV_CONTENT_TYPES, MAX_CSV_UPLOAD_SIZE
from src.transaction.dependencies import (
    TransactionFiltersDep,
    require_create_transaction,
    require_delete_transaction,
    require_export_transaction,
    require_import_transaction,
    require_read_transaction,
    require_update_transaction,
)
from src.transaction.exceptions import (
    FileTooLarge,
    InvalidCSVFormat,
    InvalidEncoding,
    UnsupportedFileType,
)
from src.transaction.schemas import (
    ImportResult,
    TransactionCreateIn,
    TransactionOut,
    TransactionUpdateIn,
)
from src.transaction.service import attach_exchange_rate, import_transactions_from_csv

router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.get(
    "",
    response_model=PaginationResponse[TransactionOut],
    dependencies=[require_read_transaction],
)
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
    return PaginationResponse.from_pagination_result(
        result,
        [TransactionOut.model_validate(i, from_attributes=True) for i in result.items],
    )


@router.get("/export", dependencies=[require_export_transaction])
async def export_transactions(
    uow: TenantableUnitOfWorkDependency,
    filters: TransactionFiltersDep,
):
    result = await uow.transactions.find_all(
        filters=filters,
        pagination=PaginationParams(page=-1),
        sort_by="date",
        sort_order="desc",
    )

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        ["date", "payee", "amount", "currency", "category", "account", "notes"]
    )
    for tx in result.items:
        writer.writerow(
            [
                tx.date.isoformat() if isinstance(tx.date, date) else tx.date,
                tx.payee,
                tx.amount,
                tx.currency,
                tx.category.name if tx.category else "",
                tx.account.name if tx.account else "",
                tx.notes,
            ]
        )

    buf.seek(0)
    filename = f"transactions-{date.today().isoformat()}.csv"
    return StreamingResponse(
        buf,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post(
    "/import",
    response_model=ImportResult,
    dependencies=[require_import_transaction],
)
async def import_transactions(
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
    file: UploadFile = File(...),
    account_id: int = Form(...),
    delimiter: str = Form(default=","),
    currency_override: Optional[str] = Form(default=None),
    encoding: str = Form(default="utf-8"),
):
    # Validate file type
    if file.content_type and file.content_type not in ALLOWED_CSV_CONTENT_TYPES:
        raise UnsupportedFileType()

    # Validate delimiter
    if len(delimiter) != 1:
        raise InvalidCSVFormat("Delimiter must be a single character")

    # Validate encoding
    try:
        codecs.lookup(encoding)
    except LookupError:
        raise InvalidEncoding(encoding)

    # Validate file size
    content = await file.read()
    if len(content) > MAX_CSV_UPLOAD_SIZE:
        raise FileTooLarge()
    result = await import_transactions_from_csv(
        file_content=content,
        account_id=account_id,
        delimiter=delimiter,
        currency_override=currency_override,
        encoding=encoding,
        uow=uow,
    )
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.TRANSACTION_IMPORTED,
            resource_type=AuditResource.TRANSACTION,
            resource_id=account_id,
            details={
                "account_id": account_id,
                "imported": result.get("imported"),
                "skipped": result.get("skipped"),
                "failed": result.get("failed"),
            },
        ),
    )
    return ImportResult(**result)


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=TransactionOut,
    dependencies=[require_create_transaction],
)
async def create_transaction(
    data: TransactionCreateIn,
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
):
    # Validate account is not closed
    account = await uow.accounts.get_by_id(data.account_id)
    if account.status == "closed":
        raise AccountClosed()

    transaction = await uow.transactions.create(**data.model_dump())

    # Store the source EUR-based exchange rate on every transaction so
    # future primary-currency changes convert correctly.
    await attach_exchange_rate(transaction, uow)

    if transaction.recurrent_id:
        recurrent = await uow.recurrent_transactions.get_by_id(transaction.recurrent_id)
        await create_payment(
            recurrent_id=transaction.recurrent_id,
            transaction_id=transaction.id,
            transaction_date=transaction.date,
            cadence=recurrent.cadence,
            uow=uow,
        )

    # Recalculate account balance
    await recalculate_balance(data.account_id, uow)

    # Notifications
    from src.notification.service import notify_transaction

    await notify_transaction(transaction, uow)

    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.TRANSACTION_CREATED,
            resource_type=AuditResource.TRANSACTION,
            resource_id=transaction.id,
            details={
                "payee": transaction.payee,
                "amount": str(transaction.amount),
                "currency": transaction.currency,
                "account_id": transaction.account_id,
            },
        ),
    )

    return TransactionOut.model_validate(transaction, from_attributes=True)


@router.get(
    "/{transaction_id}",
    response_model=TransactionOut,
    dependencies=[require_read_transaction],
)
async def get_transaction(transaction_id: int, uow: TenantableUnitOfWorkDependency):
    transaction = await uow.transactions.get_by_id(transaction_id)
    return TransactionOut.model_validate(transaction, from_attributes=True)


@router.put(
    "/{transaction_id}",
    response_model=TransactionOut,
    dependencies=[require_update_transaction],
)
async def update_transaction(
    transaction_id: int,
    data: TransactionUpdateIn,
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
):
    old = await uow.transactions.get_by_id(transaction_id)
    old_recurrent_id = old.recurrent_id
    old_account_id = old.account_id
    old_currency = old.currency
    old_date = old.date

    # Validate new account is not closed (if account_id is changing)
    update_data = data.model_dump(exclude_unset=True)
    new_account_id = update_data.get("account_id")
    if new_account_id and new_account_id != old_account_id:
        new_account = await uow.accounts.get_by_id(new_account_id)
        if new_account.status == "closed":
            raise AccountClosed()

    transaction = await uow.transactions.update_by_id(
        transaction_id, **data.model_dump(exclude_unset=True)
    )

    # Re-lookup exchange rate if currency or date changed. attach_exchange_rate
    # always overwrites (including clearing stale values when the new
    # currency/date has no rate available).
    currency_changed = transaction.currency != old_currency
    date_changed = transaction.date != old_date
    if currency_changed or date_changed:
        await attach_exchange_rate(transaction, uow)
    new_recurrent_id = transaction.recurrent_id

    if old_recurrent_id != new_recurrent_id:
        # Unlink old
        if old_recurrent_id:
            await delete_payment_by_transaction(transaction.id, uow)
        # Link new
        if new_recurrent_id:
            recurrent = await uow.recurrent_transactions.get_by_id(new_recurrent_id)
            await create_payment(
                recurrent_id=new_recurrent_id,
                transaction_id=transaction.id,
                transaction_date=transaction.date,
                cadence=recurrent.cadence,
                uow=uow,
            )

    # Recalculate balance for affected accounts
    await recalculate_balance(transaction.account_id, uow)
    if old_account_id != transaction.account_id:
        await recalculate_balance(old_account_id, uow)

    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.TRANSACTION_UPDATED,
            resource_type=AuditResource.TRANSACTION,
            resource_id=transaction.id,
            details={"payee": transaction.payee},
        ),
    )

    return TransactionOut.model_validate(transaction, from_attributes=True)


@router.delete(
    "/{transaction_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[require_delete_transaction],
)
async def delete_transaction(
    transaction_id: int,
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
):
    transaction = await uow.transactions.get_by_id(transaction_id)
    account_id = transaction.account_id
    payee = transaction.payee
    amount = str(transaction.amount) if transaction else None
    if transaction.recurrent_id:
        await delete_payment_by_transaction(transaction.id, uow)
    await uow.transactions.delete_by_id(transaction_id)

    # Recalculate account balance
    await recalculate_balance(account_id, uow)

    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.TRANSACTION_DELETED,
            resource_type=AuditResource.TRANSACTION,
            resource_id=transaction_id,
            details={"payee": payee, "amount": amount},
        ),
    )
