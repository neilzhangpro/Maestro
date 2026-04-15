"""Provider dispatch gate — constructs the correct BaseCodeAgent from config.

Single point of ``agent_type`` branching so that the orchestrator never
contains provider-specific logic.
"""

from __future__ import annotations

from maestro.agent.base_agent import BaseCodeAgent
from maestro.config.models import MaestroConfig

_VALID_AGENT_TYPES = ("cursor", "claude-code")


class AgentFactory:
    """Construct a :class:`BaseCodeAgent` adapter from a :class:`MaestroConfig`."""

    @staticmethod
    def create(config: MaestroConfig) -> BaseCodeAgent:
        """Resolve *config.agent_type* to a concrete adapter instance.

        Parameters
        ----------
        config : MaestroConfig
            Top-level config containing ``agent_type`` and the relevant
            provider sub-config (``cursor`` or ``claude_code``).

        Returns
        -------
        BaseCodeAgent
            Ready-to-use adapter.

        Raises
        ------
        ValueError
            If ``config.agent_type`` is not one of the recognised values.
        ClaudeCodeNotInstalledError
            Propagated from :class:`ClaudeCodeAgent.__init__` when the
            ``claude`` CLI is not found on ``PATH``.
        """
        agent_type = config.agent_type

        if agent_type == "cursor":
            from maestro.agent.cursor_agent import CursorAgent

            cursor_cfg = config.cursor or _default_cursor_config()
            return CursorAgent(cursor_cfg)

        if agent_type == "claude-code":
            from maestro.agent.claude_code_agent import ClaudeCodeAgent

            claude_cfg = config.claude_code or _default_claude_code_config()
            return ClaudeCodeAgent(claude_cfg)

        raise ValueError(
            f"Unrecognised agent_type: {agent_type!r}. "
            f"Valid options are: {', '.join(repr(t) for t in _VALID_AGENT_TYPES)}"
        )


def _default_cursor_config():
    """Return a default CursorConfig when none is provided."""
    from maestro.config.models import CursorConfig as CursorCfg

    return CursorCfg()


def _default_claude_code_config():
    """Return a default ClaudeCodeConfig when none is provided."""
    from maestro.config.models import ClaudeCodeConfig as ClaudeCodeCfg

    return ClaudeCodeCfg()
