---
title: Architecture & Design Patterns
date: 2026-04-16
tags:
  - architecture
  - design-patterns
  - museselect
category: syntheses
aliases:
  - Architecture
  - System Architecture
---

# Architecture & Design Patterns

> [!info] Summary
> Strict layered architecture with clear separation of concerns. Each layer communicates only with adjacent layers.

## Layered Architecture

```
┌─────────────────────────────────────────────┐
│              API Layer (Routes)              │
│   app/api/v1/ - FastAPI route handlers       │
├─────────────────────────────────────────────┤
│           Service Layer (Business)           │
│   app/services/ - Business logic & rules     │
├─────────────────────────────────────────────┤
│          Repository Layer (Data)             │
│   app/repositories/ - Data access methods    │
├─────────────────────────────────────────────┤
│            Model Layer (Schema)              │
│   app/models/ - SQLModel table definitions   │
└─────────────────────────────────────────────┘
         │                      │
    ┌────┴────┐          ┌─────┴─────┐
    │  MySQL  │          │   Redis   │
    └─────────┘          └───────────┘
```

> [!important] Layer Communication Rule
> Layers communicate **only with adjacent layers**. API calls Service, Service calls Repository, Repository calls Model. **No skipping layers**.

## Design Patterns

### Repository Pattern

Data access encapsulated behind repository classes with consistent CRUD interface:

```python
class KolUserRepository:
    def create(self, session, data) -> KolUser
    def get_by_id(self, session, id) -> KolUser | None
    def get_by_email(self, session, email) -> KolUser | None
    def update(self, session, id, data) -> KolUser
```

Benefits: business logic depends on abstract interfaces, not SQL queries. Easy to swap data sources and test with mocks.

### Service Layer Pattern

Business rules live in service classes, not route handlers. Services orchestrate repositories + business validation.

### Dependency Injection

FastAPI's `Depends()` for injecting services and sessions:

```python
@router.post("/login")
async def login(
    body: LoginRequest,
    session: AsyncSession = Depends(get_session),
    auth_service: KolAuthService = Depends(get_auth_service),
):
```

### Response Envelope Pattern

All responses use `ResponseBase[T]` with success, data, error, message fields. See [[concepts/Response Format & Schema]].

### Exception Handling Pattern

Custom exception hierarchy (AppException -> HTTPException -> NotFoundException/BadRequestException/etc.) with global handlers producing standardized JSON.

### Singleton Pattern

External service clients (OSSUploader, AIServiceClient, EmailService) use singleton pattern for shared connection pools.

### Enrichment Pattern

Batch-related data to prevent N+1 queries: query primary data, collect foreign keys, batch query related data with `IN` clause, build lookup map, enrich results.

### Transaction Management Pattern

Repositories use `flush()` instead of `commit()`. Transaction lifecycle managed in the **API layer**:

```python
# API Layer controls transaction
try:
    result = await service.create(session, data)
    await session.commit()
except Exception:
    await session.rollback()
    raise
```

Benefits: prevents double-commits, allows atomic transactions spanning multiple service calls.

### AuthenticatedUser Bundle Pattern

Bundles user + database session together to prevent multi-session issues in endpoint handlers.

### Domain Replacement Pattern

Recursively replaces internal domains with external domains in response data structures.

## Connection Pool Configuration

```python
create_async_engine(
    pool_size=100,          # Persistent connections
    max_overflow=200,       # Burst capacity
    pool_pre_ping=True,     # Verify connection on each use
    pool_recycle=300,       # Recycle every 5 minutes
)
```

## Entry Point

`app/main.py` — FastAPI application factory with router aggregation, middleware setup (CORS, logging, GZip), exception handlers, lifespan events.

## Related

- [[concepts/Service Layer]] — service layer pattern details
- [[concepts/Repository Layer]] — repository pattern details
- [[concepts/Response Format & Schema]] — envelope pattern
- [[concepts/Middleware & Error Handling]] — exception handling pattern
- [[sources/Tech Stack]] — framework and library dependencies
- [[syntheses/Security Analysis]] — security architecture assessment
