---
title: AiTaskRecord
date: 2026-04-16
tags:
  - entity
  - ai-task
  - audit
  - museselect/db
category: entities
aliases:
  - AI Task Record
  - Task Record
---

# AiTaskRecord

> [!info] Summary
> Tracks AI task submissions and user associations with composite indexes for analytics and user history queries.

## Table: `ai_task_record`

**File:** `app/models/ai_task_record.py`

### Fields

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | BigInteger | PK | Primary key |
| `task_id` | String | Unique, Indexed | External AI task ID |
| `model_name` | String | | AI model name |
| `task_type` | String | | Task type identifier |
| `user_id` | BigInteger | Indexed | Submitting user ID |
| `biz_type` | String | Nullable, Indexed | Business type |
| `created_at` | DateTime | | Submission timestamp |

### Composite Indexes

| Index | Purpose |
|-------|---------|
| `(user_id, created_at)` | User task history with chronological ordering |
| `(model_name, task_type)` | Model usage analytics |
| `(biz_type)` | Business type filtering |

### Public Tasks

Public (unauthenticated) AI tasks use `user_id=0` as a sentinel value. See [[concepts/AI Task System]].

### Relationships

- **Many-to-One:** [[User]] — submitting user (`user_id`, not enforced as FK)

### Business Rules

- `task_id` is the external AI service's task UUID — unique constraint prevents duplicate records
- No FK constraint to KolUser table (allows `user_id=0` for public tasks)
- Records serve as an audit trail for external AI service interactions
- Successful task results cached in Redis with no TTL (see [[concepts/AI Task System]])

### Related

- [[User]] — submitting user
- [[concepts/AI Task System]] — async task flow, polling, caching
- [[concepts/API Reference#AI_Tasks]] — authenticated and public task endpoints
