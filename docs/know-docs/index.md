---
title: Wiki Index
date: 2026-04-20
tags:
  - wiki-meta
  - index
  - catalog
category: wiki-meta
---

# Wiki Index

> [!info] Purpose
> Content-oriented catalog of every page in the wiki.

---

## Wiki Infrastructure

### Developer Guide
- **File:** [[developer-guide]]
- **Category:** wiki-meta
- **Summary:** Single entry point for development standards, conventions, and onboarding
- **Date:** 2026-04-20

---

## Entities

### User
- **File:** [[entities/User]]
- **Category:** entities
- **Summary:** Core user account with email/password authentication
- **Date:** 2026-04-20

### AiTaskRecord
- **File:** [[entities/AiTaskRecord]]
- **Category:** entities
- **Summary:** Tracks AI task submissions with composite indexes
- **Date:** 2026-04-16

---

## Concepts

### Authentication System
- **File:** [[concepts/Authentication System]]
- **Category:** concepts
- **Summary:** JWT token-based authentication with python-jose
- **Date:** 2026-04-20

### AI Task System
- **File:** [[concepts/AI Task System]]
- **Category:** concepts
- **Summary:** Async task creation against external AI service with polling and Redis caching
- **Date:** 2026-04-16

### Response Format & Schema
- **File:** [[concepts/Response Format & Schema]]
- **Category:** concepts
- **Summary:** Consistent API response envelope using Pydantic generics
- **Date:** 2026-04-16

### Middleware & Error Handling
- **File:** [[concepts/Middleware & Error Handling]]
- **Category:** concepts
- **Summary:** CORS, logging, GZip middleware stack with global exception handlers
- **Date:** 2026-04-16

### Service Layer
- **File:** [[concepts/Service Layer]]
- **Category:** concepts
- **Summary:** Business rules and orchestration logic calling repositories
- **Date:** 2026-04-16

### Repository Layer
- **File:** [[concepts/Repository Layer]]
- **Category:** concepts
- **Summary:** Data access encapsulation with consistent CRUD interface
- **Date:** 2026-04-16

### API Reference
- **File:** [[concepts/API Reference]]
- **Category:** concepts
- **Summary:** REST endpoint inventory for User, Files, and AI Tasks
- **Date:** 2026-04-20

---

## Sources

### Tech Stack
- **File:** [[sources/Tech Stack]]
- **Category:** sources
- **Summary:** Python 3.11 + FastAPI + SQLModel + MySQL + Redis
- **Date:** 2026-04-16

### Configuration & Environment
- **File:** [[sources/Configuration & Environment]]
- **Category:** sources
- **Summary:** Pydantic Settings configuration with JWT settings
- **Date:** 2026-04-16

### External Integrations
- **File:** [[sources/External Integrations]]
- **Category:** sources
- **Summary:** Aliyun OSS file storage and AI Service integration
- **Date:** 2026-04-16

---

## Syntheses

### Architecture & Design Patterns
- **File:** [[syntheses/Architecture & Design Patterns]]
- **Category:** syntheses
- **Summary:** Layered architecture with repository, service, and response patterns
- **Date:** 2026-04-16

### Security Analysis
- **File:** [[syntheses/Security Analysis]]
- **Category:** syntheses
- **Summary:** Security audit findings and OWASP coverage
- **Date:** 2026-04-16

---

## Operations

### Deployment & CI/CD
- **File:** [[operations/Deployment & CI CD]]
- **Category:** operations
- **Summary:** Docker containerization and deployment commands
- **Date:** 2026-04-16

### Development Workflow & Testing
- **File:** [[operations/Development Workflow & Testing]]
- **Category:** operations
- **Summary:** Ruff linting, MyPy type checking, pytest with coverage
- **Date:** 2026-04-16

---

## Standards

### Code Style Guide
- **File:** [[standards/Code Style Guide]]
- **Category:** standards
- **Summary:** Immutability-first, KISS/DRY/YAGNI, naming conventions
- **Date:** 2026-04-16

### Version Control Standards
- **File:** [[standards/Version Control Standards]]
- **Category:** standards
- **Summary:** Conventional commits, branching strategy, PR process
- **Date:** 2026-04-16

### Quality Assurance Standards
- **File:** [[standards/Quality Assurance Standards]]
- **Category:** standards
- **Summary:** 80% coverage, TDD RED-GREEN-IMPROVE cycle
- **Date:** 2026-04-16

### Review Standards
- **File:** [[standards/Review Standards]]
- **Category:** standards
- **Summary:** Mandatory review triggers, quality/security checklists
- **Date:** 2026-04-16

### Security Protocol
- **File:** [[standards/Security Protocol]]
- **Category:** standards
- **Summary:** Pre-commit security checklist, OWASP Top 10
- **Date:** 2026-04-16