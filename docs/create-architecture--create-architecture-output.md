# System Architecture: Claude Code Integration for Maestro

> **Document Type:** Architecture Design  
> **Project:** `neilzhangpro/Maestro` — `feature/claude-code-support`  
> **Prepared by:** Novie Architect Agent  
> **Version:** 1.0  
> **Input:** PRD v1.0 (Novie PM Agent)  
> **Campaign Pattern Applied:** Novie Multi-Backend AI Orchestration — provider-agnostic interface layer  
> **Status:** Ready for Sprint Planning

---

## Delivery Checklist

- [x] Architecture Overview (pattern choice + rationale)
- [x] Components (name, responsibility, boundaries)
- [x] Data Model (entities, relationships, storage choices)
- [x] API Design (key contracts)
- [x] Deployment Topology (how it runs in prod)
- [x] Observability (logging, metrics, tracing)
- [x] Security (auth, authz, encryption)
- [x] Trade-offs (what was considered and rejected)

---

## Pre-Design Validations

Before proceeding to design, the following PRD assumptions are validated against campaign memory and repo analysis signals:

| Assumption | PRD Confidence | Architect Assessment | Action |
|---|---|---|---|
| A1 — Cursor uses subprocess/CLI, not Python SDK | Medium | **Confirmed probable.** Repo analysis identifies `maestro.py` as a flat-file orchestrator matching the Doriandarko/maestro pattern; external tool invocation via subprocess is canonical for this archetype. | Design proceeds on this basis; CursorAgent extraction must verify at implementation time. |
| A2 — No `BaseCodeAgent` exists | High risk | **Confirmed.** Campaign memory explicitly identifies absence of interface layer as the root problem. The monolithic `maestro.py` pattern (campaign signal) contains no adapter abstraction. | Phase 0 extraction is non-negotiable before any Phase 1 work begins. |
| A3 — Config is file-based (YAML/TOML) or env-var | Medium | **Confirmed probable.** Campaign repo analysis identifies `.env` for secrets and top-of-file constants for model selection. Design targets YAML config file + `.env` for secrets. | Architect will design for YAML; implementation must verify before config schema is merged. |
| A4 — `claude --print --output-format json` is correct headless mode | High | **Accepted.** PRD documents this as stable since 2024–2025. | Must be validated with `claude --help` before implementation sprint starts. |
| A5 — Test coverage below 30% | Medium | **Confirmed probable.** Campaign analysis explicitly states sparse/absent unit tests. | Test infrastructure is part of this feature's scope (Epic 4), not assumed to pre-exist. |
| R-07 — Async vs. sync subprocess | Medium | **Design decision required.** Campaign identifies possible `asyncio` usage. Architecture resolves this below: **synchronous subprocess.run for MVP**, with async upgrade path documented. | See ADR-04. |

---

## 1. Architecture Overview

### 1.1 Architectural Pattern

**Chosen pattern: Layered Adapter Architecture with a Factory Dispatch Gate**

```
┌─────────────────────────────────────────────────────────┐
│                    Orchestrator Layer                    │
│              maestro.py  (untouched core)               │
│         dispatches via BaseCodeAgent interface only      │
└─────────────────┬───────────────────────────────────────┘
                  │  AgentFactory.create(config)
                  ▼
┌─────────────────────────────────────────────────────────┐
│                  Provider Dispatch Gate                  │
│                    AgentFactory                         │
│         resolves agent_type → concrete adapter           │
└──────────┬──────────────────────────┬───────────────────┘
           │                          │
           ▼                          ▼
┌──────────────────┐        ┌──────────────────────────┐
│   CursorAgent    │        │     ClaudeCodeAgent       │
│  (extracted)     │        │     (new adapter)         │
│  BaseCodeAgent   │        │     BaseCodeAgent         │
└──────────────────┘        └──────────────────────────┘
           │                          │
           ▼                          ▼
┌──────────────────┐        ┌──────────────────────────┐
│  Cursor CLI      │        │  claude CLI               │
│  (subprocess)    │        │  --print --output-format  │
│                  │        │  json (subprocess)        │
└──────────────────┘        └──────────────────────────┘
```

