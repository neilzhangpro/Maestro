"""Tests for ClaudeCodeAgent._build_command() — Story S2.2 acceptance criteria."""

from __future__ import annotations

import logging
from unittest.mock import patch

import pytest

from maestro.agent.base_agent import (
    AgentResult,
    AgentTimeoutError,
    BaseCodeAgent,
    ClaudeCodeNotInstalledError,
)
from maestro.agent.claude_code_agent import ClaudeCodeAgent
from maestro.workflow.config import ClaudeCodeConfig


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_agent(config: ClaudeCodeConfig | None = None) -> ClaudeCodeAgent:
    """Create a ClaudeCodeAgent with _verify_cli_present stubbed out."""
    cfg = config or ClaudeCodeConfig(api_key="test-key")
    with patch.object(ClaudeCodeAgent, "_verify_cli_present", return_value="/usr/bin/claude"):
        return ClaudeCodeAgent(cfg)


# ---------------------------------------------------------------------------
# AC-1: --print, --output-format json, --max-turns, --allowedTools flags
# ---------------------------------------------------------------------------

class TestBuildCommandFlags:
    """AC-1: Given max_turns=10 and allowed_tools=['Read','Write','Bash'],
    the returned list contains ['--print', '--output-format', 'json',
    '--max-turns', '10', '--allowedTools', 'Read,Write,Bash'] as
    contiguous elements.
    """

    def test_core_flags_present_as_contiguous_elements(self):
        agent = _make_agent(ClaudeCodeConfig(
            max_turns_per_invocation=10,
            allowed_tools=["Read", "Write", "Bash"],
            api_key="test-key",
        ))
        cmd = agent._build_command("do something", {})

        # All required flag groups must appear as contiguous elements.
        assert "--print" in cmd
        assert ["--output-format", "json"] == cmd[cmd.index("--output-format"):cmd.index("--output-format") + 2]
        assert ["--max-turns", "10"] == cmd[cmd.index("--max-turns"):cmd.index("--max-turns") + 2]
        assert ["--allowedTools", "Read,Write,Bash"] == cmd[cmd.index("--allowedTools"):cmd.index("--allowedTools") + 2]

    def test_print_and_output_format_always_present(self):
        agent = _make_agent()
        cmd = agent._build_command("task", {})

        assert cmd[1] == "--print"
        assert "--output-format" in cmd
        assert cmd[cmd.index("--output-format") + 1] == "json"

    def test_allowed_tools_comma_separated_single_value(self):
        agent = _make_agent(ClaudeCodeConfig(
            allowed_tools=["Bash", "Read", "Write", "Edit"],
            api_key="key",
        ))
        cmd = agent._build_command("task", {})

        # Exactly one --allowedTools flag, with comma-separated value.
        count = cmd.count("--allowedTools")
        assert count == 1
        assert cmd[cmd.index("--allowedTools") + 1] == "Bash,Read,Write,Edit"

    def test_empty_allowed_tools_omits_flag(self):
        agent = _make_agent(ClaudeCodeConfig(allowed_tools=[], api_key="key"))
        cmd = agent._build_command("task", {})
        assert "--allowedTools" not in cmd

    def test_max_turns_zero_omits_flag(self):
        agent = _make_agent(ClaudeCodeConfig(
            max_turns_per_invocation=0, api_key="key",
        ))
        cmd = agent._build_command("task", {})
        assert "--max-turns" not in cmd


# ---------------------------------------------------------------------------
# AC-2: --model present when default_model is non-empty
# ---------------------------------------------------------------------------

class TestBuildCommandModel:
    """AC-2: Given default_model is set to a non-empty string, --model and
    the model string appear as adjacent elements.
    """

    def test_model_present_when_set(self):
        agent = _make_agent(ClaudeCodeConfig(model="opus-4.6", api_key="key"))
        cmd = agent._build_command("task", {})

        idx = cmd.index("--model")
        assert cmd[idx + 1] == "opus-4.6"

    def test_model_override_via_context(self):
        agent = _make_agent(ClaudeCodeConfig(model="sonnet", api_key="key"))
        cmd = agent._build_command("task", {"model_override": "opus"})

        idx = cmd.index("--model")
        assert cmd[idx + 1] == "opus"


# ---------------------------------------------------------------------------
# AC-3: --model absent when default_model is empty string
# ---------------------------------------------------------------------------

class TestBuildCommandModelEmpty:
    """AC-3: Given default_model is empty string, --model does not appear."""

    def test_model_absent_when_empty(self):
        agent = _make_agent(ClaudeCodeConfig(model="", api_key="key"))
        cmd = agent._build_command("task", {})
        assert "--model" not in cmd

    def test_model_absent_when_default(self):
        agent = _make_agent(ClaudeCodeConfig(api_key="key"))
        cmd = agent._build_command("task", {})
        assert "--model" not in cmd


