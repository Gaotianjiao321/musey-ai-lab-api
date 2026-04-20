.PHONY: help install clean run migrate create-migration

# Default configuration
SERVER_HOST ?= 0.0.0.0
SERVER_PORT ?= 5001

help: ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install: ## Install dependencies
	pip install -r requirements.txt

clean: ## Clean up generated files
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	find . -type d -name ".ruff_cache" -exec rm -rf {} +
	rm -rf htmlcov/ .coverage

run: ## Run development server
	uvicorn app.main:app --reload --host $(SERVER_HOST) --port $(SERVER_PORT)

docker-build: ## Build Docker image
	cd docker && docker build -t museselect-api:latest -f Dockerfile ..

docker-run: ## Run Docker container
	cd docker && docker-compose up -d

docker-logs: ## View Docker logs
	cd docker && docker-compose logs -f api

docker-stop: ## Stop Docker container
	cd docker && docker-compose down

migrate: ## Run database migrations
	alembic upgrade head

create-migration: ## Create a new migration
	@read -p "Enter migration message: " msg; \
	alembic revision --autogenerate -m "$$msg"

rollback: ## Rollback last migration
	alembic downgrade -1

format: ## Format code with ruff
	ruff check --fix app/

lint: ## Run linters
	ruff check app/

typecheck: ## Run type checking
	mypy app/

check: format lint typecheck ## Run all checks

# Production commands
prod-run: ## Run production server with Gunicorn
	gunicorn app.main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind $(SERVER_HOST):$(SERVER_PORT)

prod-install: install ## Install production dependencies
	pip install gunicorn