**Rationale for layered adapter over alternatives:**

- **Not microservices:** Maestro is a single-developer CLI tool. A service mesh would be absurd over-engineering. All execution stays in-process.
- **Not plugin system (importlib/entry_points):** Adds discovery complexity with no benefit at two-provider scale. Re-evaluate at 4+ providers.
- **Not strategy pattern (inline):** Would require importing all adapters unconditionally. The factory gate keeps optional dependencies truly optional.
- **Chosen because:** The adapter pattern directly implements the **Novie Multi-Backend AI Orchestration** campaign pattern. The factory provides a clean extension point (FR-17 "Could Have") without any `if/else` sprawl in `maestro.py`. The layering is shallow enough for a single developer to hold in their head.

### 1.2 Synchronous vs. Async

**Chosen: Synchronous `subprocess.run` for MVP.** Claude Code tasks are inherently sequential within a single Maestro run (serial dispatch is enforced — see R-04). A blocking `subprocess.run` with `timeout=` is sufficient, transparent, and leaves no async machinery to debug. The `stream-json` mode (FR-11, Should Have) will require async at that point; the architecture is designed to accommodate this upgrade without breaking the sync path. See ADR-04.

### 1.3 Configuration System

**Chosen: YAML config file + `.env` for secrets.** YAML is human-writable and supports nested blocks (the `claude_code:` config section). Secrets (`ANTHROPIC_API_KEY`) remain in `.env`, consistent with existing Maestro convention. No new config dependencies are introduced.

---

## 2. Component Design

### 2.1 Component Map

```
maestro/
├── maestro.py                    ← Orchestrator core (MODIFIED: remove Cursor coupling)
├── agents/
│   ├── __init__.py
│   ├── base_agent.py             ← NEW: BaseCodeAgent, AgentResult, exceptions
│   ├── agent_factory.py          ← NEW: AgentFactory (Could Have FR-17, built now)
│   ├── cursor_agent.py           ← NEW: CursorAgent extracted from maestro.py
│   └── claude_code_agent.py      ← NEW: ClaudeCodeAgent subprocess adapter
├── config/
│   ├── __init__.py
│   ├── config_loader.py          ← MODIFIED: loads claude_code: block
│   └── models.py                 ← NEW: ClaudeCodeConfig, MaestroConfig dataclasses
├── utils/
│   ├── logging.py                ← MODIFIED: add cost_usd, num_turns log fields
│   └── exceptions.py             ← NEW (or in base_agent.py): custom exceptions
├── tests/
│   ├── test_base_agent.py        ← NEW
│   ├── test_claude_code_agent.py ← NEW
│   ├── test_cursor_agent.py      ← NEW (regression coverage)
│   └── test_agent_factory.py     ← NEW
├── .env.example                  ← MODIFIED: add ANTHROPIC_API_KEY
├── config.yaml.example           ← NEW: full config reference
└── README.md                     ← MODIFIED: Claude Code setup section
```

### 2.2 Component Responsibilities and Boundaries

#### `base_agent.py` — Interface and Contracts
**Responsibility:** Define the stable contract that all provider adapters must implement. Owns `AgentResult`, `BaseCodeAgent`, and all custom exception types.  
**Boundary:** No subprocess calls, no config loading, no logging. Pure interface.  
**Owned data:** `AgentResult` dataclass definition.

```
base_agent.py exposes:
  ├── AgentResult (dataclass)
  ├── BaseCodeAgent (ABC)
  │     └── execute(task: str, context: dict) -> AgentResult [abstract]
  ├── AgentTimeoutError(Exception)
  └── ClaudeCodeNotInstalledError(Exception)
```

#### `agent_factory.py` — Provider Dispatch Gate
**Responsibility:** Construct the correct `BaseCodeAgent` concrete implementation from config. The single point of `agent_type` branching.  
**Boundary:** Reads config, imports adapters, returns instance. No task execution logic.  
**Constraint:** `maestro.py` calls `AgentFactory.create(config)` exactly once at startup. All subsequent dispatch goes through the returned instance.

