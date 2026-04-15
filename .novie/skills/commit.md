---
name: commit
description: Conventional commits and small, reviewable changesets for Builder-driven work.
---

# Commit guidelines

- Use clear commit messages: `type(scope): summary` (e.g. `feat(api): add user endpoint`).
- Prefer one story per commit series; squash locally only if the repo policy requires it.
- Run `git status` before commit; do not commit secrets, `.env`, or build artifacts.
- Stage with `git add -p` when changes are mixed; avoid `git add -A` blind commits unless intentional.
