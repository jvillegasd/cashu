# Backend Makefile
# Usage: make <command>

# Variables
COMPOSE_FILE := ../docker-compose.yml
SERVICE_APP := backend
SERVICE_DB := db
IMAGE_NAME := backend-image
DEFAULT_TAG := latest

# Colors for output
RED := \033[0;31m
GREEN := \033[0;32m
YELLOW := \033[0;33m
BLUE := \033[0;34m
NC := \033[0m # No Color

# Default target
.DEFAULT_GOAL := help

help: ## Show this help message
	@echo "$(BLUE)Backend - Available Commands:$(NC)"
	@echo ""
	@echo "$(GREEN)Build Commands:$(NC)"
	@echo "  build          Build production image"
	@echo "  build-dev      Build development image"
	@echo "  build-prod     Build production image"
	@echo ""
	@echo "$(GREEN)Local Development Commands:$(NC)"
	@echo "  up             Start development environment"
	@echo "  down           Stop all services"
	@echo "  restart        Restart application service"
	@echo ""
	@echo "$(GREEN)Logs Commands:$(NC)"
	@echo "  logs           Show logs for all services"
	@echo "  logs-app       Show logs for application service"
	@echo "  logs-db        Show logs for database service"
	@echo ""
	@echo "$(GREEN)Shell Commands:$(NC)"
	@echo "  shell          Open shell in application container"
	@echo "  shell-app      Open shell in application container"
	@echo "  shell-db       Open shell in database container"
	@echo ""
	@echo "$(GREEN)Database Commands:$(NC)"
	@echo "  migrate        Run database migrations"
	@echo "  seed           Run database seeding (all seeds)"
	@echo "  seed-prod      Seed production data (security roles, permissions)"
	@echo "  backup         Backup database"
	@echo "  restore        Restore database (requires BACKUP_FILE)"
	@echo ""
	@echo "$(GREEN)Testing Commands:$(NC)"
	@echo "  test           Run tests (host, via uv)"
	@echo ""
	@echo "$(GREEN)Code Quality Commands:$(NC)"
	@echo "  lint           Run linting checks (host, via uv)"
	@echo "  lint-fix       Fix linting issues (host, via uv)"
	@echo "  format         Format code (host, via uv)"
	@echo "  format-check   Check code formatting (host, via uv)"
	@echo ""
	@echo "$(GREEN)Utility Commands:$(NC)"
	@echo "  status         Show status of all services"
	@echo "  ps             Show running containers"
	@echo "  clean          Remove stopped containers and unused images"
	@echo "  clean-all      Remove all containers, images, and volumes"
	@echo ""
	@echo "$(YELLOW)Examples:$(NC)"
	@echo "  make up        # Start development environment"
	@echo "  make build     # Build production image"
	@echo "  make shell     # Open shell in application container"
	@echo "  make logs      # Show all logs"
	@echo "  make test      # Run tests on host"

# Build Commands
build: build-prod ## Build production image

build-dev: ## Build development image
	@echo "$(BLUE)Building development image...$(NC)"
	@docker build --target development -t $(IMAGE_NAME):dev .

build-prod: ## Build production image
	@echo "$(BLUE)Building production image...$(NC)"
	@docker build --target production -t $(IMAGE_NAME):$(DEFAULT_TAG) .

# Local Development Commands
up: ## Start development environment
	@echo "$(GREEN)Starting development environment...$(NC)"
	@docker compose -f $(COMPOSE_FILE) up -d $(SERVICE_APP) $(SERVICE_DB)

down: ## Stop all services
	@echo "$(YELLOW)Stopping all services...$(NC)"
	@docker compose -f $(COMPOSE_FILE) down

restart: ## Restart application service
	@echo "$(YELLOW)Restarting application service...$(NC)"
	@docker compose -f $(COMPOSE_FILE) restart $(SERVICE_APP)

# Logs Commands
logs: ## Show logs for all services
	@docker compose -f $(COMPOSE_FILE) logs -f

logs-app: ## Show logs for application service
	@docker compose -f $(COMPOSE_FILE) logs -f $(SERVICE_APP)

logs-db: ## Show logs for database service
	@docker compose -f $(COMPOSE_FILE) logs -f $(SERVICE_DB)

# Shell Commands
shell: shell-app ## Open shell in application container

shell-app: ## Open shell in application container
	@echo "$(BLUE)Opening shell in application container...$(NC)"
	@docker compose -f $(COMPOSE_FILE) exec $(SERVICE_APP) /bin/bash

shell-db: ## Open shell in database container
	@echo "$(BLUE)Opening shell in database container...$(NC)"
	@docker compose -f $(COMPOSE_FILE) exec $(SERVICE_DB) /bin/bash

# Database Commands
migrate: ## Run database migrations
	@echo "$(BLUE)Running database migrations...$(NC)"
	@docker compose -f $(COMPOSE_FILE) exec $(SERVICE_APP) alembic upgrade head

seed: ## Run database seeding (all seeds)
	@echo "$(BLUE)Running database seeding...$(NC)"
	@docker compose -f $(COMPOSE_FILE) exec $(SERVICE_APP) python -m seeds.seeder --seeds-path /backend/seeds --json-only --silent-error

seed-prod: ## Seed production data (security roles, permissions)
	@echo "$(BLUE)Running production seeding (security & permissions)...$(NC)"
	@docker compose -f $(COMPOSE_FILE) exec $(SERVICE_APP) python -m seeds.seeder --seeds-path /backend/seeds/production --json-only --silent-error

# Backup/Restore Commands
backup: ## Backup database
	@echo "$(BLUE)Backing up database...$(NC)"
	@docker compose -f $(COMPOSE_FILE) exec $(SERVICE_DB) pg_dump -U $$POSTGRES_USER $$POSTGRES_DB > backup_$$(date +%Y%m%d_%H%M%S).sql

restore: ## Restore database (requires BACKUP_FILE)
	@if [ -z "$(BACKUP_FILE)" ]; then \
		echo "$(RED)Error: BACKUP_FILE is required. Usage: make restore BACKUP_FILE=backup_file.sql$(NC)"; \
		exit 1; \
	fi
	@echo "$(BLUE)Restoring database from $(BACKUP_FILE)...$(NC)"
	@docker compose -f $(COMPOSE_FILE) exec -T $(SERVICE_DB) psql -U $$POSTGRES_USER $$POSTGRES_DB < $(BACKUP_FILE)

# Testing Commands
test: ## Run tests
	@echo "$(BLUE)Running tests...$(NC)"
	@uv run pytest

# Code Quality Commands
lint: ## Run linting checks
	@echo "$(BLUE)Running linting checks...$(NC)"
	@uv run ruff check .

lint-fix: ## Fix linting issues
	@echo "$(BLUE)Fixing linting issues...$(NC)"
	@uv run ruff check --fix .

format: ## Format code
	@echo "$(BLUE)Formatting code...$(NC)"
	@uv run ruff format .

format-check: ## Check code formatting
	@echo "$(BLUE)Checking code formatting...$(NC)"
	@uv run ruff format --check .


# Utility Commands
status: ## Show status of all services
	@echo "$(BLUE)Service Status:$(NC)"
	@docker compose -f $(COMPOSE_FILE) ps

ps: ## Show running containers
	@echo "$(BLUE)Running Containers:$(NC)"
	@docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

clean: ## Remove stopped containers and unused images
	@echo "$(YELLOW)Cleaning up stopped containers and unused images...$(NC)"
	@docker container prune -f
	@docker image prune -f

clean-all: ## Remove all containers, images, and volumes
	@echo "$(RED)WARNING: This will remove ALL containers, images, and volumes!$(NC)"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		echo ""; \
		echo "$(YELLOW)Removing all containers, images, and volumes...$(NC)"; \
		docker compose -f $(COMPOSE_FILE) down -v; \
		docker system prune -a -f --volumes; \
	else \
		echo ""; \
		echo "$(GREEN)Operation cancelled.$(NC)"; \
	fi

# Declare phony targets
.PHONY: help build build-dev build-prod up down logs logs-app logs-db clean clean-all shell shell-app shell-db restart status ps test migrate seed seed-prod backup restore lint lint-fix format format-check
