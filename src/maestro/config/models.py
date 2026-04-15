"""Typed configuration dataclasses for Maestro.

All config is loaded by config/config_loader.py — these classes are pure data
with no I/O.
"""

from __future__ import annotations

from dataclasses import dataclass, field


_DEFAULT_ALLOWED_TOOLS: list[str] = [
    "Read", "Write", "Edit", "MultiEdit",
    "Bash", "Glob", "Grep", "LS",
]


@dataclass(frozen=True)
class ClaudeCodeConfig:
    """Configuration for the ClaudeCodeAgent adapter.

    Loaded from the ``claude_code:`` block in config.yaml.
    """

    max_turns: int = 10
    timeout_seconds: int = 300
    default_model: str = ""
    working_directory: str = ""
    allowed_tools: list[str] = field(
        default_factory=lambda: list(_DEFAULT_ALLOWED_TOOLS),
    )


@dataclass(frozen=True)
class CursorConfig:
    """Configuration for the CursorAgent adapter.

    Loaded from the ``cursor:`` block in config.yaml.
    """

    max_turns: int = 10
    timeout_seconds: int = 300
    default_model: str = ""
    working_directory: str = ""
    command: str = "agent"
    sandbox: str = "disabled"
    force: bool = True
    trust: bool = True
    approve_mcps: bool = True


@dataclass(frozen=True)
class MaestroConfig:
    """Top-level configuration selecting the active agent backend.

    ``agent_type`` accepted values are ``'cursor'`` and ``'claude-code'``.
    Validation of the value is performed at the loader level, not here.
    """

    agent_type: str
    claude_code: ClaudeCodeConfig | None = None
    cursor: CursorConfig | None = None
