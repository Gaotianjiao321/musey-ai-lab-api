---
title: Quality Assurance Standards
date: 2026-04-16
tags:
  - testing
  - standards
  - tdd
  - museselect
category: standards
aliases:
  - Testing Requirements
  - TDD
---

# Quality Assurance Standards

> [!info] Overview
> Testing requirements and conventions for MuseSelect Server. Minimum 80% coverage with TDD methodology.

---

## Coverage Requirements

| Metric | Target |
|--------|--------|
| Minimum coverage | **80%** |
| Unit tests | Required for all functions |
| Integration tests | Required for API endpoints, DB operations |
| E2E tests | Required for critical user flows |

---

## Test Types

### 1. Unit Tests

Test individual functions, utilities, and components in isolation.

```python
async def test_hash_password_returns_string():
    hashed = await hash_password("test_password")
    assert isinstance(hashed, str)
    assert hashed.startswith("$2b$")  # bcrypt prefix
```

### 2. Integration Tests

Test API endpoints with database interactions.

```python
async def test_register_creates_user(client):
    response = await client.post("/api/v1/kol/users/register", json={
        "email": "test@example.com",
        "password": "SecurePass123!",
        "first_name": "Test",
    })
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "password" not in str(data["data"])
```

### 3. E2E Tests

Test complete user flows from registration to protected endpoint access.

```python
async def test_full_auth_flow(client):
    # 1. Register
    await client.post("/api/v1/kol/users/register", json=register_data)

    # 2. Login
    resp = await client.post("/api/v1/kol/auth/login", json=login_data)
    token = resp.json()["data"]["access_token"]

    # 3. Access protected endpoint
    resp = await client.get(
        "/api/v1/kol/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
```

---

## Test-Driven Development (TDD)

**MANDATORY workflow for new features and bug fixes:**

```mermaid
graph LR
    A[RED: Write failing test] --> B[GREEN: Write minimal implementation]
    B --> C[IMPROVE: Refactor with confidence]
    C --> A
```

### RED-GREEN-IMPROVE Cycle

1. **RED**: Write test first, run it — it should FAIL
2. **GREEN**: Write minimal implementation to pass the test
3. **IMPROVE**: Refactor both test and implementation
4. **VERIFY**: Check coverage meets 80% minimum

---

## Test Structure (AAA Pattern)

**Arrange-Act-Assert:**

```python
async def test_cosine_similarity_orthogonal_vectors():
    # Arrange
    vector1 = [1, 0, 0]
    vector2 = [0, 1, 0]

    # Act
    similarity = calculate_cosine_similarity(vector1, vector2)

    # Assert
    assert similarity == 0.0
```

### Test Naming

Use descriptive names that explain the behavior under test:

```python
# Good: describes the scenario and expected outcome
test("returns empty array when no markets match query")
test("throws error when API key is missing")
test("falls back to substring search when Redis is unavailable")

# Bad: vague or redundant
test("test1")
test("returns data")
test("works correctly")
```

---

## Test Troubleshooting

When tests fail:

1. Check test isolation (tests shouldn't depend on execution order)
2. Verify mocks are correct (right methods, right return values)
3. Fix implementation, NOT tests (unless tests are wrong)
4. Run individual test to isolate the failure

```bash
# Run single test
pytest tests/test_api/test_kol_auth.py::test_login_success -v

# Run with coverage for specific module
pytest --cov=app.services.kol_auth --cov-report=term-missing
```

---

## Mocking Guidelines

```python
# Good: mock at the right abstraction level
@pytest.fixture
def mock_redis():
    return AsyncMock(spec=redis.AsyncRedis)

# Good: use factory-boy for test data
class KolUserFactory(factory.Factory):
    class Meta:
        model = KolUser
    email = factory.Sequence(lambda n: f"user{n}@example.com")
    password = "hashed_password"
```

> [!warning] Don't Mock the Database in Integration Tests
> Integration tests should hit a real test database, not mocks. Mocking led to issues where mocked tests pass but actual migrations fail.

---

## Coverage Configuration

```toml
[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
addopts = "-v --cov=app --cov-report=term-missing"
```

The `term-missing` reporter shows exactly which lines are not covered.
