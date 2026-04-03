from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from src.account.router import router as account_router
from src.auth.router import router as auth_router
from src.budget_allocation.router import router as budget_router
from src.category.router import category_group_router, category_router
from src.dashboard.router import router as dashboard_router
from src.middlewares import (
    ResponseTimeMiddleware,
    SecurityHeadersMiddleware,
)
from src.notification.router import router as notification_router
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
    from apscheduler.schedulers.asyncio import AsyncIOScheduler
    from apscheduler.triggers.cron import CronTrigger
    from src.notification.scheduler import (
        run_daily_notification_checks,
        run_notification_cleanup,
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


app.include_router(auth_router)
app.include_router(tenant_router)
app.include_router(account_router)
app.include_router(category_group_router)
app.include_router(category_router)
app.include_router(transaction_router)
app.include_router(recurrent_router)
app.include_router(budget_router)
app.include_router(dashboard_router)
app.include_router(notification_router)


@app.get("/healthcheck", include_in_schema=False)
async def healthcheck() -> dict[str, str]:
    return {"status": "ok"}