# ---------------------------------------------------------------------------
# AC-4: --no-permission-prompt is never present
# ---------------------------------------------------------------------------

class TestBuildCommandNoPermissionPrompt:
    """AC-4: Given any configuration, --no-permission-prompt is absent."""

    def test_no_permission_prompt_absent_default(self):
        agent = _make_agent()
        cmd = agent._build_command("task", {})
        assert "--no-permission-prompt" not in cmd

    def test_no_permission_prompt_absent_with_tools(self):
        agent = _make_agent(ClaudeCodeConfig(
            allowed_tools=["Bash", "Read"],
            api_key="key",
        ))
        cmd = agent._build_command("task", {})
        assert "--no-permission-prompt" not in cmd

    def test_no_permission_prompt_absent_with_model(self):
        agent = _make_agent(ClaudeCodeConfig(model="opus", api_key="key"))
        cmd = agent._build_command("task", {})
        assert "--no-permission-prompt" not in cmd


# ---------------------------------------------------------------------------
# AC-5: DEBUG log truncates task to 200 chars, no API key in log
# ---------------------------------------------------------------------------

class TestBuildCommandLogging:
    """AC-5: DEBUG log truncates task to 200 chars and ANTHROPIC_API_KEY
    never appears in log output.
    """

    def test_log_truncates_long_task(self, caplog):
        agent = _make_agent()
        long_task = "x" * 300

        with caplog.at_level(logging.DEBUG, logger="maestro.agent.claude_code_agent"):
            agent._build_command(long_task, {})

        debug_messages = [r.message for r in caplog.records if r.levelno == logging.DEBUG]
        assert any("task=" in msg for msg in debug_messages), "Expected a debug log containing task="
        for msg in debug_messages:
            if "task=" in msg:
                # The full 300-char string must NOT appear.
                assert long_task not in msg
                # Only the first 200 chars should appear.
                assert "x" * 200 in msg

    def test_log_does_not_truncate_short_task(self, caplog):
        agent = _make_agent()
        short_task = "do something"

        with caplog.at_level(logging.DEBUG, logger="maestro.agent.claude_code_agent"):
            agent._build_command(short_task, {})

        debug_messages = [r.message for r in caplog.records if r.levelno == logging.DEBUG]
        assert any(short_task in msg for msg in debug_messages)

    def test_api_key_never_in_log(self, caplog):
        secret = "sk-ant-super-secret-key-12345"
        agent = _make_agent(ClaudeCodeConfig(api_key=secret))

        with caplog.at_level(logging.DEBUG, logger="maestro.agent.claude_code_agent"):
            agent._build_command("task", {})

        full_log = caplog.text
        assert secret not in full_log


# ---------------------------------------------------------------------------
# Additional edge-case coverage
# ---------------------------------------------------------------------------

class TestBuildCommandEdgeCases:
    def test_task_is_final_positional_argument(self):
        agent = _make_agent()
        cmd = agent._build_command("implement feature X", {})
        assert cmd[-1] == "implement feature X"

    def test_resume_session_from_context(self):
        agent = _make_agent()
        cmd = agent._build_command("task", {"resume_session_id": "ses-abc"})
        idx = cmd.index("--resume")
        assert cmd[idx + 1] == "ses-abc"

    def test_resume_absent_when_not_in_context(self):
        agent = _make_agent()
        cmd = agent._build_command("task", {})
        assert "--resume" not in cmd

    def test_executable_is_first_element(self):
        agent = _make_agent()
        cmd = agent._build_command("task", {})
        assert cmd[0] == "/usr/bin/claude"


# ---------------------------------------------------------------------------
# __init__ and _verify_cli_present
# ---------------------------------------------------------------------------

class TestClaudeCodeAgentInit:
    def test_raises_when_cli_not_found(self):
        with patch("shutil.which", return_value=None), \
             patch("maestro.agent.claude_code_agent.Path") as MockPath:
            MockPath.return_value.exists.return_value = False
            with pytest.raises(ClaudeCodeNotInstalledError, match="Could not find"):
                ClaudeCodeAgent(ClaudeCodeConfig(api_key="key"))

    def test_stores_config(self):
        cfg = ClaudeCodeConfig(model="opus", api_key="key")
        agent = _make_agent(cfg)
        assert agent.config is cfg

    def test_stores_cli_path(self):
        agent = _make_agent()
        assert agent._cli_path == "/usr/bin/claude"


# ---------------------------------------------------------------------------
# BaseCodeAgent contract
# ---------------------------------------------------------------------------

class TestBaseCodeAgentContract:
    def test_is_subclass(self):
        assert issubclass(ClaudeCodeAgent, BaseCodeAgent)

    def test_agent_result_fields(self):
        r = AgentResult(success=True, output="done", cost_usd=0.01, num_turns=3, session_id="s1")
        assert r.success is True
        assert r.error is None
