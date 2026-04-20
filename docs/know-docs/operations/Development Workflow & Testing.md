---
title: Development Workflow & Testing
date: 2026-04-16
tags:
  - development
  - testing
  - workflow
  - museselect
category: operations
aliases:
  - Development Workflow
  - Testing Setup
  - Linting
---

# Development Workflow & Testing

> [!info] Overview
> Development tools configured in `pyproject.toml`: ruff (linting), mypy (type checking), pytest (testing). Makefile provides convenience commands.

## Tool Configuration

### Ruff (Linter + Formatter)

- Line length: 100 characters
- Python target: 3.11
- Rules: E (pycodestyle), W (warnings), F (pyflakes), I (isort), UP (pyupgrade), B (bugbear)

```bash
make format   # ruff format .
make lint     # ruff check .
```

### MyPy (Type Checker)

- Strict mode enabled
- Python version: 3.11

```bash
make typecheck  # mypy app/
make check      # lint + typecheck
```

### Pytest (Testing)

- Async mode: auto
- Test paths: `tests/`
- Coverage: full app/ with missing lines report

```bash
pytest  # Runs all tests with coverage
```

## Test Infrastructure

### Test Dependencies

| Package | Purpose |
|---------|---------|
| `pytest` | Test runner |
| `pytest-asyncio` | Async test support |
| `pytest-cov` | Coverage reporting |
| `httpx` | Async HTTP client for FastAPI testing |
| `factory-boy` | Test fixture factories |

> [!warning] No Tests Yet
> The `tests/` directory does not exist. Testing infrastructure fully configured but no tests written. See [[standards/Testing Standards]] for conventions.

## Local Development Setup

```bash
# 1. Create virtual environment
python -m venv .venv && source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env  # Edit with actual values

# 4. Run database migrations
make migrate

# 5. Start dev server
make run  # http://localhost:5001

# 6. Code quality check
make check
```

FastAPI auto-generates Swagger UI at `/docs` and ReDoc at `/redoc`.

## Related

- [[standards/Testing Standards]] — TDD, AAA pattern, 80% coverage
- [[standards/Git Workflow]] — commit conventions, PR process
- [[standards/Coding Style & Conventions]] — coding standards
- [[operations/Deployment & CI CD]] — deployment and CI/CD pipeline
