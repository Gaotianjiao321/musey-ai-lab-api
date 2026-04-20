---
title: Wiki Log
date: 2026-04-20
tags:
  - wiki-meta
  - log
  - changelog
category: wiki-meta
---

# Wiki Log

> [!info] Purpose
> Append-only chronological record of all wiki operations.

---

## [2026-04-20] ingest | Template Conversion

- Converted project to template:
  - Removed: KolUser, KolUserProfile, KolUserSocialMedia, Product, FeaturedProduct, ProductContent entities
  - Added: User entity (simplified model)
  - Updated: Authentication System (UUID tokens → JWT)
  - Updated: API Reference (removed product endpoints, updated user endpoints)
- Updated infrastructure:
  - `index.md` — removed deleted entities, added User
  - `schema.md` — updated project tags
  - `developer-guide.md` — updated for template structure
- Deleted documents:
  - `entities/KolUser.md`, `entities/KolUserProfile.md`, `entities/KolUserSocialMedia.md`
  - `entities/Product.md`, `entities/FeaturedProduct.md`, `entities/ProductContent.md`
  - `concepts/Domain Replacement Strategy.md`

## [2026-04-16] ingest | Wiki Refactoring

- Restructured entire knowledge base from numbered directories to LLM Wiki pattern
- Created core wiki infrastructure files: schema.md, index.md, log.md
- Migrated 21 pages across 6 categories

## [2026-04-16] ingest | Developer Guide & Standards Renaming

- Created `developer-guide.md`
- Renamed standards files to professional names