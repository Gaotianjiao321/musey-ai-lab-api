---
title: Tech Stack
date: 2026-04-16
tags:
  - tech-stack
  - dependencies
  - museselect
category: sources
aliases:
  - Dependencies
  - Libraries
---

# Tech Stack

> [!info] Summary
> Python 3.11 + FastAPI async web framework with SQLModel ORM, MySQL database, Redis caching, and multiple external service integrations.

## Core Framework

| Package | Version | Purpose |
|---------|---------|---------|
| **fastapi** | >=0.109 | Async web framework with automatic OpenAPI docs |
| **uvicorn** | >=0.27 | ASGI server (standard extras) |
| **pydantic** | >=2.5 | Data validation via model schemas |
| **pydantic-settings** | >=2.1 | Environment-based configuration |

## Database & ORM

| Package | Version | Purpose |
|---------|---------|---------|
| **sqlmodel** | 0.0.14 | SQLAlchemy + Pydantic unified ORM |
| **aiomysql** | 0.2.0 | Async MySQL driver for SQLAlchemy |
| **pymysql** | 1.1.0 | Sync MySQL driver (Alembic only) |
| **alembic** | 1.13 | Database migration tool |

> [!note] Dual Driver Setup
> `aiomysql` for async runtime (FastAPI handlers), `pymysql` only for Alembic migrations (sync). Two DSNs: `mysql+aiomysql://` and `mysql+pymysql://`.

## Authentication & Security

| Package | Version | Purpose |
|---------|---------|---------|
| **passlib[bcrypt]** | >=1.7 | Password hashing abstraction |
| **bcrypt** | >=4.0 | Actual bcrypt implementation |
| **python-jose[cryptography]** | >=3.3 | JWT library (imported but **not used**) |

> [!warning] Unused Dependency
> `python-jose` imported but auth uses UUID tokens in Redis, not JWT. See [[syntheses/Security Analysis]].

## Caching

| Package | Version | Purpose |
|---------|---------|---------|
| **redis** | >=5.0 | Async Redis client (token storage, task caching) |

## External Services

| Package | Version | Purpose |
|---------|---------|---------|
| **alibabacloud-oss-v2** | 1.2.5 | Aliyun OSS V2 SDK (file storage) |
| **requests** | >=2.31 | HTTP client for AI service (sync) |
| **aiosmtplib** | 3.0.0 | Async SMTP email delivery |

## Logging & Validation

| Package | Version | Purpose |
|---------|---------|---------|
| **structlog** | 24.1.0 | Structured JSON logging |
| **email-validator** | >=2.1 | Email format validation |
| **python-multipart** | >=0.0.6 | Form data parsing |

## Development Tools

| Package | Version | Purpose |
|---------|---------|---------|
| **pytest** | >=7.4 | Test framework |
| **pytest-asyncio** | >=0.23 | Async test support |
| **pytest-cov** | >=4.1 | Coverage reporting |
| **httpx** | >=0.26 | Async HTTP client (testing) |
| **factory-boy** | >=3.3 | Test fixture factories |
| **ruff** | >=0.1 | Fast Python linter |
| **mypy** | >=1.8 | Static type checker |
| **pre-commit** | >=3.6 | Git hook management |

## Runtime Environment

- **Python**: 3.11+
- **MySQL**: 8.x (async via aiomysql)
- **Redis**: 6.x+ (async client)
- **Docker Base**: `harbor.tiangong.site/tools/python:3.11-slim`
- **System Dependencies**: `gcc`, `default-libmysqlclient-dev`, `pkg-config`

## Related

- [[sources/Configuration & Environment]] — all environment variables and settings
- [[syntheses/Architecture & Design Patterns]] — how frameworks compose together
- [[sources/External Integrations]] — external service SDKs and configurations
