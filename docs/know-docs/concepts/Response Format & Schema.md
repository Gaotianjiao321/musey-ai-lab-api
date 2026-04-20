---
title: Response Format & Schema
date: 2026-04-16
tags:
  - schema
  - response-format
  - pydantic
  - museselect/api
category: concepts
aliases:
  - API Schema
  - Response Envelope
---

# Response Format & Schema

> [!info] Overview
> All API responses follow a consistent envelope pattern using Pydantic generics. Request validation handled by FastAPI's built-in Pydantic integration.

## Response Envelope

### ResponseBase

**File:** `app/schemas/base.py`

```python
class ResponseBase(BaseModel, Generic[T]):
    success: bool
    data: T | None = None
    error: ErrorResponse | None = None
    message: str | None = None
```

### ErrorResponse

```python
class ErrorResponse(BaseModel):
    code: str
    message: str
    details: dict | None = None
```

### PaginatedResponseBase

```python
class PaginatedResponseBase(BaseModel, Generic[T]):
    success: bool
    data: list[T] | None = None
    total: int = 0
    page: int = 1
    page_size: int = 10
    error: ErrorResponse | None = None
    message: str | None = None
```

## Usage Examples

```python
# Success
ResponseBase[UserData](success=True, data=user_data)

# Paginated
PaginatedResponseBase[ProductItem](
    success=True, data=products, total=total_count, page=page, page_size=page_size
)

# Error
ResponseBase[None](
    success=False,
    error=ErrorResponse(code="NOT_FOUND", message="User not found"),
)
```

## Validation Error Format

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request validation failed",
    "details": [{ "loc": ["body", "email"], "msg": "value is not a valid email address" }]
  },
  "data": null
}
```

## Password Exclusion

> [!important] Security
> The `password` field is excluded from ALL response schemas via Pydantic's `model_config`.

## Schema Inventory

| File | Key Schemas |
|------|-------------|
| `app/schemas/base.py` | ResponseBase, PaginatedResponseBase |
| `app/schemas/common.py` | HealthCheckResponse, MessageResponse |
| `app/schemas/auth.py` | LoginRequest, TokenResponse, AuthenticatedResponse |
| `app/schemas/kol_user.py` | RegisterRequest, UserResponse, Profile schemas |
| `app/schemas/product.py` | ProductResponse, ProductListItem |
| `app/schemas/featured_product.py` | FeaturedProductResponse, TagResponse |
| `app/schemas/product_content.py` | ProductContentResponse, ProductContentDetail |
| `app/schemas/ai_task.py` | AiTaskCreateRequest, AiTaskResponse |
| `app/schemas/file.py` | FileUploadResponse, FileDeleteRequest |

## Pagination

All paginated endpoints support `page` (default: 1) and `page_size` (default: 10, max: 100).

## Related

- [[syntheses/Architecture & Design Patterns]] — envelope pattern in layered architecture
- [[concepts/Middleware & Error Handling]] — error response format consistency
- [[standards/Coding Style & Conventions]] — API response envelope pattern