```
AgentFactory
  └── create(config: MaestroConfig) -> BaseCodeAgent
        ├── "cursor"      → CursorAgent(config.cursor)
        └── "claude-code" → ClaudeCodeAgent(config.claude_code)
```

#### `cursor_agent.py` — Cursor Adapter
**Responsibility:** Encapsulate existing Cursor subprocess invocation logic, unchanged behaviourally, inside the `BaseCodeAgent` interface.  
**Boundary:** Contains all and only Cursor-specific invocation code. Does not reference Claude Code.  
**Risk note:** This is an extraction refactor — the code moves, not changes. All pre-existing Cursor tests must pass after extraction (NFR-01).

#### `claude_code_agent.py` — Claude Code Adapter
**Responsibility:** Invoke `claude --print --output-format json` via subprocess, parse the JSON response, enforce safety controls, and return an `AgentResult`.  
**Boundary:** Contains all and only Claude Code-specific logic. Does not reference Cursor. Does not own config loading or logging infrastructure — it calls into them.

```
ClaudeCodeAgent
  ├── __init__(config: ClaudeCodeConfig)
  │     └── _verify_cli_present()   ← shutil.which("claude") check
  ├── execute(task: str, context: dict) -> AgentResult
  │     ├── _build_command(task, context) -> List[str]
  │     ├── _run_subprocess(cmd, cwd, timeout) -> str
  │     ├── _parse_response(raw_json: str) -> AgentResult
  │     └── _log_result(result: AgentResult, task_id: str)
  └── [Phase 2] resume(session_id: str, task: str, context: dict) -> AgentResult
```

#### `config/models.py` — Config Dataclasses
**Responsibility:** Typed, validated config structures. Loaded once at startup.  
**Boundary:** Pure data — no I/O, no subprocess.

#### `config/config_loader.py` — Config Loader (modified)
**Responsibility:** Read `config.yaml` + environment variables, produce a `MaestroConfig` instance.  
**Change scope:** Add parsing for the `claude_code:` block and `agent_type` field. Existing behaviour unchanged.

#### `maestro.py` — Orchestrator Core (minimally modified)
**Responsibility:** Task decomposition, pipeline control, sub-agent dispatch.  
**Change scope:** Replace any direct Cursor invocation with `AgentFactory.create(config)` at startup and `agent.execute(task, context)` at dispatch. All provider-specific logic is removed from this file.  
**Invariant:** After this change, `maestro.py` must contain zero provider-specific imports or logic (NFR-07).

### 2.3 Communication Patterns

All communication between components is **in-process Python function calls**. There is no IPC, no message queue, no HTTP. The only out-of-process communication is:
- `subprocess.run(["claude", ...])` — synchronous, blocking, with timeout
- `subprocess.run(["cursor", ...])` — existing pattern, unchanged

---

## 3. Data Model

### 3.1 Core Entities

#### `AgentResult` — The Normalised Result Object

```python
@dataclass
class AgentResult:
    success: bool           # True iff task completed without error
    output: str             # Model's primary text output; "" on error
    cost_usd: float         # Total cost in USD; 0.0 if unavailable
    num_turns: int          # Conversation turns consumed; 0 if unavailable
    session_id: str         # Provider session ID; "" for Cursor
    error: str | None       # Error message if success==False; None otherwise
```

**Design note:** `session_id` is included in the base `AgentResult` even though Cursor does not use it. This is deliberate — it keeps the interface uniform and allows the logging layer to emit a consistent log shape for all providers. Cursor sets it to `""`.

#### `MaestroConfig` — Top-Level Config

```python
@dataclass
class MaestroConfig:
    agent_type: str                        # "cursor" | "claude-code"
    claude_code: ClaudeCodeConfig | None   # None when agent_type != "claude-code"
    cursor: CursorConfig | None            # None when agent_type != "cursor"
    # ... existing Maestro config fields preserved
```

#### `ClaudeCodeConfig` — Claude Code Adapter Config

