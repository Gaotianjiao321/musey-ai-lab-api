---
title: Configuration & Environment
date: 2026-04-16
tags:
  - configuration
  - environment
  - settings
  - museselect
category: sources
aliases:
  - Settings
  - Environment Variables
---

# Configuration & Environment

> [!info] Overview
> Configuration managed through Pydantic Settings (`app/config.py`), loading from `.env` files with sensible defaults.

## Settings Class

**File:** `app/config.py`

```python
class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )
```

> [!note] Case Sensitivity
> `case_sensitive=True` — env var names must match exactly.

## All Settings

### Application

| Setting | Type | Default | Description |
|---------|------|---------|-------------|
| `APP_NAME` | str | `"MuseSelect API"` | Application name |
| `DEBUG` | bool | `False` | Debug mode |
| `ENVIRONMENT` | str | `"production"` | Environment identifier |

### Server

| Setting | Type | Default | Description |
|---------|------|---------|-------------|
| `SERVER_HOST` | str | `"0.0.0.0"` | Bind address |
| `SERVER_PORT` | int | `5001` | HTTP port |

### Database (MySQL)

| Setting | Type | Default | Description |
|---------|------|---------|-------------|
| `MYSQL_HOST` | str | `"localhost"` | MySQL host |
| `MYSQL_PORT` | int | `3306` | MySQL port |
| `MYSQL_USER` | str | `"root"` | Database username |
| `MYSQL_PASSWORD` | str | `""` | Database password |
| `MYSQL_DATABASE` | str | `"museselect"` | Database name |

### Redis

| Setting | Type | Default | Description |
|---------|------|---------|-------------|
| `REDIS_HOST` | str | `"localhost"` | Redis host |
| `REDIS_PORT` | int | `6379` | Redis port |
| `REDIS_DB` | int | `0` | Redis database |
| `REDIS_PASSWORD` | str | `None` | Redis password (optional) |

### Authentication

| Setting | Type | Default | Description |
|---------|------|---------|-------------|
| `TOKEN_EXPIRE_DAYS` | int | `30` | Access token TTL |
| `REFRESH_TOKEN_EXPIRE_DAYS` | int | `30` | Refresh token TTL |
| `PASSWORD_BCRYPT_ROUNDS` | int | `12` | bcrypt cost factor |

### Aliyun OSS

| Setting | Type | Default | Description |
|---------|------|---------|-------------|
| `OSS_ACCESS_KEY_ID` | str | `""` | OSS access key |
| `OSS_ACCESS_KEY_SECRET` | str | `""` | OSS secret key |
| `OSS_BUCKET_NAME` | str | `"musetopia-us"` | Bucket name |
| `OSS_REGION` | str | `"us-east-1"` | Bucket region |
| `OSS_MAX_FILE_SIZE` | int | `10485760` | Max upload (10MB) |

### AI Service

| Setting | Type | Default | Description |
|---------|------|---------|-------------|
| `AI_SERVICE_URL` | str | `"https://test-aip.tiangong.tech/aigc-scheduler-server"` | Base URL |
| `AI_APP_KEY` | str | `""` | Application key |
| `AI_APP_SECRET` | str | `""` | Application secret |

### Email

| Setting | Type | Default | Description |
|---------|------|---------|-------------|
| `EMAIL_HOST` | str | `"smtp.qiye.aliyun.com"` | SMTP host |
| `EMAIL_PORT` | int | `465` | SMTP port (SSL) |
| `EMAIL_USER` | str | `""` | SMTP username |
| `EMAIL_PASSWORD` | str | `""` | SMTP password |
| `EMAIL_FROM` | str | `"team@musetech.group"` | From address |

### CORS

| Setting | Type | Default | Description |
|---------|------|---------|-------------|
| `CORS_ORIGINS` | JSON str | `'["*"]'` | Allowed origins |
| `CORS_ALLOW_CREDENTIALS` | bool | `True` | Allow cookies |

### Logging

| Setting | Type | Default | Description |
|---------|------|---------|-------------|
| `LOG_LEVEL` | str | `"INFO"` | Log level |
| `LOG_FORMAT` | str | `"json"` | Log format |

## Environment Files

| File | Purpose |
|------|---------|
| `.env` | Active environment (gitignored) |
| `.env.example` | Template with placeholder values |
| `docker/.env.example` | Docker-specific template |

## Related

- [[sources/Tech Stack]] — package dependencies that use these settings
- [[operations/Deployment & CI CD]] — environment variables for deployment
- [[standards/Security Guidelines]] — secret management rules
