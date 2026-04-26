from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from src.account.router import router as account_router
from src.admin.router import router as admin_router
from src.attachment.router import internal_router as attachment_internal_router
from src.attachment.router import router as attachment_router
from src.attachment.webhooks import router as malware_webhook_router
from src.auth.router import router as auth_router
from src.budget.router import router as budget_router
from src.budget.router import settings_router as budget_settings_router
from src.category.router import category_group_router, category_router
from src.dashboard.router import router as dashboard_router
from src.data_privacy.router import router as data_privacy_router
from src.exchange_rate.router import router as exchange_rate_router
from src.middlewares import (
    ResponseTimeMiddleware,
    SecurityHeadersMiddleware,
)
from src.notification.router import router as notification_router
from src.rate_limit import limiter
from src.recurrent.router import router as recurrent_router
from src.settings import app_configs, settings
from src.tenant.router import router as tenant_router
from src.transaction.router import router as transaction_router
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette_context import plugins
from starlette_context.middleware import RawContextMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    import logging

    from apscheduler.schedulers.asyncio import AsyncIOScheduler
    from apscheduler.triggers.cron import CronTrigger
    from src.budget.jobs import run_daily_budget_materialization
    from src.exchange_rate.scheduler import run_daily_rate_fetch
    from src.notification.scheduler import (
        run_daily_notification_checks,
        run_notification_cleanup,
    )

    if "*" in settings.CORS_ORIGINS and settings.API_ENV.is_deployed:
        logging.getLogger(__name__).warning(
            "CORS_ORIGINS contains '*' in a deployed environment. "
            "This is a security risk — restrict to specific origins."
        )

    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        run_daily_notification_checks,
        CronTrigger(hour=8, minute=0),
        id="daily_notification_checks",
        replace_existing=True,
    )
    scheduler.add_job(
        run_notification_cleanup,
        CronTrigger(hour=3, minute=0),
        id="notification_cleanup",
        replace_existing=True,
    )
    scheduler.add_job(
        run_daily_rate_fetch,
        CronTrigger(hour=14, minute=30),
        id="daily_rate_fetch",
        replace_existing=True,
    )
    scheduler.add_job(
        run_daily_budget_materialization,
        CronTrigger(hour=2, minute=30),
        id="daily_budget_materialization",
        replace_existing=True,
    )
    scheduler.start()
    yield
    scheduler.shutdown()


app = FastAPI(
    **app_configs,
    middleware=[
        Middleware(
            CORSMiddleware,
            allow_origins=settings.CORS_ORIGINS,
            allow_credentials=True,
            allow_methods=("GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"),
            allow_headers=settings.CORS_HEADERS,
        ),
        Middleware(SecurityHeadersMiddleware),
        Middleware(ResponseTimeMiddleware),
        Middleware(
            RawContextMiddleware,
            plugins=(plugins.RequestIdPlugin(), plugins.CorrelationIdPlugin()),
        ),
    ],
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)  # type: ignore[arg-type]

app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(tenant_router)
app.include_router(account_router)
app.include_router(category_group_router)
app.include_router(category_router)
app.include_router(transaction_router)
app.include_router(attachment_router)
app.include_router(attachment_internal_router)
app.include_router(malware_webhook_router)
app.include_router(recurrent_router)
app.include_router(budget_router)
app.include_router(budget_settings_router)
app.include_router(dashboard_router)
app.include_router(exchange_rate_router)
app.include_router(notification_router)
app.include_router(data_privacy_router)


@app.get("/healthcheck", include_in_schema=False)
async def healthcheck() -> dict[str, str]:
    return {"status": "ok"}