```python
@dataclass
class ClaudeCodeConfig:
    max_turns: int          = 10
    timeout_seconds: int    = 300
    default_model: str      = ""           # "" = Claude Code selects
    working_directory: str  = ""           # "" = process CWD
    allowed_tools: list[str] = field(default_factory=lambda: [
        "Read", "Write", "Edit", "MultiEdit",
        "Bash", "Glob", "Grep", "LS"
    ])
```

#### Provider Hierarchy (Class Relationship)

```
BaseCodeAgent (ABC)
    ├── CursorAgent
    │     └── execute(task, context) -> AgentResult
    └── ClaudeCodeAgent
          └── execute(task, context) -> AgentResult
```

### 3.2 Data Flow — End to End

```
[User] config.yaml + .env
         │
         ▼
[config_loader.py]
  parse YAML → MaestroConfig
  read env   → ANTHROPIC_API_KEY (not stored in config object)
         │
         ▼
[AgentFactory.create(config)]
  agent_type: "claude-code"
  → ClaudeCodeAgent.__init__(config.claude_code)
    → shutil.which("claude")  ← FAIL FAST if absent
         │
         ▼
[maestro.py orchestrator loop]
  agent.execute(task="...", context={...})
         │
         ▼
[ClaudeCodeAgent._build_command()]
  cmd = ["claude",
         "--print",
         "--output-format", "json",
         "--max-turns", "10",
         "--allowedTools", "Read,Write,Edit,MultiEdit,Bash,Glob,Grep,LS",
         task_prompt]
         │
         ▼
[ClaudeCodeAgent._run_subprocess()]
  subprocess.run(cmd,
                 capture_output=True,
                 text=True,
                 timeout=300,
                 cwd=working_directory,
                 env=os.environ)   ← ANTHROPIC_API_KEY flows through here
         │
         ▼ stdout (JSON string)
[ClaudeCodeAgent._parse_response()]
  json.loads(stdout)
  → AgentResult(
       success=not is_error,
       output=result or "",
       cost_usd=cost_usd,
       num_turns=num_turns,
       session_id=session_id,
       error=error or None)
         │
         ▼
[ClaudeCodeAgent._log_result()]
  logger.info("claude_code.invocation",
    success=..., cost_usd=..., num_turns=...,
    session_id=..., task_id=...)
         │
         ▼
[maestro.py]
  AgentResult returned → pipeline continues
```

### 3.3 Storage

**No persistent storage is introduced by this feature.** Per campaign memory, Maestro is a single-run, in-memory orchestrator. Output artefacts continue to be written to the local filesystem by the `claude` CLI itself (scoped to `working_directory`). `session_id` is captured in `AgentResult` to enable Phase 2 session resumption (`--resume`) but is not persisted between Maestro runs in this release.

---

## 4. API Design

### 4.1 The Primary "API" — Python Internal Interface

There is no external HTTP API. The integration surface is a Python abstract interface.

#### `BaseCodeAgent.execute()` — Full Contract

```python
class BaseCodeAgent(ABC):
    @abstractmethod
    def execute(self, task: str, context: dict) -> AgentResult:
        """
        Execute a coding task and return a normalised result.

        Parameters
        ----------
        task : str
            Natural-language task description passed directly to the agent.
        context : dict
            Execution context. Recognised keys:
              working_directory : str   — override config working_directory
              file_targets      : list  — hint to agent about relevant files
              task_id           : str   — correlation ID for logging
              constraints       : dict  — arbitrary provider hints (ignored
                                          if provider does not recognise them)

        Returns
        -------
        AgentResult
            Populated regardless of success or failure.
            AgentResult.success is False on all error paths.

        Raises
        ------
        AgentTimeoutError
            Subprocess exceeded configured timeout_seconds.
            The subprocess is guaranteed to be terminated before raise.
        ClaudeCodeNotInstalledError
            [ClaudeCodeAgent only] claude CLI not found at startup.
            Never raised from execute(); raised from __init__().
        """
```

**Invariants:**
- `execute()` NEVER raises bare `subprocess.TimeoutExpired` — always wrapped in `AgentTimeoutError`
- `execute()` NEVER returns with `cost_usd` silently discarded — even on error path
- `execute()` NEVER swallows `is_error: true` — always sets `success=False`

