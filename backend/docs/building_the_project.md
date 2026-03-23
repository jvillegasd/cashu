# Building the Project

## Prerequisites

- Python 3.12
- [uv](https://docs.astral.sh/uv/) (package manager)
- Docker & Docker Compose
- PostgreSQL 15+ (or use the Docker-provided instance)

## Environment Variables

Copy the example file and fill in your values:

```bash
cp .env.example .env
```

| Variable | Description | Default |
|---|---|---|
| `DATABASE_USER` | PostgreSQL username | — |
| `DATABASE_PASSWORD` | PostgreSQL password | — |
| `DATABASE_HOST` | Database host | `localhost` |
| `DATABASE_PORT` | Database port | `5432` |
| `DATABASE_NAME` | Database name | `template_db` |
| `DATABASE_URL` | Full async connection string (built from above) | — |
| `TITLE` | App title | `Template backend` |
| `VERSION` | App version | `1.0.0` |
| `API_PORT` | HTTP port | `8000` |
| `API_ENV` | Environment: `DEV`, `TEST`, or `PROD` | `DEV` |
| `JWT_ALG` | JWT algorithm | `HS256` |
| `JWT_SECRET` | JWT signing secret | — |
| `JWT_EXP` | Access token expiry in seconds | `3600` |
| `REFRESH_TOKEN_KEY` | Cookie name for refresh token | `refreshToken` |
| `REFRESH_TOKEN_EXP` | Refresh token expiry in seconds | `1814400` (21 days) |
| `SECURE_COOKIES` | Use Secure flag on cookies | `true` |
| `MAX_ACTIVE_SESSIONS_PER_USER` | Max concurrent refresh tokens | `5` |
| `CORS_ORIGINS` | Allowed origins (JSON array) | `["http://localhost:8000"]` |
| `CORS_HEADERS` | Allowed headers (JSON array) | `["*"]` |
| `RESEND_API_KEY` | Resend email API key | — |
| `RESEND_SENDER_EMAIL` | Sender email for transactional emails | — |

## Local Development (Host-side)

```bash
# Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies (creates .venv automatically)
uv sync

# Start the database
docker compose up -d db

# Run migrations
uv run alembic upgrade head

# Seed the database (optional)
uv run python -m seeds.seeder

# Start the dev server (hot reload)
uv run granian --interface asgi --reload --reload-paths src --port 8000 src.main:app
```

The API will be available at `http://localhost:8000`. In `DEV` mode, Swagger docs are at `/docs`.

## Docker Development

```bash
make up        # Start app + database containers (development target)
make migrate   # Run Alembic migrations inside the app container
make seed      # Run database seeder
make logs      # Tail container logs
make shell     # Open a bash shell in the app container
make down      # Stop all containers
```

## Docker Production Build

```bash
make build     # Builds the production Docker image
```

The production image uses [Granian](https://github.com/emmett-framework/granian), a Rust-based HTTP server for Python. In `PROD` mode, OpenAPI docs are disabled.

### Dockerfile Stages

| Stage | Purpose |
|---|---|
| `base` | `python:3.12-slim-bookworm` with system dependencies (`gcc`, `libpq-dev`) |
| `builder` | Installs Python dependencies via `uv sync --locked --no-dev` |
| `development` | Copies venv from builder, runs Granian with `--reload` |
| `production` | Full copy from builder, runs Granian with multiple workers |

### Server Configuration

Granian replaces the previous Gunicorn + Uvicorn stack with a single Rust-based server.

**Development** (`scripts/start.dev.sh`):

| Env Variable | Purpose | Default |
|---|---|---|
| `HOST` | Bind address | `0.0.0.0` |
| `API_PORT` | HTTP port | `8000` |
| `LOG_LEVEL` | Log verbosity | `info` |

**Production** (`scripts/start.prod.sh`):

| Env Variable | Purpose | Default |
|---|---|---|
| `HOST` | Bind address | `0.0.0.0` |
| `API_PORT` | HTTP port | `8000` |
| `LOG_LEVEL` | Log verbosity | `info` |
| `WEB_CONCURRENCY` | Number of workers | CPU count |

## Code Quality

```bash
make lint          # Run ruff linter
make lint-fix      # Auto-fix linting issues
make format        # Format code with ruff
make format-check  # Check formatting without changes
```

Pre-commit hooks are configured in `.pre-commit-config.yaml` and run ruff, mypy, and other checks automatically on commit.

## Database Migrations

Migrations are managed with Alembic. Migration files live in `alembic/versions/`.

```bash
# Apply all pending migrations
uv run alembic upgrade head

# Create a new migration (auto-generate from model changes)
uv run alembic revision --autogenerate -m "description of change"

# Rollback one migration
uv run alembic downgrade -1
```
