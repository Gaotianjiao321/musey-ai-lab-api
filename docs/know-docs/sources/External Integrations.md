---
title: External Integrations
date: 2026-04-16
tags:
  - external-services
  - oss
  - ai-service
  - email
  - museselect/external
category: sources
aliases:
  - External Services
  - Third-party Integrations
---

# External Integrations

> [!info] Overview
> Three external services: **Aliyun OSS** for file storage, **AI Service** for task processing, **SMTP Email** for notifications.

---

## Aliyun OSS

**File:** `app/utils/oss.py` | **SDK:** `alibabacloud-oss-v2` 1.2.5 | **Bucket:** `musetopia-us` (us-east-1)

### Upload Flow

1. Validate file type and size
2. Generate UUID object key: `{year}/{month}/{day}/{uuid}.{ext}`
3. Build Post Policy with expiration and conditions
4. Sign with OSS4-HMAC-SHA256
5. POST file with policy + signature
6. Replace domain in URL for response

### Post Policy

```json
{
  "expiration": "2026-04-15T12:00:00Z",
  "conditions": [
    {"bucket": "musetopia-us"},
    ["starts-with", "$key", "2026/04/15/"],
    ["content-length-range", 0, 10485760]
  ]
}
```

### Domain Replacement

Internal: `musetopia-us.oss-us-east-1.aliyuncs.com` → External: `musetopia-us.museselect.com`

See [[concepts/Domain Replacement Strategy]].

### Singleton Pattern

`OSSUploader` uses classmethod `get_instance()` for shared connection pool.

---

## AI Service

**File:** `app/utils/ai_service.py` | **Base URL:** `https://test-aip.tiangong.tech/aigc-scheduler-server`

### Authentication

Three custom headers per request:

| Header | Format | Description |
|--------|--------|-------------|
| `x-key` | `string` | Application key |
| `x-timestamp` | `ISO 8601` | Request timestamp |
| `x-signature` | `MD5(key + secret + timestamp)` | Request signature |

### Connection Configuration

Uses `requests.Session()` with HTTPAdapter: `pool_connections=10`, `pool_maxsize=100`, retry with 3 attempts for 502/503/504.

### Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| `POST` | `/aigc/v1/task/createAiTask` | Create new AI task |
| `POST` | `/aigc/v1/task/new/getAiTask` | Get task status/result |

### Domain Replacement

Outbound: external domain → `tiangong.tech` (internal routing). Inbound: `tiangong.tech` → external domain (public response).

### Lifespan Integration

`AIServiceClient` singleton with `close()` method integrated into FastAPI lifespan for cleanup on shutdown.

See [[concepts/AI Task System]] for task flow details.

---

## Email Service

**File:** `app/utils/email.py` | **Library:** `aiosmtplib` 3.0.0

### Configuration

| Setting | Value |
|---------|-------|
| Host | `smtp.qiye.aliyun.com` |
| Port | 465 (SSL) |
| From | `team@musetech.group` |

### Templates

| Template | Purpose |
|----------|---------|
| Welcome | New user registration |
| Password Reset | Reset with token link |
| Verification | Email verification code |

### Singleton Pattern

`EmailService.get_instance()` for shared SMTP connection.

---

## Related

- [[concepts/AI Task System]] — AI service integration in task flow
- [[concepts/Domain Replacement Strategy]] — domain mapping for OSS and AI service
- [[sources/Configuration & Environment]] — all external service settings
- [[syntheses/Security Analysis]] — AI service signature authentication
