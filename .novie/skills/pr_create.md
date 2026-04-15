---
name: pr_create
description: Open a GitHub pull request (prefer draft) with a clear title and body.
---

# Pull request creation

- Prefer **draft** PRs until verification passes: `gh pr create --draft`.
- Title: concise, imperative (e.g. `Add story S1 user API`).
- Body must include:
  - Summary of changes
  - Stories / acceptance criteria addressed
  - How you validated (commands run)
  - Link to campaign or ticket if available
- Ensure `gh` is authenticated and `origin` points at the correct GitHub repo.
- Add label `novie-builder` when the repo uses labels for automation.
