---
title: Developer Guide
date: 2026-04-20
tags:
  - developer-guide
  - onboarding
  - standards
category: wiki-meta
aliases:
  - Dev Guide
  - Getting Started
  - Development Standards
---

# Developer Guide

> [!info] Purpose
> Single entry point for all development standards, conventions, and workflows. New developers should read this page first, then follow links to detailed standards.

---

## Quick Start

```bash
# 1. Clone & set up
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # Edit with actual values

# 2. Database
alembic revision -m "initial_schema" --autogenerate
alembic upgrade head

# 3. Run
python -m app.main  # http://localhost:5001
# Swagger UI: http://localhost:5001/api/docs
```

## Project Overview

Vibe Coding Server Template is a **FastAPI-based backend** providing User authentication, AI task orchestration, and file storage. Built with layered architecture: **SQLModel + MySQL + Redis**.

Tech stack: [[sources/Tech Stack]]

Configuration: [[sources/Configuration & Environment]]

---

## Development Standards

All standards live under `docs/know-docs/standards/`. They are **mandatory**, not optional.

### 1. [[standards/Code Style Guide]]

**When:** Every time you write or modify code.

| Rule | Summary |
|------|---------|
| Immutability | Create new objects, never mutate existing ones in-place |
| KISS/DRY/YAGNI | Simple first, extract when repetition is real, no speculative abstractions |
| File size | 200-400 lines typical, 800 max |
| Function size | < 50 lines |
| Nesting depth | < 4 levels — use early returns |
| Naming | `snake_case` for variables/functions, `PascalCase` for classes, `UPPER_SNAKE_CASE` for constants |
| Error handling | Never silently swallow errors — log and raise explicit exceptions |

### 2. [[standards/Version Control Standards]]

**When:** Every commit and PR.

| Rule | Summary |
|------|---------|
| Commit format | `<type>: <description>` — lowercase, imperative mood, no period |
| Types | `feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `perf`, `ci` |
| Branches | `master` (prod), `test` (staging), `feature/*`, `fix/*`, `hotfix/*` |
| Pre-PR checklist | CI passing, conflicts resolved, branch up-to-date, no debug prints |

### 3. [[standards/Quality Assurance Standards]]

**When:** New features, bug fixes, any code change.

| Rule | Summary |
|------|---------|
| Minimum coverage | **80%** |
| TDD workflow | RED (write failing test) → GREEN (minimal impl) → IMPROVE (refactor) |
| Test structure | AAA pattern: Arrange, Act, Assert |
| Test types | Unit + Integration + E2E (all required) |

### 4. [[standards/Security Protocol]]

**When:** Every commit, especially when touching auth, user data, or public endpoints.

| Rule | Summary |
|------|---------|
| Pre-commit checklist | No hardcoded secrets, input validated, rate limiting on public endpoints |
| Secret management | Environment variables only — never hardcode |
| JWT tokens | Use `JWT_SECRET_KEY` from config, never expose in code |

---

## Architecture Patterns

See [[syntheses/Architecture & Design Patterns]] for full details.

| Pattern | What | Where |
|---------|------|-------|
| **Layered Architecture** | API → Service → Repository → Model, adjacent layers only | [[syntheses/Architecture & Design Patterns]] |
| **Repository Pattern** | Data access behind consistent CRUD interface | [[concepts/Repository Layer]] |
| **Service Layer Pattern** | Business rules in services, not route handlers | [[concepts/Service Layer]] |
| **Response Envelope** | `ResponseBase[T]` with success, data, error fields | [[concepts/Response Format & Schema]] |
| **Flush-Not-Commit** | Repositories flush only; API layer controls commit/rollback | [[concepts/Service Layer#Transaction Boundaries]] |
| **Dependency Injection** | FastAPI `Depends()` for services and sessions | [[syntheses/Architecture & Design Patterns#Dependency Injection]] |

---

## Directory Structure

```
app/
├── api/v1/              # Route handlers by domain
│   ├── auth.py          # User authentication endpoints
│   ├── users.py         # User management endpoints
│   ├── files.py         # File upload endpoints
│   ├── ai_tasks.py      # AI task endpoints
│   └── health.py        # Health check
├── services/            # Business logic by entity
│   ├── auth.py          # Authentication service
│   ├── user.py          # User service
│   └── ai_task_record.py
├── repositories/        # Data access by entity
│   ├── user.py
│   └── ai_task_record.py
├── models/              # SQLModel table definitions
│   ├── user.py
│   └── ai_task_record.py
├── schemas/             # Pydantic request/response schemas
│   ├── user.py
│   ├── auth.py
│   ├── ai_task.py
│   └── file.py
├── core/                # Security, config, database, redis
├── middleware/          # CORS, logging, error handlers
├── exceptions/          # Custom exception hierarchy
└── utils/               # External service clients (OSS, AI)
```

---

## API Quick Reference

All endpoints under `/api/v1`. Full reference: [[concepts/API Reference]].

| Domain | Base Path | Auth | Description |
|--------|-----------|------|-------------|
| Health | `/health` | No | Health check |
| Auth | `/user/auth/*` | Mixed | Login, register, refresh |
| Users | `/user/*` | Yes | Profile management |
| Files | `/files/*` | No | Upload, delete |
| AI Tasks | `/ai-tasks/*` | Mixed | Create, query (public sync available) |

---

## Code Quality Tools

| Tool | Command | Purpose |
|------|---------|---------|
| **Ruff** | `make format` / `make lint` | Formatting + linting |
| **MyPy** | `make typecheck` | Strict type checking |
| **Both** | `make check` | Full quality gate |
| **Pytest** | `pytest` | Run tests with coverage |