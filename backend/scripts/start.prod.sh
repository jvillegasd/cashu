#!/usr/bin/env bash

set -e

DEFAULT_MODULE_NAME=src.main
DEFAULT_VARIABLE_NAME=app
DEFAULT_HOST=0.0.0.0
DEFAULT_API_PORT=8000
DEFAULT_LOG_LEVEL=info

MODULE_NAME=${MODULE_NAME:-$DEFAULT_MODULE_NAME}
VARIABLE_NAME=${VARIABLE_NAME:-$DEFAULT_VARIABLE_NAME}
APP_MODULE="${MODULE_NAME}:${VARIABLE_NAME}"

HOST=${HOST:-$DEFAULT_HOST}
PORT=${API_PORT:-$DEFAULT_API_PORT}
LOG_LEVEL=${LOG_LEVEL:-$DEFAULT_LOG_LEVEL}
WORKERS=${WEB_CONCURRENCY:-$(nproc)}

# Start Granian in production mode
exec python -m granian \
    --interface asgi \
    --host "$HOST" \
    --port "$PORT" \
    --workers "$WORKERS" \
    --log-level "$LOG_LEVEL" \
    --access-log \
    --respawn-failed-workers \
    --workers-kill-timeout 30s \
    --no-ws \
    "$APP_MODULE"
