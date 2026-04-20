---
title: Wiki Schema
date: 2026-04-20
tags:
  - schema
  - conventions
  - wiki-meta
---

# Wiki Schema

> [!info] Purpose
> This file tells the LLM how the wiki is structured, what conventions to follow, and what workflows to execute.

---

## Directory Structure

```
docs/know-docs/
├── index.md            # Content catalog of ALL pages
├── log.md              # Chronological activity log
├── schema.md           # This file — wiki conventions
├── entities/           # Entity pages (User, AiTaskRecord)
├── concepts/           # Concept pages (auth, tasks, etc.)
├── sources/            # Source docs (tech stack, config)
├── syntheses/          # Synthesis pages (architecture, security)
├── operations/         # Operations (deployment, testing)
└── standards/          # Development standards
```

### Category Definitions

| Category | What Belongs Here | Examples |
|----------|------------------|----------|
| **entities** | Database models, domain objects | User, AiTaskRecord |
| **concepts** | Systems, flows, patterns | Authentication, AI Task System |
| **sources** | Configurations, dependencies | Tech Stack, Configuration |
| **syntheses** | Cross-cutting analysis | Architecture, Security Analysis |
| **operations** | Deployment, CI/CD | Docker, Testing Setup |
| **standards** | Coding conventions | Git Workflow, Testing Standards |

---

## Page Conventions

### Frontmatter

Every page MUST have YAML frontmatter:

```yaml
---
title: Page Title
date: 2026-04-20
tags:
  - tag1
  - tag2
category: entities    # One of: entities, concepts, sources, syntheses, operations, standards
---
```

### Naming

- **Files:** `Title Case.md` — descriptive, noun-phrase names
- **Links:** Use wikilinks `[[Page Title]]` — no file extension needed
- **Headings:** Sentence case

### Content Structure

```markdown
# Title

> [!info] One-line summary
> Brief description of what this page covers.

## Overview

High-level description.

## Details

Implementation details, code examples, diagrams.

## Related

- [[Related Page 1]] — brief description
```

### Callouts

| Callout | Usage |
|---------|-------|
| `> [!info]` | General information, summaries |
| `> [!important]` | Critical decisions, design rationale |
| `> [!warning]` | Risks, concerns, open issues |
| `> [!tip]` | Helpful patterns, recommendations |

---

## Tag Taxonomy

### Project Tags

| Tag | Meaning |
|-----|---------|
| `#auth` | Authentication and authorization |
| `#user` | User management |
| `#ai-task` | AI task processing |
| `#file` | File upload/storage |
| `#security` | Security concerns |
| `#api` | API endpoints |

### Meta Tags

| Tag | Meaning |
|-----|---------|
| `#wiki-meta` | Wiki infrastructure pages |
| `#entity` | Database entity |
| `#concept` | System concept or pattern |
| `#source` | Configuration or reference doc |

---

## Maintenance Workflows

### On Ingest (New Knowledge)

1. Read the new source material
2. Determine which category it belongs to
3. Create or update the relevant page
4. Update `index.md` with the new entry

### On Query (Answering Questions)

1. Search relevant pages via `index.md` and wikilinks
2. Synthesize an answer with citations