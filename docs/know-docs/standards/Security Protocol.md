---
title: Security Protocol
date: 2026-04-16
tags:
  - security
  - guidelines
  - museselect/security
category: standards
aliases:
  - Security Guidelines
  - Security Checklist
---

# Security Protocol

> [!important] Mandatory
> These security checks must pass before **any** commit. Security is not optional.

---

## Pre-Commit Security Checklist

Before every commit:

- [ ] No hardcoded secrets (API keys, passwords, tokens)
- [ ] All user inputs validated
- [ ] SQL injection prevention (parameterized queries)
- [ ] XSS prevention (sanitized HTML)
- [ ] CSRF protection enabled
- [ ] Authentication/authorization verified
- [ ] Rate limiting on all public endpoints
- [ ] Error messages don't leak sensitive data

---

## Secret Management

### Rules

- **NEVER** hardcode secrets in source code
- **ALWAYS** use environment variables or a secret manager
- **Validate** that required secrets are present at startup
- **Rotate** any secrets that may have been exposed

### What Counts as a Secret

| Type | Examples |
|------|----------|
| API Keys | `AI_APP_KEY`, `OSS_ACCESS_KEY_ID` |
| Passwords | `MYSQL_PASSWORD`, `EMAIL_PASSWORD` |
| Tokens | JWT secrets, OAuth client secrets |
| Private Keys | SSH keys, TLS certificates |

### Safe Pattern

```python
# CORRECT: from environment
settings = Settings()
mysql_url = settings.DATABASE_URL  # From .env

# WRONG: hardcoded
DATABASE_URL = "mysql+pymysql://root:password123@localhost/db"
```

---

## Security Response Protocol

If a security issue is found:

1. **STOP** immediately
2. Use security-reviewer agent for analysis
3. Fix CRITICAL issues before continuing
4. Rotate any exposed secrets
5. Review entire codebase for similar issues

---

## OWASP Top 10 Coverage

### A01: Broken Access Control

**Status:** Mitigated

- UUID token-based authentication via Redis
- Protected endpoints verify token before access
- Only `ACTIVATED` users can authenticate

### A02: Cryptographic Failures

**Status:** Mitigated

- Passwords hashed with bcrypt (12 rounds)
- No plaintext passwords stored or transmitted
- Password excluded from all response schemas

### A03: Injection

**Status:** Mitigated

- SQLModel uses parameterized queries
- Ordering fields validated against whitelist
- Pydantic validates all input schemas

### A04: Insecure Design

**Status:** Partial

> [!warning] Improvement Needed
> - Rate limiting missing on login and public endpoints
> - Token TTL too long (30 days)
> - No token rotation

### A05: Security Misconfiguration

**Status:** Good

- CORS explicitly configured
- Debug mode off in production
- Error details hidden in production responses
- Non-root Docker user (`appuser`)

### A06: Vulnerable Components

**Status:** Partial

> [!tip] Action Needed
> - Remove unused `python-jose` dependency
> - Pin dependency versions in requirements.txt
> - Regular dependency audit

### A07: Authentication Failures

**Status:** Partial

> [!warning] Improvement Needed
> - No rate limiting on login
> - No account lockout after failed attempts
> - No multi-factor authentication

### A08: Software and Data Integrity Failures

**Status:** Good

- File uploads validated (type, size)
- OSS Post Policy with expiration
- Signed AI service requests with timestamp

### A09: Security Logging and Monitoring

**Status:** Good

- Structured logging with structlog
- Request/response logging middleware
- Connection pool monitoring

### A10: Server-Side Request Forgery (SSRF)

**Status:** Mitigated

- External service URLs are configured, not user-controlled
- AI service URL is fixed in configuration
- OSS upload uses signed Post Policy

---

## Input Validation Rules

### At API Boundaries

| Layer | Validation |
|-------|------------|
| Pydantic schemas | Type checking, required fields, format validation |
| FastAPI | Path/query parameter validation |
| Service layer | Business rule validation |
| Repository layer | SQL parameterization |

### Email Validation

```python
from pydantic import EmailStr

class RegisterRequest(BaseModel):
    email: EmailStr  # Validates format automatically
```

### File Upload Validation

```python
# Validate extension
if file.content_type not in ALLOWED_TYPES:
    raise BadRequestException("File type not allowed")

# Validate size
if file.size > settings.OSS_MAX_FILE_SIZE:
    raise BadRequestException("File too large")
```

---

## Current Security Gaps

| Gap | Severity | Location |
|-----|----------|----------|
| No rate limiting on login | HIGH | `kol_auth.py` |
| No rate limiting on public AI endpoints | HIGH | `ai_tasks.py` |
| Long token TTL (30 days) | MEDIUM | `config.py` |
| No client fingerprint binding | MEDIUM | `security.py` |
| Infinite Redis cache growth | MEDIUM | `ai_tasks.py` |
| Hardcoded domain strings | LOW | Multiple |
| Unused python-jose dependency | LOW | `requirements.txt` |
