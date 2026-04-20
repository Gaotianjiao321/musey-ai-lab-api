---
title: Review Standards
date: 2026-04-16
tags:
  - code-review
  - standards
  - quality
  - museselect
category: standards
aliases:
  - Code Review
  - Review Checklist
---

# Review Standards

> [!info] Overview
> Mandatory code review process to ensure quality, security, and maintainability before any code is merged.

---

## When Review is Mandatory

**MANDATORY review triggers:**

- After writing or modifying code
- Before any commit to shared branches
- When security-sensitive code is changed (auth, payments, user data)
- When architectural changes are made
- Before merging pull requests

### Pre-Review Requirements

Before requesting review, ensure:

- [ ] All automated checks (CI/CD) are passing
- [ ] Merge conflicts are resolved
- [ ] Branch is up to date with target branch

---

## Review Checklist

### Code Quality

- [ ] Code is readable and well-named
- [ ] Functions are focused (<50 lines)
- [ ] Files are cohesive (<800 lines)
- [ ] No deep nesting (>4 levels)
- [ ] Errors are handled explicitly
- [ ] No hardcoded secrets or credentials
- [ ] No print/debug statements left
- [ ] Type annotations present

### Security

- [ ] No hardcoded credentials (API keys, passwords, tokens)
- [ ] SQL injection prevention (parameterized queries)
- [ ] XSS prevention (sanitized HTML)
- [ ] Path traversal prevention (sanitized file paths)
- [ ] Authentication bypasses prevented
- [ ] Rate limiting on public endpoints

### Performance

- [ ] N+1 queries prevented (use JOINs or batching)
- [ ] Missing pagination added
- [ ] Expensive operations cached
- [ ] Unbounded queries constrained

### Testing

- [ ] Tests exist for new functionality
- [ ] Test coverage meets 80% minimum
- [ ] Tests follow AAA pattern
- [ ] Test names are descriptive

---

## Review Severity Levels

| Level | Meaning | Action |
|-------|---------|--------|
| **CRITICAL** | Security vulnerability or data loss risk | **BLOCK** — must fix before merge |
| **HIGH** | Bug or significant quality issue | **WARN** — should fix before merge |
| **MEDIUM** | Maintainability concern | **INFO** — consider fixing |
| **LOW** | Style or minor suggestion | **NOTE** — optional |

### Approval Criteria

| Decision | Condition |
|----------|-----------|
| **Approve** | No CRITICAL or HIGH issues |
| **Warning** | Only HIGH issues (merge with caution) |
| **Block** | CRITICAL issues found |

---

## Review Workflow

```
1. Run git diff to understand changes
2. Check security checklist first
3. Review code quality checklist
4. Run relevant tests
5. Verify coverage >= 80%
6. Use code-reviewer agent for detailed review
```

---

## Common Issues to Catch

### Security Vulnerabilities

| Issue | Detection | Fix |
|-------|-----------|-----|
| Hardcoded credentials | Search for `password=`, `key=`, `secret=` | Use environment variables |
| SQL injection | String concatenation in queries | Use parameterized queries |
| XSS | Unescaped user input in HTML | Sanitize input |
| Path traversal | Unsanitized file paths | Validate against whitelist |
| CSRF | State-changing GET requests | Use POST/PUT/DELETE |
| Auth bypass | Missing token verification | Add auth dependency |

### Code Quality

| Issue | Detection | Fix |
|-------|-----------|-----|
| Large functions | >50 lines | Split into smaller functions |
| Large files | >800 lines | Extract modules |
| Deep nesting | >4 levels | Use early returns |
| Missing error handling | Bare except/pass | Handle explicitly |
| Missing tests | Coverage report | Add test coverage |

### Performance

| Issue | Detection | Fix |
|-------|-----------|-----|
| N+1 queries | Multiple DB calls in loop | Use JOINs or batching |
| Missing pagination | No LIMIT in queries | Add page_size limit |
| Unbounded queries | No WHERE clause | Add constraints |
| Missing caching | Repeated expensive operations | Cache results |
