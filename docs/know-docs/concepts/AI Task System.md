---
title: AI Task System
date: 2026-04-16
tags:
  - ai-tasks
  - async
  - caching
  - museselect/api
category: concepts
aliases:
  - AI Task Architecture
  - Async Task System
---

# AI Task System

> [!info] Overview
> Enables async task creation against an external AI service, with polling, Redis caching, and both authenticated and public endpoints.

## Architecture

```mermaid
sequenceDiagram
    participant Client
    participant API
    participant Redis
    participant AI as AI Service
    participant DB as MySQL

    Client->>API: POST /ai-tasks/public/create-sync
    API->>Redis: GET ai_task_result:{task_id}
    alt Cache Hit
        Redis-->>API: Cached result
        API-->>Client: Result from cache
    else Cache Miss
        API->>AI: Create task
        AI-->>API: {taskId, state: pending}
        API->>DB: Save AiTaskRecord
        API->>API: Poll loop (every 2s, max 180s)
        loop Every 2 seconds
            API->>AI: Get task status
            AI-->>API: {state, result?}
            alt state == 2 (completed)
                API->>Redis: SET ai_task_result:{task_id} (no TTL)
                AI-->>API: Return result
            end
        end
        API-->>Client: {taskId, state, result}
    end
```

## Task States

| State | Meaning | Description |
|-------|---------|-------------|
| 0 | Pending | Task queued, not yet processing |
| 1 | Processing | Task being executed |
| 2 | Completed | Task finished, result available |

## Endpoint Comparison

| Feature | Authenticated | Public |
|---------|--------------|--------|
| Base path | `/ai-tasks/create` | `/ai-tasks/public/create` |
| user_id | Real user ID | 0 (sentinel) |
| Token required | Yes | No |
| Query endpoints | `/query`, `/list` | `/public/query`, `/public/list` |
| Sync endpoint | No | `/public/create-sync` |

## Redis Caching Strategy

### Cache Key

```
ai_task_result:{task_id}
```

### Cache Behavior

| Scenario | Action |
|----------|--------|
| Cache hit (task completed) | Return cached result immediately |
| Cache miss | Call AI service, poll until completion |
| Task completes (state=2) | Cache result with **no TTL** (permanent) |
| Task pending/processing | Do NOT cache (will be polled again) |

> [!warning] Infinite Cache
> Successful task results are cached indefinitely. Intentional (AI results don't change) but Redis memory growth is unbounded. Consider TTL or LRU policy for production scale.

## Sync Endpoint Flow

```python
POST /ai-tasks/public/create-sync
1. Create task via external AI service
2. Poll every 2 seconds for completion
3. Return when state=2 (completed) or timeout at 180s
4. Cache successful results in Redis (no TTL)
```

### Thread Offloading

AI service client uses `requests` (sync), not `aiohttp` (async). Blocking HTTP calls wrapped with `asyncio.to_thread()` to avoid blocking the event loop.

### Parallel Task Detail Fetching

When querying multiple tasks, details fetched in parallel via `asyncio.gather()` instead of sequential polling.

## Domain Replacement

```
Outbound: museselect.com -> tiangong.tech  (internal routing)
Inbound:  tiangong.tech -> museselect.com  (public response)
```

See [[concepts/Domain Replacement Strategy]] for complete mapping.

## Database Integration

Each task submission creates an [[entities/AiTaskRecord]] for local audit trail and user-specific task history.

## File Reference

| File | Purpose |
|------|---------|
| `app/utils/ai_service.py` | External AI service client |
| `app/api/v1/ai_tasks.py` | Auth + public task endpoints |
| `app/services/ai_task_record.py` | Task record CRUD |
| `app/repositories/ai_task_record.py` | Task record data access |
| `app/models/ai_task_record.py` | Task record model |
| `app/schemas/ai_task.py` | Task request/response schemas |

## Related

- [[entities/AiTaskRecord]] — task record model
- [[concepts/Domain Replacement Strategy]] — URL domain mapping
- [[concepts/API Reference#AI Tasks]] — task endpoints
- [[sources/External Integrations#AI Service]] — AI service authentication and connection config
- [[syntheses/Security Analysis]] — rate limiting gap on public endpoints
