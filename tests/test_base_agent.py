"""Tests for BaseCodeAgent contract, AgentResult, and custom exceptions."""

from __future__ import annotations

import pytest

from maestro.agent.base_agent import (
    AgentResult,
    AgentTimeoutError,
    BaseCodeAgent,
    ClaudeCodeNotInstalledError,
)


# ---------------------------------------------------------------------------
# AgentResult
# ---------------------------------------------------------------------------

class TestAgentResult:
    def test_defaults(self):
        r = AgentResult(
            success=True, output="ok", cost_usd=0.5,
            num_turns=2, session_id="sess-1",
        )
        assert r.success is True
        assert r.output == "ok"
        assert r.cost_usd == 0.5
        assert r.num_turns == 2
        assert r.session_id == "sess-1"
        assert r.error is None

    def test_error_path(self):
        r = AgentResult(
            success=False, output="", cost_usd=0.0,
            num_turns=0, session_id="", error="something failed",
        )
        assert r.success is False
        assert r.error == "something failed"
        assert isinstance(r.error, str)

    def test_cost_never_none(self):
        success_r = AgentResult(
            success=True, output="ok", cost_usd=1.0,
            num_turns=1, session_id="s",
        )
        error_r = AgentResult(
            success=False, output="", cost_usd=0.0,
            num_turns=0, session_id="", error="fail",
        )
        assert isinstance(success_r.cost_usd, float)
        assert isinstance(error_r.cost_usd, float)


# ---------------------------------------------------------------------------
# BaseCodeAgent ABC
# ---------------------------------------------------------------------------

class TestBaseCodeAgent:
    def test_is_abstract(self):
        with pytest.raises(TypeError):
            BaseCodeAgent()  # type: ignore[abstract]

    def test_subclass_without_execute_raises(self):
        class EmptyAgent(BaseCodeAgent):
            pass

        with pytest.raises(TypeError):
            EmptyAgent()  # type: ignore[abstract]

    def test_concrete_subclass_works(self):
        class StubAgent(BaseCodeAgent):
            def execute(self, task: str, context: dict) -> AgentResult:
                return AgentResult(
                    success=True, output=task, cost_usd=0.0,
                    num_turns=1, session_id="stub",
                )

        agent = StubAgent()
        result = agent.execute("hello", {})
        assert isinstance(result, AgentResult)
        assert result.success is True
        assert result.output == "hello"


# ---------------------------------------------------------------------------
# Custom exceptions
# ---------------------------------------------------------------------------

class TestAgentTimeoutError:
    def test_message_contains_timeout(self):
        err = AgentTimeoutError(300, "task-1")
        msg = str(err)
        assert "300" in msg
        assert "task-1" in msg
        assert "timeout" in msg.lower()

    def test_attributes(self):
        err = AgentTimeoutError(60)
        assert err.timeout_seconds == 60
        assert err.task_id == ""

    def test_is_exception(self):
        assert issubclass(AgentTimeoutError, Exception)


class TestClaudeCodeNotInstalledError:
    def test_default_remediation(self):
        err = ClaudeCodeNotInstalledError()
        msg = str(err)
        assert "npm" in msg.lower() or "install" in msg.lower()

    def test_custom_remediation(self):
        err = ClaudeCodeNotInstalledError("Use brew install claude")
        assert "brew" in str(err)

    def test_is_exception(self):
        assert issubclass(ClaudeCodeNotInstalledError, Exception)
