"""Base agent interface and shared types for the provider-adapter layer.

Defines the stable contract that all coding-agent adapters (CursorAgent,
ClaudeCodeAgent, …) must implement.  Owns ``AgentResult``, ``BaseCodeAgent``,
and all custom exception types.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass(frozen=True)
class AgentResult:
    """Normalised result returned by every agent adapter."""

    success: bool
    output: str = ""
    cost_usd: float = 0.0
    num_turns: int = 0
    session_id: str = ""
    error: str | None = None


class AgentTimeoutError(Exception):
    """Subprocess exceeded configured timeout."""


class ClaudeCodeNotInstalledError(Exception):
    """The ``claude`` CLI binary was not found on ``PATH``."""


class BaseCodeAgent(ABC):
    """Abstract base for all coding-agent adapters.

    Concrete subclasses wrap a specific CLI tool (Cursor, Claude Code, …)
    and expose a uniform ``execute`` interface to the orchestrator.
    """

    @abstractmethod
    def execute(self, task: str, context: dict) -> AgentResult:
        """Execute a coding task and return a normalised result.

        Parameters
        ----------
        task:
            The natural-language task prompt.
        context:
            Arbitrary key/value pairs forwarded to the adapter (e.g.
            ``working_directory``, ``resume_session_id``).

        Returns
        -------
        AgentResult
            Always returned — never ``None``.  On failure ``success=False``
            and ``error`` is populated.

        Raises
        ------
        AgentTimeoutError
            Subprocess exceeded configured timeout.
        """
