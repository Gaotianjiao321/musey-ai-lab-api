---
title: Code Style Guide
date: 2026-04-16
tags:
  - coding-style
  - conventions
  - standards
  - museselect
category: standards
aliases:
  - Coding Style
  - Code Conventions
---

# Code Style Guide

> [!info] Overview
> Coding standards for MuseSelect Server. These rules ensure consistency, readability, and maintainability across the codebase.

---

## Immutability (CRITICAL)

**ALWAYS create new objects, NEVER mutate existing ones:**

```python
# WRONG: modifies in-place
def update_user(user: KolUser, field: str, value: Any):
    setattr(user, field, value)  # Side effect!
    return user

# CORRECT: returns new copy
def update_user(user: KolUser, field: str, value: Any) -> KolUser:
    return user.model_copy(update={field: value})  # New instance
```

**Rationale:** Immutable data prevents hidden side effects, makes debugging easier, and enables safe concurrency in async code.

---

## Core Principles

### KISS (Keep It Simple)

- Prefer the simplest solution that actually works
- Avoid premature optimization
- Optimize for clarity over cleverness

### DRY (Don't Repeat Yourself)

- Extract repeated logic into shared functions or utilities
- Avoid copy-paste implementation drift
- Introduce abstractions when repetition is real, not speculative

### YAGNI (You Aren't Gonna Need It)

- Do not build features or abstractions before they are needed
- Avoid speculative generality
- Start simple, then refactor when the pressure is real

---

## File Organization

**MANY SMALL FILES > FEW LARGE FILES:**

| Rule | Limit |
|------|-------|
| Function length | < 50 lines typical |
| File length | 200-400 lines typical, 800 max |
| Nesting depth | < 4 levels |

- High cohesion, low coupling
- Extract utilities from large modules
- Organize by feature/domain, not by type

```
app/
├── api/v1/        # Routes by domain
├── services/      # Business logic by entity
├── repositories/  # Data access by entity
├── models/        # Database models by entity
├── schemas/       # Pydantic schemas by entity
└── ...
```

---

## Error Handling

**ALWAYS handle errors comprehensively:**

- Handle errors explicitly at every level
- Provide user-friendly error messages in API responses
- Log detailed error context on the server side
- **Never silently swallow errors**

```python
# WRONG: silent failure
try:
    result = await do_something()
except Exception:
    pass  # Silent!

# CORRECT: explicit handling
try:
    result = await do_something()
except Exception as e:
    logger.error("operation_failed", error=str(e), context={...})
    raise BadRequestException("Operation failed") from e
```

---

## Input Validation

**ALWAYS validate at system boundaries:**

- Validate all user input before processing
- Use Pydantic schema-based validation
- Fail fast with clear error messages
- Never trust external data (API responses, user input, file content)

```python
# Pydantic handles validation at the boundary
class LoginRequest(BaseModel):
    email: EmailStr       # Validated email format
    password: str         # Required, non-null
```

---

## Naming Conventions

| Element | Convention | Example |
|---------|------------|---------|
| Variables/functions | `snake_case` | `get_user_by_id`, `user_id` |
| Classes/models | `PascalCase` | `KolUser`, `ProductRepository` |
| Constants | `UPPER_SNAKE_CASE` | `TOKEN_EXPIRE_DAYS`, `ALLOWED_ORDER_FIELDS` |
| Booleans | `is_`, `has_`, `should_`, `can_` prefix | `is_active`, `has_profile` |
| Private members | Leading underscore | `_validate_token` |
| Exception classes | Suffix `Exception` | `InvalidTokenException` |

### Module Naming

- Package directories: `snake_case` (`kol_users`, `featured_products`)
- Module files: `snake_case.py` (`kol_user.py`, `ai_task_record.py`)

---

## Code Smells to Avoid

### Deep Nesting

```python
# WRONG: 4+ levels of nesting
def process(data):
    if data:
        if data.user:
            if data.user.is_active:
                if data.user.has_profile:
                    return True

# CORRECT: early returns (guard clauses)
def process(data):
    if not data:
        return False
    if not data.user:
        return False
    if not data.user.is_active:
        return False
    return data.user.has_profile
```

### Magic Numbers

```python
# WRONG
await asyncio.sleep(2)
if time.time() - start > 180:

# CORRECT
POLL_INTERVAL_SECONDS = 2
SYNC_TIMEOUT_SECONDS = 180
await asyncio.sleep(POLL_INTERVAL_SECONDS)
if time.time() - start > SYNC_TIMEOUT_SECONDS:
```

### Long Functions

Split functions > 50 lines into focused pieces with clear responsibilities.

---

## Code Quality Checklist

Before marking work complete:

- [ ] Code is readable and well-named
- [ ] Functions are small (<50 lines)
- [ ] Files are focused (<800 lines)
- [ ] No deep nesting (>4 levels)
- [ ] Proper error handling
- [ ] No hardcoded values (use constants or config)
- [ ] No mutation (immutable patterns used)
- [ ] Type annotations present
- [ ] No debug prints or TODO comments left
