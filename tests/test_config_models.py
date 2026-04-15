"""Tests for maestro.config.models — typed config dataclasses."""

from __future__ import annotations

from maestro.config.models import ClaudeCodeConfig, CursorConfig, MaestroConfig


# ---------------------------------------------------------------------------
# ClaudeCodeConfig
# ---------------------------------------------------------------------------


def test_claude_code_config_defaults() -> None:
    cfg = ClaudeCodeConfig()
    assert cfg.max_turns == 10
    assert cfg.timeout_seconds == 300
    assert cfg.default_model == ""
    assert cfg.working_directory == ""


def test_claude_code_config_default_tools() -> None:
    cfg = ClaudeCodeConfig()
    assert cfg.allowed_tools == [
        "Read", "Write", "Edit", "MultiEdit",
        "Bash", "Glob", "Grep", "LS",
    ]


def test_claude_code_config_tools_are_independent_instances() -> None:
    a = ClaudeCodeConfig()
    b = ClaudeCodeConfig()
    assert a.allowed_tools is not b.allowed_tools


def test_claude_code_config_override() -> None:
    cfg = ClaudeCodeConfig(max_turns=5, timeout_seconds=60)
    assert cfg.max_turns == 5
    assert cfg.timeout_seconds == 60


# ---------------------------------------------------------------------------
# CursorConfig
# ---------------------------------------------------------------------------


def test_cursor_config_defaults() -> None:
    cfg = CursorConfig()
    assert cfg.max_turns == 10
    assert cfg.timeout_seconds == 300
    assert cfg.default_model == ""
    assert cfg.working_directory == ""
    assert cfg.command == "agent"
    assert cfg.sandbox == "disabled"
    assert cfg.force is True
    assert cfg.trust is True
    assert cfg.approve_mcps is True


# ---------------------------------------------------------------------------
# MaestroConfig
# ---------------------------------------------------------------------------


def test_maestro_config_cursor_mode() -> None:
    cfg = MaestroConfig(agent_type="cursor", cursor=CursorConfig())
    assert cfg.agent_type == "cursor"
    assert cfg.cursor is not None
    assert cfg.claude_code is None


def test_maestro_config_claude_code_mode() -> None:
    cfg = MaestroConfig(agent_type="claude-code", claude_code=ClaudeCodeConfig())
    assert cfg.agent_type == "claude-code"
    assert cfg.claude_code is not None
    assert cfg.cursor is None


def test_maestro_config_defaults() -> None:
    cfg = MaestroConfig(agent_type="cursor")
    assert cfg.claude_code is None
    assert cfg.cursor is None
