---
title: User
date: 2026-04-20
tags:
  - entity
  - user
  - authentication
category: entities
aliases:
  - User Model
---

# User

> [!info] Summary
> Core user account with email/password authentication for template project.

## Table: `user`

**File:** `app/models/user.py`

### Fields

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | BigInteger | PK, auto-increment | Primary key |
| `email` | String | Unique, Indexed | Login email |
| `password` | String | | bcrypt hashed password |
| `first_name` | String | Nullable | First name |
| `last_name` | String | Nullable | Last name |
| `created_at` | DateTime | | Creation timestamp |
| `updated_at` | DateTime | | Last update timestamp |

### Password Security

| Aspect | Configuration |
|--------|---------------|
| Algorithm | bcrypt |
| Rounds | 12 (configurable via `PASSWORD_BCRYPT_ROUNDS`) |
| Library | passlib + bcrypt 4.x |
| Schema Exclusion | Password excluded from ALL response schemas |

### Related

- [[concepts/Authentication System]] — login, token, password flow
- [[concepts/API Reference]] — `/user/auth/*`, `/user/*` endpoints