#### `AgentFactory.create()` — Factory Contract

```python
class AgentFactory:
    @staticmethod
    def create(config: MaestroConfig) -> BaseCodeAgent:
        """
        Construct the appropriate agent adapter from config.

        Raises
        ------
        ValueError
            Unrecognised agent_type value.
        ClaudeCodeNotInstalledError
            Propagated from ClaudeCodeAgent.__init__() if CLI absent.
        """
```

### 4.2 Subprocess Command Shape

**Canonical command (synchronous path):**
```
claude \
  --print \
  --output-format json \
  --max-turns {max_turns} \
  --allowedTools "{tool1},{tool2},...{toolN}" \
  [--model {model}]           ← omitted if default_model == ""
  [--resume {session_id}]     ← Phase 2 only
  "{task_prompt}"
```

**subprocess.run call shape:**
```python
result = subprocess.run(
    cmd,                        # List[str] — no shell=True
    capture_output=True,
    text=True,
    timeout=config.timeout_seconds,
    cwd=effective_cwd,
    env=os.environ,             # full env passthrough; ANTHROPIC_API_KEY included
    check=False                 # handle non-zero exit manually
)
```

**`shell=False` is mandatory.** Using `shell=True` with user-provided task strings is a command injection vector. The task string is always passed as the final positional argument in the `cmd` list.

### 4.3 Claude Code JSON Response — Parsing Contract

**Success response (parsed):**
```python
{
    "is_error": False,
    "result": str,          # → AgentResult.output
    "cost_usd": float,      # → AgentResult.cost_usd
    "num_turns": int,       # → AgentResult.num_turns
    "session_id": str       # → AgentResult.session_id
}
```

**Error response (parsed):**
```python
{
    "is_error": True,
    "result": None,         # → AgentResult.output = ""
    "error": str,           # → AgentResult.error
    "cost_usd": float,      # → AgentResult.cost_usd (still logged)
    "num_turns": int,       # → AgentResult.num_turns (still logged)
    "session_id": str       # → AgentResult.session_id (still logged)
}
```

**Defensive parsing rules:**
- All fields accessed with `.get(key, default)` — never bare key access
- `cost_usd` defaults to `0.0` if absent (not `None`) — keeps downstream logging numeric
- Raw JSON stdout logged at `DEBUG` level before parsing (R-02 mitigation)
- If `json.loads()` raises, set `success=False`, populate `error` with raw stdout + parse exception message

### 4.4 Configuration Schema

**`config.yaml` (full reference with new fields):**
```yaml
# Provider selection — extended to accept "claude-code"
agent_type: "claude-code"   # "cursor" | "claude-code"

# Claude Code adapter config — only read when agent_type: "claude-code"
claude_code:
  max_turns: 10
  timeout_seconds: 300
  default_model: ""           # "" = Claude Code default model
  working_directory: ""       # "" = process CWD at startup
  allowed_tools:
    - Read
    - Write
    - Edit
    - MultiEdit
    - Bash
    - Glob
    - Grep
    - LS

# Existing Cursor config block — unchanged, still loaded when agent_type: "cursor"
# cursor:
#   ... existing fields
```

**`.env.example` additions:**
```bash
# Claude Code — required when agent_type: claude-code
ANTHROPIC_API_KEY=sk-ant-...

# Existing — Cursor
# CURSOR_... (existing keys unchanged)
```

### 4.5 Auth and Rate Limiting

**Authentication:** `ANTHROPIC_API_KEY` is read by the `claude` CLI from the process environment. Maestro passes `os.environ` to `subprocess.run` — the key flows through without Maestro ever reading, logging, or touching it directly.

**Rate limiting:** Maestro does not implement rate limiting. `--max-turns` caps per-task token consumption (FR-04). If Anthropic API rate limits are hit, `claude` CLI returns an error response; `ClaudeCodeAgent` parses this as `is_error: true`, returns `AgentResult.success=False`, and the orchestrator handles it as a task failure. Cost logging (FR-10) enables users to monitor consumption.

---

## 5. Infrastructure & Deployment

### 5.1 Runtime Environment

