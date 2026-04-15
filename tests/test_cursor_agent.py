"""Tests for CursorAgent — BaseCodeAgent adapter wrapping HeadlessRunner."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from maestro.agent.base_agent import AgentResult, AgentTimeoutError, BaseCodeAgent
from maestro.agent.cursor_agent import CursorAgent
from maestro.agent.headless import TurnResult
from maestro.workflow.config import CursorConfig


# ---------------------------------------------------------------------------
# CursorAgent implements BaseCodeAgent
# ---------------------------------------------------------------------------

class TestCursorAgentContract:
    def test_is_base_code_agent(self):
        assert issubclass(CursorAgent, BaseCodeAgent)

    def test_instantiation(self):
        cfg = CursorConfig()
        agent = CursorAgent(cfg)
        assert isinstance(agent, BaseCodeAgent)

    def test_has_execute_method(self):
        cfg = CursorConfig()
        agent = CursorAgent(cfg)
        assert callable(getattr(agent, "execute", None))


# ---------------------------------------------------------------------------
# execute() delegates to HeadlessRunner.run_turn()
# ---------------------------------------------------------------------------

class TestCursorAgentExecute:
    def _make_agent(self) -> CursorAgent:
        return CursorAgent(CursorConfig())

    def test_execute_success(self):
        agent = self._make_agent()
        mock_turn = TurnResult(
            session_id="sid-cursor-1",
            duration_ms=5000,
            success=True,
            output_text="Done! Created file.",
        )
        agent._runner = MagicMock()
        agent._runner.run_turn.return_value = mock_turn

        result = agent.execute("fix the bug", {
            "working_directory": "/tmp/ws",
            "task_id": "TASK-1",
        })

        assert isinstance(result, AgentResult)
        assert result.success is True
        assert result.output == "Done! Created file."
        assert result.session_id == ""
        assert result.cost_usd == 0.0
        assert result.num_turns == 0
        assert result.error is None

    def test_execute_failure(self):
        agent = self._make_agent()
        mock_turn = TurnResult(
            session_id="sid-2",
            duration_ms=3000,
            success=False,
            output_text="partial output",
            error="process_exit(1): some error",
        )
        agent._runner = MagicMock()
        agent._runner.run_turn.return_value = mock_turn

        result = agent.execute("do something", {"working_directory": "/tmp/ws"})

        assert result.success is False
        assert result.error == "process_exit(1): some error"
        assert result.session_id == ""
        assert result.cost_usd == 0.0

    def test_execute_timeout_raises_agent_timeout_error(self):
        agent = self._make_agent()
        mock_turn = TurnResult(
            session_id="",
            duration_ms=300_000,
            success=False,
            output_text="",
            error="stall_timeout",
        )
        agent._runner = MagicMock()
        agent._runner.run_turn.return_value = mock_turn

        with pytest.raises(AgentTimeoutError) as exc_info:
            agent.execute("long task", {
                "working_directory": "/tmp/ws",
                "task_id": "T-99",
            })
        assert exc_info.value.task_id == "T-99"
        assert exc_info.value.timeout_seconds == 300

    def test_execute_turn_timeout_raises(self):
        agent = self._make_agent()
        mock_turn = TurnResult(
            session_id="",
            duration_ms=3_600_000,
            success=False,
            output_text="",
            error="turn_timeout",
        )
        agent._runner = MagicMock()
        agent._runner.run_turn.return_value = mock_turn

        with pytest.raises(AgentTimeoutError):
            agent.execute("slow task", {"working_directory": "/tmp/ws"})


# ---------------------------------------------------------------------------
# execute() passes context keys to run_turn()
# ---------------------------------------------------------------------------

class TestCursorAgentContextPassing:
    def test_working_directory_forwarded(self):
        agent = CursorAgent(CursorConfig())
        agent._runner = MagicMock()
        agent._runner.run_turn.return_value = TurnResult(
            session_id="", duration_ms=100, success=True, output_text="ok",
        )

        agent.execute("task", {"working_directory": "/my/workspace"})

        call_kwargs = agent._runner.run_turn.call_args.kwargs
        assert call_kwargs["workspace"] == Path("/my/workspace")

    def test_resume_session_id_forwarded(self):
        agent = CursorAgent(CursorConfig())
        agent._runner = MagicMock()
        agent._runner.run_turn.return_value = TurnResult(
            session_id="resumed", duration_ms=100, success=True, output_text="ok",
        )

        agent.execute("continue", {
            "working_directory": ".",
            "resume_session_id": "sess-prev",
        })

        call_kwargs = agent._runner.run_turn.call_args.kwargs
        assert call_kwargs["resume_session_id"] == "sess-prev"

    def test_model_override_forwarded(self):
        agent = CursorAgent(CursorConfig())
        agent._runner = MagicMock()
        agent._runner.run_turn.return_value = TurnResult(
            session_id="", duration_ms=100, success=True, output_text="ok",
        )

        agent.execute("task", {
            "working_directory": ".",
            "model_override": "gpt-4-turbo",
        })

        call_kwargs = agent._runner.run_turn.call_args.kwargs
        assert call_kwargs["model_override"] == "gpt-4-turbo"

    def test_defaults_when_context_keys_missing(self):
        agent = CursorAgent(CursorConfig())
        agent._runner = MagicMock()
        agent._runner.run_turn.return_value = TurnResult(
            session_id="", duration_ms=100, success=True, output_text="ok",
        )

        agent.execute("task", {})

        call_kwargs = agent._runner.run_turn.call_args.kwargs
        assert call_kwargs["workspace"] == Path(".")
        assert call_kwargs["resume_session_id"] is None
        assert call_kwargs["model_override"] is None


# ---------------------------------------------------------------------------
# runner property and kill_current_process proxy
# ---------------------------------------------------------------------------

class TestCursorAgentRunner:
    def test_runner_property_returns_headless_runner(self):
        from maestro.agent.headless import HeadlessRunner
        agent = CursorAgent(CursorConfig())
        assert isinstance(agent.runner, HeadlessRunner)

    def test_kill_current_process_delegates(self):
        agent = CursorAgent(CursorConfig())
        agent._runner = MagicMock()
        agent.kill_current_process()
        agent._runner.kill_current_process.assert_called_once()
