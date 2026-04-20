---
title: Service Layer
date: 2026-04-16
tags:
  - service
  - business-logic
  - museselect/service
category: concepts
aliases:
  - Services
  - Business Logic
---

# Service Layer

> [!info] Role
> Service classes contain **business rules and orchestration logic**, not HTTP concerns or raw SQL. They call repositories for data access and enforce business invariants.

## Service Inventory

| Service | File | Responsibility |
|---------|------|----------------|
| `KolAuthService` | `app/services/kol_auth.py` | Login, registration, password management |
| `KolUserService` | `app/services/kol_user.py` | User CRUD, profile, social media |
| `ProductService` | `app/services/product.py` | Product queries, filtering, pagination |
| `FeaturedProductService` | `app/services/featured_product.py` | Tagged product curation |
| `ProductContentService` | `app/services/product_content.py` | Content queries with product enrichment |
| `AiTaskRecordService` | `app/services/ai_task_record.py` | AI task record CRUD |

## Dependency Injection Pattern

```python
def get_auth_service(
    session: AsyncSession = Depends(get_session),
    user_repo: KolUserRepository = Depends(get_user_repo),
) -> KolAuthService:
    return KolAuthService(session, user_repo)
```

## KolAuthService Key Flows

### login

```
1. user_repo.get_by_email(email)
2. If not found -> NotFoundException
3. Verify bcrypt password
4. If wrong -> BadRequestException("Invalid credentials")
5. Check status == ACTIVATED
6. If not activated -> BadRequestException("Account not activated")
7. Create access_token + refresh_token
8. Return (user, token_bundle)
```

### register

```
1. Check email uniqueness (user_repo.get_by_email)
2. If exists -> BadRequestException("Email already registered")
3. Hash password with bcrypt (12 rounds)
4. Create user with status=ACTIVATED
5. Flush to DB (don't commit)
6. If social_media data provided: create and flush
7. Create access_token + refresh_token
8. Return (user, token_bundle)
```

> [!important] Registration Auto-Activation
> New users are `status=ACTIVATED`, bypassing `PENDING_REVIEW` flow.

## ProductContentService — Enrichment Pattern

```
1. Query product_content by style (deduped)
2. Collect all spu_codes from results
3. Batch query products by spu_codes
4. Build spu -> product lookup map
5. Enrich each content with its product data
6. Apply domain replacement on URLs
7. Return enriched results
```

This N+1 prevention pattern batches all product lookups into a single `IN` query.

## Transaction Boundaries

> [!warning] Flush vs Commit
> Services call `session.flush()` within the transaction but **never commit**. API layer controls commit/rollback.

```python
# Service: flushes only
await session.flush()

# API: commits or rolls back
try:
    result = await service.create(session, data)
    await session.commit()
except Exception:
    await session.rollback()
    raise
```

## Related

- [[concepts/Repository Layer]] — data access called by services
- [[syntheses/Architecture & Design Patterns]] — service layer pattern in layered architecture
- [[concepts/Authentication System]] — KolAuthService login/register flows
- [[standards/Coding Style & Conventions]] — transaction management pattern
