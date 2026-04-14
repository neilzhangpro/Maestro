"""BaseAgent abstract interface and shared types for agent backends.

All concrete backend adapters (CursorAdapter, ClaudeCodeAdapter, etc.) must
implement the :class:`BaseAgent` contract.  Shared value types live here so
the port layer imports **only** stdlib — no adapter-specific libraries.
"""

from __future__ import annotations

import abc
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable


# ---------------------------------------------------------------------------
# Error hierarchy
# ---------------------------------------------------------------------------

class AgentError(Exception):
    """Base error for all agent-related failures."""


class AgentTimeoutError(AgentError):
    """Agent stall or turn timeout exceeded."""


class AgentAuthError(AgentError):
    """Authentication or authorization failure with the backend."""


class AgentInputRequiredError(AgentError):
    """Backend requested interactive user input — not allowed in headless mode."""


class AgentExecutionError(AgentError):
    """Generic task execution failure."""


# ---------------------------------------------------------------------------
# Shared value types
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class CodingTask:
    """A unit of work submitted to an agent backend.

    Encapsulates everything the abstract layer needs to dispatch a single
    execution turn — workspace location, prompt text, and optional overrides.
    """

    workspace: Path
    prompt: str
    resume_session_id: str | None = None
    model_override: str | None = None


@dataclass(frozen=True)
class BackendMessage:
    """A message emitted by the backend during task execution.

    Higher-level than raw NDJSON events — adapters translate their native
    event format into ``BackendMessage`` instances for the orchestrator.
    """

    kind: str  # "text", "tool_use", "status", "error"
    content: str = ""
    tool_name: str = ""
    tool_path: str = ""
    session_id: str = ""


@dataclass(frozen=True)
class BackendCapabilities:
    """Describes what a backend adapter supports.

    Used by the router/rules engine to decide which backend to dispatch to.
    """

    streaming: bool = False
    multi_turn: bool = False
    tool_use: bool = False
    model_override: bool = False
    budget_control: bool = False
    supported_models: tuple[str, ...] = ()


@dataclass(frozen=True)
class TurnResult:
    """Result of a single agent execution turn."""

    session_id: str
    duration_ms: int
    success: bool
    output_text: str
    error: str | None = None


# ---------------------------------------------------------------------------
# Abstract base
# ---------------------------------------------------------------------------

class BaseAgent(abc.ABC):
    """Abstract interface that all agent backend adapters must implement.

    The orchestrator programs against this port; concrete adapters
    (Cursor, Claude Code, future backends) provide the implementations.
    """

    @abc.abstractmethod
    def execute_task(
        self,
        task: CodingTask,
        *,
        on_message: Callable[[BackendMessage], None] | None = None,
        cancel_event: threading.Event | None = None,
    ) -> TurnResult:
        """Execute a coding task and return the result.

        Parameters
        ----------
        task:
            The work to perform — workspace path, prompt, optional overrides.
        on_message:
            Optional callback invoked for each message the backend emits
            during execution (tool calls, status updates, text output).
        cancel_event:
            When set, the adapter should abort execution as soon as possible.

        Returns
        -------
        TurnResult with session_id, timing, success flag, and output text.

        Raises
        ------
        AgentError (or a subclass) on unrecoverable failures.
        """

    @abc.abstractmethod
    def health_check(self) -> bool:
        """Return ``True`` if the backend is available and ready to accept tasks.

        Implementations should verify that the CLI binary exists, required
        API keys are set, and any external service is reachable.  The check
        must be fast (< 5 s) and must not have side-effects.
        """

    @property
    @abc.abstractmethod
    def capabilities(self) -> BackendCapabilities:
        """Report the capabilities of this backend adapter.

        Called by the router/rules engine to make dispatch decisions.
        Must be cheap to evaluate (cached or static).
        """
