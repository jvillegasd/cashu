# =============================================================================
# Stage 1: Base - System dependencies (shared by all stages)
# =============================================================================
FROM python:3.12-slim-bookworm AS base

LABEL Author="jvillegasd"
LABEL version="2.0"

RUN apt-get update && \
    apt-get install -y gcc libpq-dev && \
    apt-get clean && \
    rm -rf /var/cache/apt/*

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8

# =============================================================================
# Stage 2: Builder - Install Python dependencies (extends base)
# =============================================================================
FROM base AS builder

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /backend

ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy

# Install dependencies first (without project) for better layer caching
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-dev --group prod --no-install-project --no-editable

# Copy source and install the project itself
COPY . /backend

# Sync the project
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --group prod --no-editable

# =============================================================================
# Stage 3: Development - Local dev with hot reload (extends base)
# =============================================================================
FROM base AS development

WORKDIR /backend

# Copy venv OUTSIDE /backend so docker-compose volume mount doesn't overwrite it
COPY --from=builder /backend/.venv /venv
ENV PATH="/venv/bin:$PATH"

# No COPY — code comes from docker-compose volume mount (.:/backend)

RUN useradd -m -d /backend -s /bin/bash app \
    && chown -R app:app /backend

USER app

CMD ["sh", "./scripts/start.dev.sh"]

# =============================================================================
# Stage 4: Production - Final production image (extends base)
# =============================================================================
FROM base AS production

WORKDIR /backend

RUN groupadd --system --gid 1000 nonroot \
    && useradd --system --gid 1000 --uid 1000 --create-home nonroot

COPY --from=builder --chown=nonroot:nonroot /backend /backend
ENV PATH="/backend/.venv/bin:$PATH"

USER nonroot

CMD ["sh", "./scripts/start.prod.sh"]