Maestro is a CLI tool, not a service. "Deployment" is developer machine or CI environment.

```
Developer Machine / CI Runner
┌──────────────────────────────────────────────────────┐
│  Python ≥ 3.10 runtime                               │
│    └── maestro.py (+ agents/, config/, utils/)       │
│                                                      │
│  Node.js ≥ 18 + npm (system dependency)             │
│    └── claude CLI (@anthropic-ai/claude-code)        │
│                                                      │
│  Environment variables                               │
│    └── ANTHROPIC_API_KEY (from .env or CI secrets)  │
│                                                      │
│  Filesystem                                          │
│    └── working_directory/ (Claude Code operates here)│
└──────────────────────────────────────────────────────┘
```

### 5.2 CI/CD Pipeline

```
GitHub Actions — feature/claude-code-support
│
├── on: push, pull_request
│
├── matrix:
│     os: [ubuntu-22.04, macos-13]
│     python: ["3.10", "3.11", "3.12"]
│
├── steps:
│   ├── checkout
│   ├── setup-python
│   ├── pip install -r requirements.txt
│   ├── pip install -r requirements-dev.txt
│   │
│   ├── Unit Tests (mocked subprocess)
│   │   └── pytest tests/ -v --tb=short
│   │
│   ├── Regression Gate (existing Cursor tests)
│   │   └── pytest tests/test_cursor_agent.py -v
│   │
│   └── Lint + Type Check
│       ├── flake8 agents/ config/ utils/
│       └── mypy agents/ config/ utils/ --strict
│
└── No live claude CLI in CI (all subprocess calls mocked)
```

**Note:** Integration tests against the real `claude` CLI are manual only (developer machine, `ANTHROPIC_API_KEY` required). They are not run in CI to avoid API key exposure and cost unpredictability. A sandbox integration test script is provided as a convenience but is excluded from the CI gate.

### 5.3 Packaging

No change to packaging. Maestro remains a single-repo CLI tool installed via `pip install -e .` or run directly. The `claude` CLI is a system-level dependency documented in README — it is not a Python package and cannot be listed in `requirements.txt`.

### 5.4 Windows / WSL2

macOS and Linux are first-class targets tested in CI. Windows is explicitly excluded from CI scope (matching Claude Code CLI's own Windows support posture). WSL2 is the documented Windows path (NFR-05, PRD Won't Have section).

---

## 6. Observability

### 6.1 Logging Strategy

**Existing Maestro logging infrastructure is extended, not replaced.**

Log levels used by `ClaudeCodeAgent`:

| Event | Level | Fields |
|---|---|---|
| Startup CLI check (found) | `DEBUG` | `claude_path`, `agent_type` |
| Startup CLI check (not found) | `ERROR` | `agent_type`, `remediation` |
| Subprocess command built | `DEBUG` | `cmd` (with task truncated to 200 chars), `cwd`, `timeout` — **API key never logged** |
| Raw JSON stdout received | `DEBUG` | `raw_response` (full, for R-02 debugging) |
| Successful invocation | `INFO` | `success=True`, `cost_usd`, `num_turns`, `session_id`, `task_id` |
| Error invocation (`is_error: true`) | `WARNING` | `success=False`, `cost_usd`, `num_turns`, `session_id`, `task_id`, `error` |
| Timeout | `ERROR` | `timeout_seconds`, `task_id`, `error="AgentTimeoutError"` |
| JSON parse failure | `ERROR` | `raw_stdout`, `parse_error`, `task_id` |

**Hard requirement (NFR-04):** `cost_usd` appears in every log entry for every invocation, on both success and failure paths. This is asserted in tests.

**Log format extension (structured):**

```python
# Existing Maestro log call — extended with new fields
logger.info(
    "agent.invocation.complete",
    extra={
        "agent_type":  "claude-code",
        "task_id":     context.get("task_id", "unknown"),
        "success":     result.success,
        "cost_usd":    result.cost_usd,   # always present — never None
        "num_turns":   result.num_turns,
        "session_id":  result.session_id,
        "error":       result.error,
    }
)
```

### 6.2 Metrics

