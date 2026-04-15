"""Stable interface layer for provider adapters.

Defines the :class:`BaseCodeAgent` ABC, :class:`AgentResult` dataclass, and
custom exception types.  No subprocess calls, no config loading, no logging —
pure interface.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class AgentResult:
    """Normalised result returned by every provider adapter.

    Fields
    ------
    success : bool
        True iff the task completed without error.
    output : str
        Model's primary text output; ``""`` on error.
    cost_usd : float
        Total cost in USD; ``0.0`` if the provider does not report cost.
    num_turns : int
        Conversation turns consumed; ``0`` if unavailable.
    session_id : str
        Provider session ID; ``""`` for providers without a session concept
        (e.g. Cursor).
    error : str | None
        Error message when ``success`` is False; ``None`` otherwise.
    """

    success: bool
    output: str
    cost_usd: float
    num_turns: int
    session_id: str
    error: Optional[str] = None


class BaseCodeAgent(ABC):
    """Abstract base class for all provider adapters.

    Concrete subclasses must implement :meth:`execute`.
    """

    @abstractmethod
    def execute(self, task: str, context: dict) -> AgentResult:
        """Execute a coding task and return a normalised result.

        Parameters
        ----------
        task : str
            Natural-language task description passed directly to the agent.
        context : dict
            Execution context.  Recognised keys:
              working_directory : str   -- override config working_directory
              file_targets      : list  -- hint to agent about relevant files
              task_id           : str   -- correlation ID for logging
              constraints       : dict  -- arbitrary provider hints

        Returns
        -------
        AgentResult
            Populated regardless of success or failure.
            ``AgentResult.success`` is False on all error paths.

        Raises
        ------
        AgentTimeoutError
            Subprocess exceeded configured timeout.
            The subprocess is guaranteed to be terminated before raise.

        Invariants
        ----------
        - Never raises bare ``subprocess.TimeoutExpired``.
        - Never discards ``cost_usd`` on error path.
        - Never swallows ``is_error: true`` — always sets ``success=False``.
        """


class AgentTimeoutError(Exception):
    """Raised when an agent subprocess exceeds its configured timeout."""

    def __init__(self, timeout_seconds: int, task_id: str = "") -> None:
        self.timeout_seconds = timeout_seconds
        self.task_id = task_id
        super().__init__(str(self))

    def __str__(self) -> str:
        return (
            f"Agent subprocess exceeded timeout of {self.timeout_seconds}s"
            f" (task_id={self.task_id})"
        )


class ClaudeCodeNotInstalledError(Exception):
    """Raised when the ``claude`` CLI is not found on the system."""

    def __init__(
        self, remediation: str = "Run: npm install -g @anthropic-ai/claude-code"
    ) -> None:
        self.remediation = remediation
        super().__init__(str(self))

    def __str__(self) -> str:
        return self.remediation
