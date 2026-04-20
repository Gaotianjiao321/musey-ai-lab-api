---
title: Version Control Standards
date: 2026-04-16
tags:
  - git
  - workflow
  - conventions
  - museselect
category: standards
aliases:
  - Git Workflow
  - Commit Convention
---

# Version Control Standards

> [!info] Overview
> Standardized Git practices for MuseSelect Server. Covers commit messages, branching, and PR process.

---

## Commit Message Format

```
<type>: <description>

<optional body>
```

### Types

| Type | Description | Example |
|------|-------------|---------|
| `feat` | New feature | `feat: add sync create AI task endpoint with polling` |
| `fix` | Bug fix | `fix: handle null token in verify_token` |
| `refactor` | Code refactoring (no behavior change) | `refactor: extract domain replacement to utility` |
| `docs` | Documentation only | `docs: update API reference for product endpoints` |
| `test` | Test additions or changes | `test: add integration tests for auth flow` |
| `chore` | Maintenance tasks | `chore: update dependencies` |
| `perf` | Performance improvements | `perf: batch product lookups in content service` |
| `ci` | CI/CD changes | `ci: add health check to Dockerfile` |

### Rules

- Description is lowercase, imperative mood ("add" not "added")
- No period at the end
- Body explains **what** and **why**, not **how** (the diff shows how)

### Examples

```
feat: replace OSS domain with display domain in file upload response
```

```
feat: add Redis caching and domain replacement for AI tasks

Cache successful AI task results in Redis to avoid repeated
external service calls. Replace internal domains with public
domains in API responses.
```

---

## Branching Strategy

| Branch | Purpose |
|--------|---------|
| `master` | Production-ready code |
| `test` | Staging/testing environment |
| `feature/*` | Feature development |
| `fix/*` | Bug fixes |
| `hotfix/*` | Urgent production fixes |

### Branch Naming

```
feature/ai-task-caching
fix/auth-token-revocation
hotfix/oss-domain-replacement
```

---

## Pull Request Workflow

### Creating a PR

1. **Analyze full commit history** (not just latest commit)
2. Use `git diff [base-branch]...HEAD` to see all changes
3. Draft comprehensive PR summary
4. Include test plan with TODOs
5. Push with `-u` flag if new branch

### PR Summary Template

```markdown
## Summary
- What was done (1-3 bullet points)

## Test plan
- [ ] Test scenario 1
- [ ] Test scenario 2
- [ ] Edge case verification

## Notes
- Any caveats or decisions worth mentioning
```

### Pre-Review Checklist

Before requesting PR review:

- [ ] All automated checks (CI/CD) are passing
- [ ] Merge conflicts are resolved
- [ ] Branch is up to date with target branch
- [ ] Commit messages follow convention
- [ ] No debug prints or console.log left
- [ ] No commented-out code blocks

---

## Useful Commands

```bash
# See all changes on current branch vs main
git diff master...HEAD

# Create PR with gh CLI
gh pr create --title "title" --body "$(cat <<'EOF'
## Summary
- Bullet points here
EOF
)"

# View PR comments
gh api repos/{owner}/{repo}/pulls/{number}/comments
```

---

## Commit Safety Rules

- **NEVER** hardcode secrets or credentials
- **NEVER** commit `.env` files
- **NEVER** use `git push --force` on shared branches
- **NEVER** skip hooks (`--no-verify`) unless explicitly requested
- **NEVER** bypass GPG signing unless explicitly requested
- Always create **NEW commits** rather than amending, unless explicitly requested
