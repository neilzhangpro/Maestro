"""Tests for AgentFactory — Story S4.3 acceptance criteria.

Covers:
  AC-1: agent_type='claude-code' + shutil.which returns path → ClaudeCodeAgent
  AC-2: agent_type='cursor' → CursorAgent
  AC-3: agent_type='gemini' (unrecognised) → ValueError listing valid options
  AC-4: shutil.which returns None + agent_type='claude-code' → ClaudeCodeNotInstalledError propagates
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from maestro.agent.agent_factory import AgentFactory
from maestro.agent.base_agent import BaseCodeAgent, ClaudeCodeNotInstalledError
from maestro.agent.claude_code_agent import ClaudeCodeAgent
from maestro.agent.cursor_agent import CursorAgent
from maestro.config.models import MaestroConfig
from maestro.workflow.config import ClaudeCodeConfig, CursorConfig


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _cursor_config() -> MaestroConfig:
    """MaestroConfig selecting the cursor backend."""
    return MaestroConfig(
        agent_type="cursor",
        cursor=CursorConfig(),
    )


def _claude_code_config() -> MaestroConfig:
    """MaestroConfig selecting the claude-code backend."""
    return MaestroConfig(
        agent_type="claude-code",
        claude_code=ClaudeCodeConfig(api_key="test-key"),
    )


# ---------------------------------------------------------------------------
# AC-1: claude-code with valid CLI path → ClaudeCodeAgent
# ---------------------------------------------------------------------------

class TestCreateClaudeCode:
    """Given agent_type='claude-code' and shutil.which returns a valid path,
    AgentFactory.create() returns a ClaudeCodeAgent instance.
    """

    def test_returns_claude_code_agent(self):
        config = _claude_code_config()
        with patch("shutil.which", return_value="/usr/local/bin/claude"):
            agent = AgentFactory.create(config)

        assert isinstance(agent, ClaudeCodeAgent)

    def test_result_is_base_code_agent(self):
        config = _claude_code_config()
        with patch("shutil.which", return_value="/usr/local/bin/claude"):
            agent = AgentFactory.create(config)

        assert isinstance(agent, BaseCodeAgent)

    def test_passes_config_to_agent(self):
        cc_cfg = ClaudeCodeConfig(model="opus-4.6", api_key="test-key")
        config = MaestroConfig(agent_type="claude-code", claude_code=cc_cfg)

        with patch("shutil.which", return_value="/usr/local/bin/claude"):
            agent = AgentFactory.create(config)

        assert agent.config is cc_cfg


# ---------------------------------------------------------------------------
# AC-2: cursor → CursorAgent
# ---------------------------------------------------------------------------

class TestCreateCursor:
    """Given agent_type='cursor', AgentFactory.create() returns a CursorAgent
    and isinstance(result, CursorAgent) is True.
    """

    def test_returns_cursor_agent(self):
        config = _cursor_config()
        agent = AgentFactory.create(config)

        assert isinstance(agent, CursorAgent)

    def test_result_is_base_code_agent(self):
        config = _cursor_config()
        agent = AgentFactory.create(config)

        assert isinstance(agent, BaseCodeAgent)


# ---------------------------------------------------------------------------
# AC-3: unrecognised agent_type → ValueError
# ---------------------------------------------------------------------------

class TestCreateUnrecognised:
    """Given agent_type='gemini' (unrecognised), AgentFactory.create() raises
    ValueError with a message listing 'cursor' and 'claude-code'.
    """

    def test_raises_value_error(self):
        config = MaestroConfig(agent_type="gemini")
        with pytest.raises(ValueError):
            AgentFactory.create(config)

    def test_error_message_lists_valid_options(self):
        config = MaestroConfig(agent_type="gemini")
        with pytest.raises(ValueError, match="cursor"):
            AgentFactory.create(config)

    def test_error_message_lists_claude_code(self):
        config = MaestroConfig(agent_type="gemini")
        with pytest.raises(ValueError, match="claude-code"):
            AgentFactory.create(config)

    def test_error_message_contains_invalid_value(self):
        config = MaestroConfig(agent_type="gemini")
        with pytest.raises(ValueError, match="gemini"):
            AgentFactory.create(config)

    def test_empty_agent_type_raises(self):
        config = MaestroConfig(agent_type="")
        with pytest.raises(ValueError):
            AgentFactory.create(config)


# ---------------------------------------------------------------------------
# AC-4: ClaudeCodeNotInstalledError propagates
# ---------------------------------------------------------------------------

class TestClaudeCodeNotInstalledPropagation:
    """Given shutil.which returns None and agent_type='claude-code',
    ClaudeCodeNotInstalledError propagates out of the factory.
    """

    def test_error_propagates(self):
        config = _claude_code_config()
        with patch("shutil.which", return_value=None), \
             patch("maestro.agent.claude_code_agent.Path") as MockPath:
            MockPath.return_value.exists.return_value = False
            with pytest.raises(ClaudeCodeNotInstalledError):
                AgentFactory.create(config)

    def test_error_not_swallowed_as_value_error(self):
        """The factory must not catch ClaudeCodeNotInstalledError and
        re-raise it as ValueError or any other exception type.
        """
        config = _claude_code_config()
        with patch("shutil.which", return_value=None), \
             patch("maestro.agent.claude_code_agent.Path") as MockPath:
            MockPath.return_value.exists.return_value = False
            with pytest.raises(ClaudeCodeNotInstalledError):
                AgentFactory.create(config)

    def test_error_message_mentions_install(self):
        config = _claude_code_config()
        with patch("shutil.which", return_value=None), \
             patch("maestro.agent.claude_code_agent.Path") as MockPath:
            MockPath.return_value.exists.return_value = False
            with pytest.raises(ClaudeCodeNotInstalledError, match="(?i)install|not find"):
                AgentFactory.create(config)
