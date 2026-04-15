---
name: validate
description: Lint and test commands to run before handoff or PR creation.
---

# Validation

After implementing a story:

1. **Python**: if `pyproject.toml` exists, prefer `ruff check .` then `python -m pytest` (or `pytest`) when tests exist.
2. **Node**: if `package.json` has `test` or `lint`, run `npm test` / `npm run lint` as defined.
3. **Rust**: if `Cargo.toml` exists, run `cargo clippy --no-deps` and `cargo test`.
4. **Go**: if `go.mod` exists, run `go test ./...`.

If a tool is missing, skip that layer and note it in the PR description. Fix all failures you can before opening a PR.
