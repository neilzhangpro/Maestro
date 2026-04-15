"""Claude Code adapter — implements :class:`BaseCodeAgent` for the ``claude`` CLI.

Constructs the correct subprocess command list with ``--print``,
``--output-format json``, ``--max-turns``, and ``--allowedTools`` flags so that
tasks are executed via the ``claude`` CLI with the right safety controls.
"""

from __future__ import annotations

import logging
import shutil
from pathlib import Path
from typing import Any

from maestro.agent.base_agent import (
    AgentResult,
    BaseCodeAgent,
    ClaudeCodeNotInstalledError,
)
from maestro.workflow.config import ClaudeCodeConfig

log = logging.getLogger(__name__)

# Keys recognised in the *context* dict passed to execute / _build_command.
_CTX_WORKING_DIR = "working_directory"
_CTX_RESUME_SESSION = "resume_session_id"
_CTX_MODEL_OVERRIDE = "model_override"


class ClaudeCodeAgent(BaseCodeAgent):
    """Invoke ``claude --print --output-format json`` via subprocess.

    This adapter is the single owner of all Claude-Code-specific invocation
    logic.  The orchestrator interacts with it only through
    :meth:`BaseCodeAgent.execute`.
    """

    def __init__(self, config: ClaudeCodeConfig) -> None:
        self.config = config
        self._cli_path: str = self._verify_cli_present()

    # ------------------------------------------------------------------
    # Startup validation
    # ------------------------------------------------------------------

    def _verify_cli_present(self) -> str:
        """Locate the ``claude`` binary on ``PATH``.

        Returns the resolved path on success.

        Raises
        ------
        ClaudeCodeNotInstalledError
            If the binary cannot be found anywhere on ``PATH``.
        """
        cmd = self.config.command
        resolved = shutil.which(cmd)
        if resolved:
            log.debug("Claude CLI found: %s", resolved)
            return resolved

        # Common fallback locations (macOS Homebrew / system-wide).
        for candidate in (
            "/usr/local/bin/claude",
            "/opt/homebrew/bin/claude",
        ):
            if Path(candidate).exists():
                log.debug("Claude CLI found at fallback: %s", candidate)
                return candidate

        raise ClaudeCodeNotInstalledError(
            f"Could not find Claude Code executable: {cmd}. "
            "Install with: npm install -g @anthropic-ai/claude-code"
        )

    # ------------------------------------------------------------------
    # Command construction (S2.2)
    # ------------------------------------------------------------------

    def _build_command(self, task: str, context: dict[str, Any]) -> list[str]:
        """Build the ``claude`` CLI argument list for subprocess invocation.

        The returned list is suitable for ``subprocess.run(cmd, …)`` with
        ``shell=False``.  The *task* string is appended as the final
        positional argument.

        Safety invariants
        -----------------
        * ``--no-permission-prompt`` is **never** included.
        * ``--allowedTools`` uses a single comma-separated value.
        * The DEBUG log truncates *task* to 200 characters and never
          exposes ``ANTHROPIC_API_KEY``.
        """
        cmd: list[str] = [self._cli_path, "--print", "--output-format", "json"]

        # -- model (conditional) -------------------------------------------
        effective_model = context.get(_CTX_MODEL_OVERRIDE, "") or self.config.model
        if effective_model:
            cmd.extend(["--model", effective_model])

        # -- max-turns -----------------------------------------------------
        max_turns = self.config.max_turns_per_invocation
        if max_turns > 0:
            cmd.extend(["--max-turns", str(max_turns)])

        # -- allowed tools (comma-separated) -------------------------------
        if self.config.allowed_tools:
            cmd.extend(["--allowedTools", ",".join(self.config.allowed_tools)])

        # -- resume (Phase 2) ---------------------------------------------
        resume_id = context.get(_CTX_RESUME_SESSION)
        if resume_id:
            cmd.extend(["--resume", str(resume_id)])

        # -- task prompt (final positional argument) -----------------------
        cmd.append(task)

        # -- debug logging (safe) ------------------------------------------
        task_preview = task[:200] + ("…" if len(task) > 200 else "")
        log.debug("Built claude command: %s … task=%s", cmd[:6], task_preview)

        return cmd

    # ------------------------------------------------------------------
    # Execution (placeholder — full implementation is a later story)
    # ------------------------------------------------------------------

    def execute(self, task: str, context: dict) -> AgentResult:
        """Execute a coding task via the ``claude`` CLI.

        .. note:: Full subprocess execution, response parsing, and result
           logging are implemented in subsequent stories.  This stub
           satisfies the ABC contract.
        """
        raise NotImplementedError(
            "ClaudeCodeAgent.execute() is not yet implemented — "
            "see stories S2.3+ for subprocess execution."
        )
