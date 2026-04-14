"""Agent runner abstraction — Headless CLI and ACP implementations.

Public API re-exports from the abstract base layer so consumers can write::

    from maestro.agent import BaseAgent, CodingTask, TurnResult
"""

from maestro.agent.base import (
    AgentError,
    AgentAuthError,
    AgentExecutionError,
    AgentInputRequiredError,
    AgentTimeoutError,
    BackendCapabilities,
    BackendMessage,
    BaseAgent,
    CodingTask,
    TurnResult,
)

__all__ = [
    "AgentError",
    "AgentAuthError",
    "AgentExecutionError",
    "AgentInputRequiredError",
    "AgentTimeoutError",
    "BackendCapabilities",
    "BackendMessage",
    "BaseAgent",
    "CodingTask",
    "TurnResult",
]
