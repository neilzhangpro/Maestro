"""CursorAgent — BaseCodeAgent adapter for the Cursor headless CLI.

Wraps :class:`~maestro.agent.headless.HeadlessRunner` so that the
orchestrator can dispatch Cursor tasks via the same interface as all
other provider adapters.
"""

from __future__ import annotations

import logging
from pathlib import Path

from maestro.agent.base_agent import AgentResult, AgentTimeoutError, BaseCodeAgent
from maestro.agent.headless import HeadlessRunner, TurnResult
from maestro.workflow.config import CursorConfig

log = logging.getLogger(__name__)


class CursorAgent(BaseCodeAgent):
    """Cursor adapter implementing the :class:`BaseCodeAgent` contract.

    Delegates all subprocess work to :class:`HeadlessRunner`, translating
    its :class:`TurnResult` into the normalised :class:`AgentResult`.

    Cursor does not expose cost, turn count, or a persistent session concept,
    so those fields are set to their zero-value defaults.
    """

    def __init__(self, config: CursorConfig) -> None:
        self._config = config
        self._runner = HeadlessRunner(config)

    def execute(self, task: str, context: dict) -> AgentResult:
        """Execute a Cursor coding task.

        Parameters
        ----------
        task : str
            Natural-language prompt forwarded to the Cursor agent CLI.
        context : dict
            Execution context.  Recognised keys:

            - ``working_directory`` (str): Workspace path for the subprocess.
            - ``resume_session_id`` (str | None): Session to resume.
            - ``model_override`` (str | None): Override the configured model.
            - ``task_id`` (str): Correlation ID for logging.
        """
        working_dir = Path(context.get("working_directory", "."))
        resume_session_id: str | None = context.get("resume_session_id")
        model_override: str | None = context.get("model_override")
        task_id: str = context.get("task_id", "")

        log.info(
            "CursorAgent.execute: task_id=%s workspace=%s",
            task_id,
            working_dir,
        )

        result = self._runner.run_turn(
            workspace=working_dir,
            prompt=task,
            resume_session_id=resume_session_id,
            model_override=model_override,
        )

        return self._to_agent_result(result, task_id)

    @property
    def runner(self) -> HeadlessRunner:
        """Expose the underlying runner for worker-level features.

        The worker uses ``runner.run_turn()`` directly for event callbacks
        and cancel support.  This property keeps backward compatibility
        while the orchestrator can also call ``execute()`` via the
        BaseCodeAgent interface.
        """
        return self._runner

    def kill_current_process(self) -> None:
        """Proxy to the underlying runner's kill method."""
        self._runner.kill_current_process()

    @staticmethod
    def _to_agent_result(turn: TurnResult, task_id: str = "") -> AgentResult:
        """Convert a HeadlessRunner TurnResult to a normalised AgentResult."""
        if not turn.success and turn.error in ("stall_timeout", "turn_timeout"):
            timeout_s = turn.duration_ms // 1000 if turn.duration_ms else 0
            raise AgentTimeoutError(timeout_seconds=timeout_s, task_id=task_id)

        return AgentResult(
            success=turn.success,
            output=turn.output_text,
            cost_usd=0.0,
            num_turns=0,
            session_id="",
            error=turn.error,
        )
