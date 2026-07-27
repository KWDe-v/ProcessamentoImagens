.DEFAULT_GOAL := help
PKG := imgproc

.PHONY: help install lint format typecheck test cov run docker

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "} {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

install: ## Install project with dev extras
	pip install -e ".[dev]"

lint: ## Run ruff lint
	ruff check src tests

format: ## Auto-format
	ruff format src tests

typecheck: ## Run mypy
	mypy src

test: ## Run tests
	pytest

cov: ## Run tests with coverage
	pytest --cov=$(PKG) --cov-report=term-missing

docker: ## Build docker image
	docker build -t imgproc:latest .