Maestro does not run a metrics server (it is a CLI tool). Metrics are derived from log output post-run:
- `cost_usd` per invocation — greppable from INFO log entries
- `num_turns` per invocation — same
- Success/failure rate — derivable from `success` field

A Phase 2 enhancement could add a `--cost-report` CLI flag that summarises total `cost_usd` across all invocations in a run by accumulating `AgentResult.cost_usd` in the orchestrator.

### 6.3 Distributed Tracing

Not applicable. Maestro is a single-process CLI tool with no distributed components. `session_id` + `task_id` serve as the correlation keys within a single run's log stream.

---

## 7. Security

### 7.1 Authentication

`ANTHROPIC_API_KEY` is the sole authentication credential for Claude Code. Architecture enforces:
- Key is read from environment (`os.environ`) by the `claude` CLI subprocess — Maestro never reads it
- Key is never written to config files, log output, or `AgentResult`
- The subprocess command (logged at DEBUG) never includes the key — it is passed via environment
- `.env` is in `.gitignore` (existing Maestro convention, unchanged)

### 7.2 Authorization — `--allowedTools` Whitelist

The `allowed_tools` whitelist (FR-05) is the primary security control boundary for Claude Code:

```
Default whitelist: Read, Write, Edit, MultiEdit, Bash, Glob, Grep, LS
Excluded by default: NotebookRead, NotebookEdit, WebFetch, WebSearch
```

**Invariants:**
- `--allowedTools` is **always** present in the subprocess command — never omitted
- `--no-permission-prompt` is **never** added to the default command (NFR-03)
- `--no-permission-prompt` presence is asserted absent in unit tests (NFR-03)

### 7.3 Command Injection

**`shell=False` is mandatory and non-negotiable.** The task string is passed as the final positional argument in the `cmd` list, not interpolated into a shell string. This prevents command injection via crafted task strings.

```python
# CORRECT — shell=False, task as list element
cmd = ["claude", "--print", "--output-format", "json",
       "--max-turns", str(max_turns),
       "--allowedTools", tools_csv,
       task]  # task is a list element, not shell-interpolated
subprocess.run(cmd, shell=False, ...)

# NEVER — shell=True with string interpolation
# subprocess.run(f"claude ... {task}", shell=True)  ← BANNED
```

### 7.4 Subprocess Isolation

The `claude` CLI subprocess operates within `working_directory`. Maestro does not grant filesystem access beyond what the `allowed_tools` whitelist permits. For environments requiring tighter isolation, a containerised `working_directory` is a user-level concern outside Maestro's scope.

### 7.5 Timeout as a Safety Control

`subprocess.run(timeout=config.timeout_seconds)` ensures unbounded subprocess execution is impossible (NFR-02). On timeout:
1. `subprocess.run` raises `subprocess.TimeoutExpired`
2. `ClaudeCodeAgent` catches it, calls `proc.kill()` to ensure termination
3. Raises `AgentTimeoutError` with the duration in the message

### 7.6 Threat Model Summary

| Threat | Mitigation |
|---|---|
| API key exposure in logs | Key passed via env to subprocess; never touched by Maestro code |
| API key exposure in config | Key in `.env` only; not in `config.yaml`; `.env` in `.gitignore` |
| Command injection via task string | `shell=False`; task as list element; no string interpolation |
| Runaway subprocess cost | `--max-turns` cap + `timeout_seconds` enforcement |
| Excessive filesystem access | `--allowedTools` whitelist; no `--no-permission-prompt` |
| Schema drift in claude CLI output | Raw JSON logged at DEBUG; defensive `.get()` parsing; version pin recommendation in README |

---

## 8. Trade-offs & Alternatives Considered

### 8.1 What Was NOT Done and Why

| Approach Considered | Rejected Because |
|---|---|
| Extend `maestro.py` directly with Claude Code logic | Directly contradicts the **Novie Multi-Backend AI Orchestration** campaign pattern. Would compound technical debt and make a third provider integration even more expensive. |
| Use Anthropic Python SDK (`anthropic` package) instead of `claude` CLI | Loses all built-in