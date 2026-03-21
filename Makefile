# Cashu - Root Makefile
# Delegates to backend/ and frontend/ sub-projects

# Colors
BLUE := \033[0;34m
GREEN := \033[0;32m
YELLOW := \033[0;33m
NC := \033[0m

.DEFAULT_GOAL := help

help: ## Show this help message
	@echo "$(BLUE)Cashu - Available Commands:$(NC)"
	@echo ""
	@echo "$(GREEN)Full Stack:$(NC)"
	@echo "  up             Start all services (db + backend + frontend)"
	@echo "  down           Stop all services"
	@echo "  logs           Show logs for all services"
	@echo ""
	@echo "$(GREEN)Backend:$(NC)"
	@echo "  backend-test   Run backend tests"
	@echo "  backend-lint   Run backend linting"
	@echo "  backend-shell  Open shell in backend container"
	@echo "  backend-migrate Run database migrations"
	@echo ""
	@echo "$(GREEN)Frontend:$(NC)"
	@echo "  frontend-dev   Start frontend dev server (local, no Docker)"
	@echo "  frontend-build Build frontend for production"
	@echo "  frontend-lint  Run frontend linting"

# Full Stack
up: ## Start all services
	@echo "$(GREEN)Starting all services...$(NC)"
	@docker compose up -d

down: ## Stop all services
	@echo "$(YELLOW)Stopping all services...$(NC)"
	@docker compose down

logs: ## Show logs for all services
	@docker compose logs -f

# Backend
backend-test: ## Run backend tests
	@cd backend && make test

backend-lint: ## Run backend linting
	@cd backend && make lint

backend-shell: ## Open shell in backend container
	@cd backend && make shell

backend-migrate: ## Run database migrations
	@cd backend && make migrate

# Frontend
frontend-dev: ## Start frontend dev server
	@cd frontend && pnpm dev

frontend-build: ## Build frontend
	@cd frontend && pnpm build

frontend-lint: ## Run frontend linting
	@cd frontend && pnpm lint

.PHONY: help up down logs backend-test backend-lint backend-shell backend-migrate frontend-dev frontend-build frontend-lint
