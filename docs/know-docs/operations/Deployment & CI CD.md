---
title: Deployment & CI/CD
date: 2026-04-16
tags:
  - deployment
  - ci-cd
  - docker
  - museselect/deploy
category: operations
aliases:
  - CI/CD
  - Docker
  - GitLab CI
---

# Deployment & CI/CD

> [!info] Overview
> Docker Compose for containerization, GitLab CI for automated deployment, Makefile for local development convenience.

## Docker Configuration

### Dockerfile

**File:** `Dockerfile` (root)

- Base: `harbor.tiangong.site/tools/python:3.11-slim`
- System deps: `gcc`, `default-libmysqlclient-dev`, `pkg-config`
- Non-root user: `appuser`
- Health check: `curl -f http://localhost:5001/api/v1/health`
- Port: 5001

### Docker Compose

**File:** `docker/docker-compose.yml`

Single `museselect-api` service. MySQL and Redis provisioned externally.

## GitLab CI/CD

**File:** `.gitlab-ci.yml`

Triggered on push to `test` branch via `vibe-coding-runner`.

### Deployment Flow

```
Push to test → Tar project → SCP to server → SSH in → Extract → docker compose down → docker compose up --build -d
```

> [!warning] Security Note
> Password-based SSH (`sshpass`) used instead of key-based auth. See [[syntheses/Security Analysis]].

## Makefile Commands

### Development

| Command | Description |
|---------|-------------|
| `make run` | Dev server with `uvicorn --reload` |
| `make prod-run` | Production with `gunicorn` (4 workers) |

### Database

| Command | Description |
|---------|-------------|
| `make migrate` | `alembic upgrade head` |
| `make create-migration` | `alembic revision --autogenerate` |
| `make rollback` | `alembic downgrade -1` |

### Code Quality

| Command | Description |
|---------|-------------|
| `make format` | `ruff format` |
| `make lint` | `ruff check` |
| `make typecheck` | `mypy` |
| `make check` | lint + typecheck |

### Docker

| Command | Description |
|---------|-------------|
| `make docker-build` | Build Docker image |
| `make docker-run` | Start with docker compose |
| `make docker-logs` | View container logs |
| `make docker-stop` | Stop containers |

## Production Server

Gunicorn with 4 Uvicorn workers, 120s timeout (allows long AI task sync calls), 5s keep-alive.

## Related

- [[sources/Configuration & Environment]] — environment variables for deployment
- [[syntheses/Security Analysis]] — sshpass security concern
- [[operations/Development Workflow & Testing]] — local development setup
