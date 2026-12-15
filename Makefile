UV ?= uv

.PHONY: test coverage coverage-html analyze style fix quality audit wiki wiki-push clean

test: ## Run the tests
	$(UV) run pytest

coverage: ## Run tests with a coverage report
	$(UV) run pytest --cov=keptwhen --cov-report=term-missing

coverage-html: ## Write HTML and XML coverage reports
	$(UV) run pytest --cov=keptwhen --cov-report=term-missing --cov-report=html --cov-report=xml:coverage.xml

analyze: ## Run mypy
	$(UV) run mypy src

style: ## Check lint and formatting
	$(UV) run ruff check src tests
	$(UV) run ruff format --check src tests

fix: ## Format the code and apply safe lint fixes
	$(UV) run ruff format src tests
	$(UV) run ruff check --fix src tests

quality: test analyze style ## Test, type-check, and lint

audit: ## Audit dependencies
	$(UV) run pip-audit

wiki: ## Check local wiki pages
	wiki/scripts/update-wiki.sh

wiki-push: ## Publish local wiki pages
	wiki/scripts/update-wiki.sh --push

clean: ## Remove caches and build output
	rm -rf .pytest_cache .mypy_cache .ruff_cache htmlcov coverage.xml dist src/*.egg-info
	find . -type d -name __pycache__ -exec rm -rf {} +
