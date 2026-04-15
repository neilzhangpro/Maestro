# Project Agent Instructions

This file provides context for AI coding agents working in this repository.
Also read `.novie/project.toml` and `.novie/skills/` for commit, validation, and PR conventions.

## Upstream Documents (`docs/`)
The `docs/` directory contains documents produced by earlier planning stages (PRD, architecture design, epic/story breakdown, etc.). **Read these files first** to understand the full requirements and architecture before implementing any story.
See `docs/README.md` for a table of contents.

## Project Description
Maestro 项目，目前只支持 Cursor，用户希望新增对 Claude Code 的支持。通过分析仓库现有 Cursor 集成方式，以类似模式适配 Claude Code。

## Coding Patterns
- | Novie Platform Pattern: Multi-Backend AI Orchestration | Learned pattern — provider-agnostic interface layer | Established |
- > **Campaign alignment:** The MoSCoW prioritisation below directly implements the **Novie Multi-Backend AI Orchestration** pattern: provider-specific concerns are encapsulated per adapter, and the orchestrator core dispatches via a stable interface. This structure must not be flattened into a single-file implementation.
- **Chosen pattern: Layered Adapter Architecture with a Factory Dispatch Gate**
- "rationale": "Zero-dependency foundation story — nothing else can be built without it. Defines the type-safe contract (BaseCodeAgent ABC, AgentResult dataclass, AgentTimeoutError, ClaudeCodeNotInstalledError) that every adapter, factory, and test in the campaign depends on. Aligns directly with the Novie Multi-Backend AI Orchestration pattern: the stable interface must exist before any concrete provider work begins. This is the 'abstract adapter interface first' principle from the learned domain patterns."

## Current Goal
按照实现任务驱动编码 Agent，在隔离 git 工作区中生成 Claude Code 集成代码，完成适配器实现并提交 PR。

## Relevant Knowledge from Prior Campaigns

**[REPO-ANALYZE] (similarity: 0.36)**
---

## 7. Summary for Downstream Agents

> This section is written directly for the **PM Agent**, **Architect Agent**, and **Sprint Planner**.

| Signal | Detail |
|---|---|
| **Project maturity** | Early-stage / research-grade tooling |
| **Primary change surface** | `maestro.py` orchestrator loop + prompt layer |
| **Biggest architectural risk** | Monolithic structure — consider modularisation as a prerequisite sprint |
| **Tech stack confidence** | High — Python + Anthropic/OpenAI is a well-understood pattern |
| **Missing foundations** | Tests, structured logging, input validation, retry logic |
| **Recommended first sprint** | Dependency audit → modularisation → targeted feature addition |

---
  _Source: campaign:1c8625d4-469b-472c-936f-b952f8de9fd4:repo-analyze_

**[REPO-ANALYZE] (similarity: 0.35)**
---

> **⚠️ Analyst Note:** This analysis is based on inferred metadata from the repository name, user description, and known patterns of the Maestro archetype. **Direct repository file access was not performed.** The user/PM Agent should validate the actual directory structure against these assumptions and flag any divergence before the Architect Agent begins work. Key items to confirm:
> - Is this a fork of `Doriandarko/maestro`, or a ground-up build?
> - Does a `requirements.txt` / `pyproject.toml` exist, and what are the pinned versions?
> - Is there an existing `tests/` directory?
> - Are there custom agent roles beyond orchestrator/sub-agent/refiner?
  _Source: campaign:1c8625d4-469b-472c-936f-b952f8de9fd4:repo-analyze_

**[REPO-ANALYZE] (similarity: 0.35)**
# Repository Analysis: `neilzhangpro/Maestro`

> **Artifact Name:** `repo-analysis-output`
> **Source:** https://github.com/neilzhangpro/Maestro
> **Branch:** `main` (assumed)
> **Analyst:** Novie Analyst Agent

---

## 1. Project Identity

### What is Maest

## Git & PR workflow

- Use feature branches named `feat/<story-id>-short-slug` when possible.

- Prefer **draft** PRs until checks pass; see `.novie/skills/pr_create.md`.

- Follow `.novie/skills/commit.md` for commit messages.

- Run validation per `.novie/skills/validate.md` before requesting review.
