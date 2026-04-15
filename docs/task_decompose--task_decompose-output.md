```json
{
  "type": "implementation-tasks",
  "version": 1,
  "stories": [
    {
      "id": "T1",
      "parent_story_id": "S1.1",
      "epic_id": "E1",
      "title": "Create agents/__init__.py package marker",
      "acceptance_criteria": [
        "File agents/__init__.py exists and is importable as a package",
        "No circular imports when importing from agents package",
        "mypy --strict passes on the file"
      ],
      "affected_files": [
        "agents/__init__.py"
      ],
      "implementation_steps": [
        "Create agents/ directory if it does not exist",
        "Create agents/__init__.py as an empty file or with a single module-level docstring: 'Provider adapter package for Maestro.'",
        "Verify: python -c 'import agents' succeeds from repo root"
      ],
      "test_requirements": [
        "No dedicated test needed — import smoke test is sufficient; verified by T2's test suite importing from agents.base_agent"
      ],
      "size": "S",
      "blocked_by": [],
      "sprint": 1
    },
    {
      "id": "T2",
      "parent_story_id": "S1.1",
      "epic_id": "E1",
      "title": "Implement AgentResult dataclass in agents/base_agent.py",
      "acceptance_criteria": [
        "AgentResult is a @dataclass with fields: success: bool, output: str, cost_usd: float, num_turns: int, session_id: str, error: str | None",
        "All fields have explicit type annotations compatible with mypy --strict",
        "cost_usd defaults are NOT None — field is always numeric (0.0 on error path)",
        "AgentResult can be instantiated with keyword arguments only (no positional ambiguity)",
        "mypy --strict agents/base_agent.py passes with zero errors"
      ],
      "affected_files": [
        "agents/base_agent.py"
      ],
      "implementation_steps": [
        "Create agents/base_agent.py",
        "Add top-of-file imports: from __future__ import annotations, from dataclasses import dataclass, field, from typing import Optional",
        "Define AgentResult as @dataclass with fields in this order: success: bool, output: str, cost_usd: float, num_turns: int, session_id: str, error: Optional[str] = None",
        "Add a module-level docstring explaining this is the stable interface layer — no subprocess, no config, no logging",
        "Do NOT add BaseCodeAgent ABC yet — that is T3"
      ],
      "test_requirements": [
        "tests/test_base_agent.py: test_agent_result_defaults — instantiate AgentResult(success=True, output='ok', cost_usd=0.5, num_turns=2, session_id='sess-1') and assert all fields",
        "tests/test_base_agent.py: test_agent_result_error_path — instantiate with success=False, output='', cost_usd=0.0, num_turns=0, session_id='', error='something failed' and assert error is str not None",
        "tests/test_base_agent.py: test_agent_result_cost_never_none — assert isinstance(result.cost_usd, float) is True for both success and error instances"
      ],
      "size": "S",
      "blocked_by": ["T1"],
      "sprint": 1
    },
    {
      "id": "T3",
      "parent_story_id": "S1.1",
      "epic_id": "E1",
      "title": "Implement BaseCodeAgent ABC and custom exceptions in agents/base_agent.py",
      "acceptance_criteria": [
        "BaseCodeAgent is an ABC with a single @abstractmethod execute(self, task: str, context: dict) -> AgentResult",
        "AgentTimeoutError(Exception) is defined with an informative __str__ that includes timeout_seconds",
        "ClaudeCodeNotInstalledError(Exception) is defined with a remediation hint in its message",
        "Neither exception inherits from each other — both are direct Exception subclasses",
        "Attempting to instantiate BaseCodeAgent directly raises TypeError",
        "mypy --strict agents/base_agent.py passes with zero errors",
        "flake8 agents/base_agent.py passes with zero warnings"
      ],
      "affected_files": [
        "agents/base_agent.py"
      ],
      "implementation_steps": [
        "Add imports: from abc import ABC, abstractmethod",
        "Define class AgentTimeoutError(Exception): with __init__(self, timeout_seconds: int, task_id: str = '') and a __str__ returning f'Claude Code subprocess exceeded timeout of {self.timeout_seconds}s (task_id={self.task_id})'",
        "Define class ClaudeCodeNotInstalledError(Exception): with __init__(self, remediation: str = 'Run: npm install -g @anthropic-ai/claude-code') and a __str__ returning the remediation message",
        "Define class BaseCodeAgent(ABC): with @abstractmethod def execute(self, task: str, context: dict) -> AgentResult: ... and a docstring reproducing the full contract from architecture section 4.1 (Parameters, Returns, Raises)",
        "Ensure execute() docstring explicitly states the three invariants: never raises bare TimeoutExpired, never discards cost_usd, never swallows is_error"
      ],
      "test_requirements": [
        "tests/test_base_agent.py: test_base_agent_is_abstract — assert that attempting BaseCodeAgent() raises TypeError",
        "tests/test_base_agent.py: test_concrete_subclass_must_implement_execute — define a local EmptyAgent(BaseCodeAgent) with no execute() and assert instantiation raises TypeError",
        "tests/test_base_agent.py: test_concrete_subclass_can_implement_execute — define a local StubAgent(BaseCodeAgent) with execute() returning a valid AgentResult and assert StubAgent().execute('task', {}) returns AgentResult",
        "tests/test_base_agent.py: test_agent_timeout_error_message — assert 'timeout' in str(AgentTimeoutError(300, 'task-1')).lower() and '300' in str(AgentTimeoutError(300, 'task-1'))",
        "tests/test_base_agent.py: test_claude_code_not_installed_error_has_remediation — assert 'npm' in str(ClaudeCodeNotInstalledError()) or 'install' in str(ClaudeCodeNotInstalledError()).lower()"
      ],
      "size": "S",
      "blocked_by": ["T2"],
      "sprint": 1
    },
    {
      "id": "T4",
      "parent_story_id": "S1.4",
      "epic_id": "E1",
      "title": "Create config/__init__.py package marker",
      "acceptance_criteria": [
        "File config/__init__.py exists and is importable",
        "python -c 'import config' succeeds from repo root",
        "mypy --strict passes on the file"
      ],
      "affected_files": [
        "config/__init__.py"
      ],
      "implementation_steps": [
        "Create config/ directory if it does not exist",
        "Create config/__init__.py as an empty file or with docstring: 'Configuration package for Maestro.'"
      ],
      "test_requirements": [
        "No dedicated test — import smoke test covered by T5's test suite"
      ],
      "size": "S",
      "blocked_by": [],
      "sprint": 1
    },
    {
      "id": "T5",
      "parent_story_id": "S1.4",
      "epic_id": "E1",
      "title": "Implement ClaudeCodeConfig dataclass in config/models.py",
      "acceptance_criteria": [
        "ClaudeCodeConfig is a @dataclass with fields matching architecture section 3.1 exactly: max_turns: int = 10, timeout_seconds: int = 300, default_model: str = '', working_directory: str = '', allowed_tools: list[str] with default_factory",
        "Default allowed_tools list is exactly: ['Read', 'Write', 'Edit', 'MultiEdit', 'Bash', 'Glob', 'Grep', 'LS']",
        "All fields have type annotations; list[str] uses built-in list not typing.List for Python 3.10+ compatibility",
        "mypy --strict config/models.py passes"
      ],
      "affected_files": [
        "config/models.py"
      ],
      "implementation_steps": [
        "Create config/models.py",
        "Add imports: from __future__ import annotations, from dataclasses import dataclass, field",
        "Define ClaudeCodeConfig as @dataclass with all fields and defaults from architecture section 3.1",
        "For allowed_tools use: allowed_tools: list[str] = field(default_factory=lambda: ['Read', 'Write', 'Edit', 'MultiEdit', 'Bash', 'Glob', 'Grep', 'LS'])",
        "Add a class-level docstring: 'Configuration for the ClaudeCodeAgent adapter. Loaded from the claude_code: block in config.yaml.'"
      ],
      "test_requirements": [
        "tests/test_config_models.py: test_claude_code_config_defaults — instantiate ClaudeCodeConfig() and assert max_turns==10, timeout_seconds==300, default_model=='', working_directory==''",
        "tests/test_config_models.py: test_claude_code_config_default_tools — assert ClaudeCodeConfig().allowed_tools == ['Read', 'Write', 'Edit', 'MultiEdit', 'Bash', 'Glob', 'Grep', 'LS']",
        "tests/test_config_models.py: test_claude_code_config_tools_are_independent_instances — assert ClaudeCodeConfig().allowed_tools is not ClaudeCodeConfig().allowed_tools (default_factory creates new list each time)",
        "tests/test_config_models.py: test_claude_code_config_override — instantiate ClaudeCodeConfig(max_turns=5, timeout_seconds=60) and assert overrides are respected"
      ],
      "size": "S",
      "blocked_by": ["T4"],
      "sprint": 1
    },
    {
      "id": "T6",
      "parent_story_id": "S1.4",
      "epic_id": "E1",
      "title": "Implement CursorConfig and MaestroConfig dataclasses in config/models.py",
      "acceptance_criteria": [
        "CursorConfig is a @dataclass that preserves all existing Cursor configuration fields extracted from maestro.py (implementation must verify actual field names at extraction time)",
        "MaestroConfig is a @dataclass with fields: agent_type: str, claude_code: ClaudeCodeConfig | None = None, cursor: CursorConfig | None = None",
        "MaestroConfig.agent_type accepted values are 'cursor' and 'claude-code' — validated at loader level not model level",
        "Optional fields use ClaudeCodeConfig | None syntax (Python 3.10+ union) not Optional[ClaudeCodeConfig]",
        "mypy --strict config/models.py passes with zero errors on the complete file"
      ],
      "affected_files": [
        "config/models.py"
      ],
      "implementation_steps": [
        "Inspect maestro.py to identify all Cursor-specific config fields currently used (e.g. model name, API key reference, etc.) — record them as CursorConfig fields",
        "Define CursorConfig as @dataclass with the fields identified above; use sensible defaults where current code uses top-of-file constants",
        "Define MaestroConfig as @dataclass with agent_type: str, claude_code: ClaudeCodeConfig | None = None, cursor: CursorConfig | None = None",
        "Add a module-level docstring for models.py: 'Typed configuration dataclasses for Maestro. All config is loaded by config/config_loader.py — these classes are pure data with no I/O.'"
      ],
      "test_requirements": [
        "tests/test_config_models.py: test_maestro_config_cursor_mode — MaestroConfig(agent_type='cursor', cursor=CursorConfig()) has claude_code==None",
        "tests/test_config_models.py: test_maestro_config_claude_code_mode — MaestroConfig(agent_type='claude-code', claude_code=ClaudeCodeConfig()) has cursor==None",
        "tests/test_config_models.py: test_maestro_config_defaults — MaestroConfig(agent_type='cursor') has both claude_code and cursor as None",
        "tests/test_config_models.py: test_mypy_strict_compliance — verified via CI mypy --strict config/models.py (not a pytest test but a CI gate)"
      ],
      "size": "S",
      "blocked_by": ["T5"],
      "sprint": 1
    },
    {
      "id": "T7",
      "parent_story_id": "S1.2",
      "epic_id": "E1",
      "title": "Audit and document existing Cursor invocation logic in maestro.py",
      "acceptance_criteria": [
        "A code comment block (or a temporary EXTRACTION.md file) identifies every line/function in maestro.py that is Cursor-specific",
        "The subprocess command shape used by the existing Cursor path is documented (command, args, env vars, cwd, timeout if any)",
        "Any Cursor-specific imports in maestro.py are listed",
        "No code changes to maestro.py in this task — audit only"
      ],
      "affected_files": [
        "maestro.py"
      ],
      "implementation_steps": [
        "Open maestro.py and identify all code blocks that directly invoke Cursor (subprocess calls, Cursor-specific config reads, Cursor-specific error handling)",
        "Document the existing subprocess.run or subprocess.Popen call shape for Cursor: command list, environment variables used, working directory, timeout value if set",
        "Note any global state or module-level variables that Cursor invocation depends on",
        "Record findings in a code comment block at the top of maestro.py or in a temporary EXTRACTION.md — this becomes the spec for T8"
      ],
      "test_requirements": [
        "No test for this task — it is a discovery/documentation step",
        "Output of this task is consumed as input by T8"
      ],
      "size": "S",
      "blocked_by": ["T3", "T6"],
      "sprint": 1
    },
    {
      "id": "T8",
      "parent_story_id": "S1.2",
      "epic_id": "E1",
      "title": "Implement CursorAgent class in agents/cursor_agent.py",
      "acceptance_criteria": [
        "CursorAgent(BaseCodeAgent) is defined in agents/cursor_agent.py",
        "CursorAgent.__init__(self, config: CursorConfig) stores config without invoking subprocess",
        "CursorAgent.execute(self, task: str, context: dict) -> AgentResult faithfully replicates the existing Cursor subprocess invocation logic identified in T7",
        "execute() wraps subprocess.TimeoutExpired in AgentTimeoutError — never propagates raw TimeoutExpired",
        "execute() returns AgentResult with success, output, cost_usd=0.0, num_turns=0, session_id='' on all paths (Cursor provides no cost/session data)",
        "mypy --strict agents/cursor_agent.py passes",
        "All existing Cursor integration behaviour is preserved — no functional change, only encapsulation"
      ],
      "affected_files": [
        "agents/cursor_agent.py"
      ],
      "implementation_steps": [
        "Create agents/cursor_agent.py",
        "Import: from __future__ import annotations, import subprocess, from agents.base_agent import BaseCodeAgent, AgentResult, AgentTimeoutError,