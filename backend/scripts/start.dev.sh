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

# Start Granian with live reload
exec python -m granian \
    --interface asgi \
    --host "$HOST" \
    --port "$PORT" \
    --log-level "$LOG_LEVEL" \
    --reload \
    --reload-paths src \
    "$APP_MODULE"
