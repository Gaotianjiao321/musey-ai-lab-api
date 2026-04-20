---
title: Middleware & Error Handling
date: 2026-04-16
tags:
  - middleware
  - error-handling
  - exceptions
  - museselect
category: concepts
aliases:
  - Middleware
  - Exception Handling
---

# Middleware & Error Handling

> [!info] Overview
> FastAPI middleware stack: CORS -> Logging -> GZip -> Route Handler. Global exception handlers convert Python exceptions into standardized JSON error responses.

## Middleware Stack

```
Request -> CORS Middleware -> Logging Middleware -> GZip Middleware -> Route Handler
Response <- CORS Middleware <- Logging Middleware <- Route Handler
```

### CORS Middleware

**File:** `app/middleware/cors.py`

| Environment | Origins |
|-------------|---------|
| Development | `*` or localhost |
| Production | `museselect.tiangong.site`, `alpha.museselect.ai`, localhost variants |

> [!warning] Credentials + Wildcard
> `allow_credentials=True` with `allow_origins=["*"]` is rejected by browsers. In production, origins must be explicit.

### Logging Middleware

**File:** `app/middleware/logging.py`

Each request logs: method, path, query, status_code, duration, client IP, user-agent. Adds `X-Process-Time` header to response.

### GZip Middleware

Enabled for responses larger than 1000 bytes.

## Exception Hierarchy

**File:** `app/exceptions/`

```
AppException (base)
├── HTTPException
│   ├── NotFoundException (404)
│   ├── BadRequestException (400)
│   ├── UnauthorizedException (401)
│   ├── ForbiddenException (403)
│   └── InternalServerErrorException (500)
├── AuthException
│   ├── InvalidTokenException
│   ├── TokenExpiredException
│   └── AuthenticationRequiredException
└── ValidationException
```

### AppException Base

```python
class AppException(Exception):
    def __init__(self, code, message, status_code=500, details=None):
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details
```

## Global Exception Handlers

**File:** `app/middleware/error_handler.py`

| Handler | Trigger | Status |
|---------|---------|--------|
| AppException handler | Custom app exceptions | Varies |
| Validation error handler | RequestValidationError | 422 |
| 404 handler | Not found | 404 |
| 405 handler | Method not allowed | 405 |
| Generic exception handler | Any unhandled Exception | 500 |

> [!important] Debug Mode Safety
> Error details only included when `DEBUG=True`. Production returns generic messages.

## Standard Error Response

```json
{
  "success": false,
  "error": { "code": "ERROR_CODE", "message": "Description", "details": {} },
  "data": null
}
```

## Related

- [[concepts/Response Format & Schema]] — error response envelope consistency
- [[syntheses/Architecture & Design Patterns]] — exception handling pattern in layered architecture
- [[sources/Configuration & Environment]] — DEBUG setting controls error detail exposure
