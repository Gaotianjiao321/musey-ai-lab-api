---
title: Repository Layer
date: 2026-04-16
tags:
  - repository
  - data-access
  - museselect/db
category: concepts
aliases:
  - Repositories
  - Data Access Layer
---

# Repository Layer

> [!info] Role
> Repositories encapsulate all database operations. They use SQLModel/SQLAlchemy for query building and always use `flush()` instead of `commit()` to let callers control transaction boundaries.

## Repository Inventory

| Repository | File | Entity |
|------------|------|--------|
| `KolUserRepository` | `app/repositories/kol_user.py` | KolUser, KolUserProfile, KolUserSocialMedia |
| `ProductRepository` | `app/repositories/product.py` | Product |
| `FeaturedProductRepository` | `app/repositories/featured_product.py` | FeaturedProduct |
| `ProductContentRepository` | `app/repositories/product_content.py` | ProductContent |
| `AiTaskRecordRepository` | `app/repositories/ai_task_record.py` | AiTaskRecord |

## Common Patterns

### CRUD Interface

```python
class Repository:
    def create(self, session, data) -> Model        # Insert record
    def get_by_id(self, session, id) -> Model|None  # Fetch by ID
    def update(self, session, id, data) -> Model    # Update fields
    def delete(self, session, id) -> None           # Hard delete
```

### Flush Only

```python
async def create(self, session, data):
    record = self.model(**data)
    session.add(record)
    await session.flush()  # Not commit!
    return record
```

## ProductRepository — Filtering Pattern

```python
stmt = select(Product)
if category1: stmt = stmt.where(Product.jv_category1 == category1)
if country: stmt = stmt.where(Product.country == country)
if keyword: stmt = stmt.where(Product.product_title.ilike(f"%{keyword}%"))

# Whitelist ordering
if ordering in ALLOWED_ORDER_FIELDS:
    stmt = stmt.order_by(getattr(Product, ordering))

# Pagination
total = await session.scalar(select(func.count()).select_from(stmt.subquery()))
stmt = stmt.offset((page-1) * page_size).limit(page_size)
```

> [!important] SQL Injection Prevention
> Ordering fields validated against whitelist before being applied.

## FeaturedProductRepository — JOIN Pattern

```python
stmt = (
    select(FeaturedProduct, Product)
    .join(Product, FeaturedProduct.spu_code == Product.jv_spu)
    .where(FeaturedProduct.tag == tag)
)
```

## ProductContentRepository — Deduplication

```python
# ROW_NUMBER() OVER (PARTITION BY video_url ORDER BY likes_count DESC)
subquery = (
    select(
        ProductContent,
        func.row_number().over(
            partition_by=ProductContent.video_url,
            order_by=ProductContent.likes_count.desc()
        ).label("rn")
    ).subquery()
)
stmt = select(subquery).where(subquery.c.rn == 1)
```

## Related

- [[concepts/Service Layer]] — services call repositories, flush-not-commit pattern
- [[syntheses/Architecture & Design Patterns]] — repository pattern in layered architecture
- [[entities/Product]] — repository filtering with whitelist ordering validation
