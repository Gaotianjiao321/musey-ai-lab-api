---
title: API Reference
date: 2026-04-20
tags:
  - api
  - reference
  - endpoints
category: concepts
aliases:
  - Endpoints
  - API Endpoints
---

# API Reference

> [!info] Base URL
> All endpoints are under `/api/v1`

## Health Check

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/health` | No | Health check |

## User Authentication

**Base:** `/user/auth` | **File:** `app/api/v1/auth.py`

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/register` | No | Register new user |
| POST | `/login` | No | Login user |
| POST | `/refresh` | No | Refresh access token |
| GET | `/me` | Yes | Get current user info |
| POST | `/change-password` | Yes | Change password |

### Register

```json
POST /user/auth/register
{
  "email": "user@example.com",
  "password": "password123",
  "first_name": "John",
  "last_name": "Doe"
}

Response 201:
{
  "success": true,
  "data": {
    "id": 1,
    "email": "user@example.com",
    "first_name": "John",
    "last_name": "Doe",
    "access_token": "eyJ...",
    "refresh_token": "eyJ...",
    "token_type": "bearer",
    "expires_in": 1800
  }
}
```

### Login

```json
POST /user/auth/login
{
  "email": "user@example.com",
  "password": "password123"
}

Response 200:
{
  "success": true,
  "data": {
    "access_token": "eyJ...",
    "refresh_token": "eyJ...",
    "token_type": "bearer",
    "expires_in": 1800
  }
}
```

### Refresh Token

```json
POST /user/auth/refresh
{
  "refresh_token": "eyJ..."
}

Response 200:
{
  "success": true,
  "data": {
    "access_token": "eyJ...",
    "refresh_token": "eyJ...",
    "token_type": "bearer",
    "expires_in": 1800
  }
}
```

## User Management

**Base:** `/user` | **File:** `app/api/v1/users.py`

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/me` | Yes | Get current user |
| PUT | `/me` | Yes | Update current user |

### Update User

```json
PUT /user/me
Authorization: Bearer <access_token>
{
  "first_name": "Jane",
  "last_name": "Smith"
}

Response 200:
{
  "success": true,
  "data": {
    "id": 1,
    "email": "user@example.com",
    "first_name": "Jane",
    "last_name": "Smith",
    "created_at": "2026-04-20T10:00:00"
  }
}
```

## AI Tasks

**Base:** `/ai-tasks` | **File:** `app/api/v1/ai_tasks.py`

### Authenticated

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/create` | Yes | Create AI task |
| POST | `/query` | Yes | Query task list with pagination |
| POST | `/list` | Yes | List all tasks without pagination |

### Public

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/public/create` | No | Create AI task (public) |
| POST | `/public/query` | No | Query public task list |
| POST | `/public/list` | No | List all public tasks |
| POST | `/public/create-sync` | No | Create + poll result (180s timeout) |

### Create AI Task

```json
POST /ai-tasks/create
Authorization: Bearer <access_token>
{
  "model_name": "dify",
  "task_type": "sdp_tryon3",
  "params": {...},
  "biz_type": "optional"
}

Response 201:
{
  "success": true,
  "data": {
    "successful": true,
    "code": 0,
    "message": "success",
    "data": {
      "taskId": "...",
      "businessId": "..."
    }
  }
}
```

## Files

**Base:** `/files` | **File:** `app/api/v1/files.py`

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/upload` | No | Upload single file |
| POST | `/upload-multiple` | No | Upload multiple files |
| DELETE | `/delete` | No | Delete file |

### Upload File

```json
POST /files/upload
Content-Type: multipart/form-data
file: <binary>
folder: "optional/path"

Response 200:
{
  "success": true,
  "data": {
    "url": "https://domain.com/path/file.jpg",
    "filename": "file.jpg",
    "size": 1024,
    "content_type": "image/jpeg"
  }
}
```

## Response Format

All responses use the standard envelope format:

```json
{
  "success": true,
  "data": {...},
  "error": null
}
```

Error responses:

```json
{
  "success": false,
  "data": null,
  "error": "Error message"
}
```

## Related

- [[entities/User]] — user model
- [[entities/AiTaskRecord]] — AI task model
- [[concepts/Authentication System]] — auth flows
- [[concepts/Response Format & Schema]] — response envelope