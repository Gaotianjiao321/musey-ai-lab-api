---
title: Authentication System
date: 2026-04-20
tags:
  - authentication
  - security
  - jwt
category: concepts
aliases:
  - Auth System
  - JWT Auth
---

# Authentication System

> [!important] JWT Authentication
> Authentication uses **JWT tokens** with python-jose library. Stateless authentication without Redis token storage.

## Architecture

```mermaid
sequenceDiagram
    participant Client
    participant API
    participant MySQL

    Client->>API: POST /user/auth/register (email, password)
    API->>MySQL: INSERT INTO user (email, hashed_password)
    MySQL-->>API: User created
    API->>API: Generate JWT access_token + refresh_token
    API-->>Client: {access_token, refresh_token, user}

    Client->>API: GET /user/me (Bearer token)
    API->>API: Verify JWT token
    API->>MySQL: SELECT * FROM user WHERE id=?
    MySQL-->>API: User record
    API-->>Client: User data
```

## JWT Token Structure

### Access Token

```json
{
  "sub": "123",  // user_id as string
  "exp": 1704067200,  // expiration timestamp
  "type": "access"
}
```

### Refresh Token

```json
{
  "sub": "123",
  "exp": 1704672000,  // 7 days expiration
  "type": "refresh"
}
```

## Token Configuration

| Setting | Value | Description |
|---------|-------|-------------|
| `JWT_SECRET_KEY` | Configurable | Secret key for signing |
| `JWT_ALGORITHM` | HS256 | Signing algorithm |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | 30 | Access token lifetime |
| `JWT_REFRESH_TOKEN_EXPIRE_DAYS` | 7 | Refresh token lifetime |

## Core Operations

### create_access_token(user_id)

```
1. Calculate expiration = now + 30 minutes
2. Build payload: {sub: user_id, exp: expiration, type: "access"}
3. Encode with JWT_SECRET_KEY using HS256
4. Return JWT string
```

### create_refresh_token(user_id)

```
1. Calculate expiration = now + 7 days
2. Build payload: {sub: user_id, exp: expiration, type: "refresh"}
3. Encode with JWT_SECRET_KEY using HS256
4. Return JWT string
```

### verify_token(token, token_type)

```
1. Decode token with JWT_SECRET_KEY
2. If decode fails -> InvalidTokenError
3. Check payload.type matches expected token_type
4. Return payload dict
```

## Auth Flows

### Registration

```
POST /user/auth/register
1. Validate email uniqueness
2. Hash password with bcrypt (12 rounds)
3. Create User record
4. Generate access_token + refresh_token
5. Return user data + tokens
```

### Login

```
POST /user/auth/login
1. Lookup user by email
2. Verify bcrypt password
3. Generate access_token + refresh_token
4. Return tokens + user info
```

### Protected Endpoint

```
GET /user/me (Authorization: Bearer <token>)
1. Extract Bearer token from header
2. verify_token(token, "access")
3. Extract user_id from payload.sub
4. Fetch user from database
5. Return user data
```

### Token Refresh

```
POST /user/auth/refresh
1. verify_token(refresh_token, "refresh")
2. Extract user_id from payload.sub
3. Generate new access_token + refresh_token
4. Return new tokens
```

## AuthenticatedUser Bundle Pattern

```python
@dataclass
class AuthenticatedUser:
    user: User
    session: AsyncSession
```

Bundles user and database session together to prevent multi-session issues in endpoint handlers.

## Password Security

| Aspect | Configuration |
|--------|---------------|
| Algorithm | bcrypt |
| Rounds | 12 (configurable via `PASSWORD_BCRYPT_ROUNDS`) |
| Library | passlib + bcrypt 4.x |
| Schema Exclusion | Password excluded from ALL response schemas |

## File Reference

| File | Purpose |
|------|---------|
| `app/core/security.py` | JWT token creation and verification |
| `app/api/deps.py` | Auth dependencies (get_current_user) |
| `app/services/auth.py` | Login/register business logic |
| `app/api/v1/auth.py` | Auth endpoint handlers |
| `app/schemas/auth.py` | Token response schemas |
| `app/schemas/user.py` | User request/response schemas |
| `app/exceptions/auth.py` | Auth-specific exceptions |

## Related

- [[entities/User]] — user model
- [[concepts/API Reference#User Authentication]] — auth endpoints
- [[standards/Security Protocol]] — security checklist