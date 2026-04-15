```json
{
  "epics": [
    {
      "id": "E1",
      "title": "Provider Abstraction Layer — Phase 0 Foundation",
      "stories": [
        {
          "id": "S1.1",
          "title": "As a Maestro Contributor, I want a documented BaseCodeAgent abstract class with AgentResult and custom exceptions defined in base_agent.py, so that I can implement a new provider adapter without reading or modifying the orchestrator core.",
          "acceptance_criteria": [
            "Given base_agent.py is created in the agents/ directory, when it is imported, then BaseCodeAgent is an ABC exposing exactly one abstract method: execute(task: str, context: dict) -> AgentResult.",
            "Given the module is imported, when AgentResult is inspected, then it is a dataclass with fields: success: bool, output: str, cost_usd: float, num_turns: int, session_id: str, error: str | None.",
            "Given the module is imported, when AgentTimeoutError and ClaudeCodeNotInstalledError are inspected, then both are defined as subclasses of Exception with docstrings describing the remediation step.",
            "Given a developer subclasses BaseCodeAgent without implementing execute(), when they instantiate the subclass, then Python raises TypeError at instantiation time."
          ],
          "size": "S",
          "blocked_by": [],
          "sprint": 1
        },
        {
          "id": "S1.2",
          "title": "As a Maestro maintainer, I want the existing Cursor invocation logic extracted into a CursorAgent class in cursor_agent.py that implements BaseCodeAgent, so that the orchestrator dispatches Cursor tasks via the same interface as all future providers.",
          "acceptance_criteria": [
            "Given cursor_agent.py is created, when CursorAgent.execute(task, context) is called, then it invokes the same subprocess command as the pre-refactor maestro.py code path, with no behavioural change to Cursor task execution.",
            "Given the refactor is complete, when maestro.py is inspected, then it contains zero direct Cursor subprocess calls or Cursor-specific imports — all Cursor logic lives exclusively in cursor_agent.py.",
            "Given the full pre-existing test suite is run after extraction, when results are collected, then zero previously-passing Cursor tests regress.",
            "Given CursorAgent returns a result, when AgentResult is inspected, then session_id is set to empty string '' (Cursor has no session concept) and all other fields are populated consistently with the BaseCodeAgent contract."
          ],
          "size": "M",
          "blocked_by": ["S1.1"],
          "sprint": 1
        },
        {
          "id": "S1.3",
          "title": "As a Maestro orchestrator, I want an AgentFactory.create(config) method that constructs the correct BaseCodeAgent adapter from the agent_type config value, so that maestro.py never contains provider-specific branching logic.",
          "acceptance_criteria": [
            "Given agent_factory.py is created, when AgentFactory.create(config) is called with agent_type: 'cursor', then it returns a CursorAgent instance and no ClaudeCodeAgent is instantiated.",
            "Given AgentFactory.create(config) is called with agent_type: 'claude-code', when the call completes, then it returns a ClaudeCodeAgent instance.",
            "Given AgentFactory.create(config) is called with an unrecognised agent_type value, when the call executes, then it raises ValueError with a message identifying the invalid value and listing valid options.",
            "Given maestro.py is updated to use AgentFactory.create(config) at startup, when the file is inspected, then it contains no if/else or match/case blocks on agent_type after the factory call."
          ],
          "size": "S",
          "blocked_by": ["S1.2"],
          "sprint": 1
        },
        {
          "id": "S1.4",
          "title": "As a Maestro maintainer, I want typed config dataclasses (MaestroConfig, ClaudeCodeConfig, CursorConfig) defined in config/models.py, so that all config access is type-safe and IDE-navigable across the codebase.",
          "acceptance_criteria": [
            "Given config/models.py is created, when ClaudeCodeConfig is instantiated with no arguments, then it carries defaults: max_turns=10, timeout_seconds=300, default_model='', working_directory='', and allowed_tools=['Read','Write','Edit','MultiEdit','Bash','Glob','Grep','LS'].",
            "Given MaestroConfig is defined, when it is inspected, then agent_type: str, claude_code: ClaudeCodeConfig | None, and cursor: CursorConfig | None are all present as typed fields.",
            "Given any config dataclass is instantiated, when mypy --strict is run against config/models.py, then zero type errors are reported.",
            "Given config/models.py is imported in agents/agent_factory.py and agents/claude_code_agent.py, when flake8 is run, then no unused-import warnings are emitted."
          ],
          "size": "S",
          "blocked_by": [],
          "sprint": 1
        }
      ]
    },
    {
      "id": "E2",
      "title": "ClaudeCodeAgent Adapter — Core Implementation",
      "stories": [
        {
          "id": "S2.1",
          "title": "As a Maestro orchestrator, I want ClaudeCodeAgent.__init__ to verify the claude CLI is present via shutil.which at startup and raise ClaudeCodeNotInstalledError with an actionable installation message if it is absent, so that users get a fast, clear failure before any task execution begins.",
          "acceptance_criteria": [
            "Given shutil.which('claude') returns None, when ClaudeCodeAgent is instantiated, then ClaudeCodeNotInstalledError is raised before execute() is ever called.",
            "Given ClaudeCodeNotInstalledError is raised, when its message is inspected, then it contains the exact string 'npm install -g @anthropic-ai/claude-code'.",
            "Given shutil.which('claude') returns a valid path, when ClaudeCodeAgent is instantiated, then no exception is raised and the instance is returned successfully.",
            "Given the startup check completes (found or not found), when DEBUG logs are inspected, then a log entry records the claude_path value (or absence) and agent_type."
          ],
          "size": "S",
          "blocked_by": ["S1.1", "S1.4"],
          "sprint": 2
        },
        {
          "id": "S2.2",
          "title": "As a Claude Code Native developer, I want ClaudeCodeAgent._build_command() to construct the correct subprocess command list with --print, --output-format json, --max-turns, and --allowedTools flags, so that my tasks are executed via claude CLI with the right safety controls applied on every invocation.",
          "acceptance_criteria": [
            "Given max_turns=10 and allowed_tools=['Read','Write','Bash'], when _build_command(task, context) is called, then the returned list contains ['--print', '--output-format', 'json', '--max-turns', '10', '--allowedTools', 'Read,Write,Bash'] as contiguous elements.",
            "Given default_model is set to a non-empty string, when _build_command is called, then '--model' and the model string appear as adjacent elements in the command list.",
            "Given default_model is empty string, when _build_command is called, then '--model' does not appear anywhere in the command list.",
            "Given any configuration, when the command list is inspected, then '--no-permission-prompt' is absent from the list.",
            "Given the command is built, when DEBUG logs are inspected, then the logged cmd truncates the task string to 200 characters and the ANTHROPIC_API_KEY value does not appear anywhere in the log output."
          ],
          "size": "S",
          "blocked_by": ["S2.1"],
          "sprint": 2
        },
        {
          "id": "S2.3",
          "title": "As a Maestro orchestrator, I want ClaudeCodeAgent._run_subprocess() to invoke the claude CLI via subprocess.run with shell=False, a timeout, the correct cwd, and full environment passthrough, so that tasks execute securely and are guaranteed to terminate within the configured timeout.",
          "acceptance_criteria": [
            "Given a constructed command list, when _run_subprocess is called, then subprocess.run is called with shell=False, capture_output=True, text=True, and env=os.environ.",
            "Given working_directory is set in config, when _run_subprocess is called, then the cwd argument to subprocess.run equals that configured path.",
            "Given working_directory is empty string, when _run_subprocess is called, then cwd defaults to the process current working directory at execution time.",
            "Given subprocess.run raises subprocess.TimeoutExpired, when _run_subprocess handles the exception, then the subprocess is terminated (proc.kill() or equivalent), an AgentTimeoutError is raised with the timeout_seconds value in the message, and the error is logged at ERROR level before propagation.",
            "Given a unit test patches subprocess.run, when the patched call arguments are asserted, then 'shell' is False and the task string appears as the final positional element in cmd — never interpolated into a shell string."
          ],
          "size": "M",
          "blocked_by": ["S2.2"],
          "sprint": 2
        },
        {
          "id": "S2.4",
          "title": "As a Maestro orchestrator, I want ClaudeCodeAgent._parse_response() to convert Claude Code's JSON stdout into a populated AgentResult for both success and error responses, so that the orchestrator always receives a consistent, typed result regardless of outcome.",
          "acceptance_criteria": [
            "Given Claude Code returns JSON with is_error: false and all fields present, when _parse_response is called, then AgentResult.success is True, output equals the result field, cost_usd is a positive float matching the JSON value, num_turns is a positive int matching the JSON value, session_id is a non-empty string, and error is None.",
            "Given Claude Code returns JSON with is_error: true, when _parse_response is called, then AgentResult.success is False, error contains the JSON error field string, output is empty string '', and cost_usd and num_turns are still populated from the JSON response.",
            "Given json.loads() raises an exception on malformed stdout, when _parse_response handles it, then AgentResult.success is False, error contains both the raw stdout and the parse exception message, and no bare exception propagates to the caller.",
            "Given any JSON response, when all fields are accessed via .get(key, default), then cost_usd defaults to 0.0 (not None) and session_id defaults to '' if absent from the response.",
            "Given any response is received, when DEBUG logs are inspected, then the full raw JSON stdout is logged before parsing begins."
          ],
          "size": "M",
          "blocked_by": ["S2.3"],
          "sprint": 2
        },
        {
          "id": "S2.5",
          "title": "As a Maestro operator, I want ClaudeCodeAgent._log_result() to emit a structured INFO or WARNING log entry containing cost_usd, num_turns, session_id, and task_id on every invocation regardless of success or failure, so that I have complete cost observability across all Claude Code tasks.",
          "acceptance_criteria": [
            "Given a successful AgentResult is returned, when the log output is inspected, then an INFO-level entry contains numeric cost_usd, numeric num_turns, session_id string, and task_id correlation key.",
            "Given an error AgentResult is returned (success=False), when the log output is inspected, then a WARNING-level entry contains cost_usd (never None or absent), num_turns, session_id, task_id, and the error message.",
            "Given a timeout occurs before a result is returned, when the log output is inspected, then an ERROR-level entry is emitted with timeout_seconds and task_id before AgentTimeoutError propagates.",
            "Given any invocation outcome, when logs are grep-searched for 'ANTHROPIC_API_KEY' or 'sk-ant-', then zero matches are found in the log output."
          ],
          "size": "S",
          "blocked_by": ["S2.4"],
          "sprint": 2
        },
        {
          "id": "S2.6",
          "title": "As a Maestro orchestrator, I want ClaudeCodeAgent.execute() to compose _build_command, _run_subprocess, _parse_response, and _log_result into a single public method that satisfies the BaseCodeAgent contract, so that the orchestrator can treat ClaudeCodeAgent identically to CursorAgent.",
          "acceptance_criteria": [
            "Given ANTHROPIC_API_KEY is set and claude CLI is installed, when ClaudeCodeAgent.execute(task, context) is called, then a subprocess is spawned with the command shape: claude --print --output-format json --max-turns N --allowedTools '...' task_prompt, and an AgentResult is returned.",
            "Given execute() is called and the subprocess succeeds, when AgentResult is returned, then all six fields (success, output, cost_usd, num_turns, session_id, error) are populated and success is True.",
            "Given execute() is called and the subprocess returns is_error: true, when AgentResult is returned, then success is False and error is non-empty — the exception does not propagate to the orchestrator.",
            "Given execute() is called and timeout elapses, when the exception propagates, then AgentTimeoutError is raised (not subprocess.TimeoutExpired) and the subprocess has been terminated.",
            "Given a unit test mocks subprocess.run with a fixture success JSON payload, when execute() is called, then the returned AgentResult matches the fixture values exactly."
          ],
          "size": "M",
          "blocked_by": ["S2.5"],
          "sprint": 3
        }
      ]
    },
    {
      "id": "E3",
      "title": "Orchestrator Integration and Configuration",
      "stories": [
        {
          "id": "S3.1",
          "title": "As a Multi-Tool Architect, I want the config loader to parse the claude_code: YAML block into a ClaudeCodeConfig dataclass and extend agent_type to accept 'claude-code', so that I can configure per-environment provider selection in a single config.yaml file.",
          "acceptance_criteria": [
            "Given a config.yaml containing agent_type: 'claude-code' and a claude_code: block with all fields, when config_loader.py loads the file, then a MaestroConfig instance is returned with claude_code field populated and all ClaudeCodeConfig values matching the YAML.",
            "Given a config.yaml with agent_type: 'cursor' and no claude_code: block, when the config is loaded, then MaestroConfig.claude_code is None and no error is raised — existing Cursor behaviour is unchanged.",
            "Given the claude_code: block omits optional fields (e.g. default_model, working_directory), when the config is loaded, then ClaudeCodeConfig defaults (max_turns=10, timeout_seconds=300, allowed_tools=[...]) are applied without error.",
            "Given config.yaml.example is committed to the repository, when it is opened, then it contains a complete commented reference for all agent_type values, the full claude_code: block, and the existing cursor config block."
          ],
          "size": "M",
          "blocked_by": ["S1.4"],
          "sprint": 2
        },
        {
          "id": "S3.2",
          "title": "As a Maestro maintainer, I want maestro.py updated to call AgentFactory.create(config) once at startup and dispatch all tasks via agent.execute(task, context), so that the orchestrator core contains zero provider-specific logic and satisfies NFR-07.",
          "acceptance_criteria": [
            "Given maestro.py is inspected after the change, when a grep for 'cursor' and 'claude' is performed on the orchestrator module, then zero provider-specific import statements, subprocess calls, or conditional branches are found.",
            "Given agent_type: 'cursor' is configured, when Maestro runs a task end-to-end, then CursorAgent.execute() is called and the result is handled identically to the pre-refactor behaviour.",
            "Given agent_type: 'claude-code' is configured, when Maestro runs a task end-to-end, then ClaudeCodeAgent.execute() is called and the AgentResult is consumed by the orchestrator pipeline.",
            "Given an unrecognised agent_type is set in config, when Maestro starts, then ValueError from AgentFactory is surfaced with a human-readable message and the process exits with non-zero status."
          ],
          "size": "M",
          "blocked_by": ["S1.3", "S2.6", "S3.1"],
          "sprint": 3
        },
        {
          "id": "S3.3",
          "title": "As a Maestro operator, I want the logging layer extended to emit cost_usd, num_turns, and session_id as structured fields on every agent invocation log entry, so that I can grep or parse logs to derive per-run cost summaries across both providers.",
          "acceptance_criteria": [
            "Given a Claude Code invocation completes successfully, when INFO logs are parsed, then a single log entry contains all of: agent_type='claude-code', success=True, cost_usd (numeric), num_turns (integer), session_id (string), task_id (string).",
            "Given a Claude Code invocation fails (is_error: true), when WARNING logs are parsed, then cost_usd is present as a numeric value — it is never absent, None, or omitted on the error path.",
            "Given a Cursor invocation completes, when INFO logs are parsed, then the log entry contains agent_type='cursor', success, cost_usd=0.0, num_turns=0, and session_id='' — the schema is uniform across providers.",
            "Given logs from a mixed-provider run are inspected, when filtered by task_id, then each task_id appears exactly once across all provider log entries, enabling correlation."
          ],
          "size": "S",
          "blocked_by": ["S1.2", "S2.5"],
          "sprint": 3
        },
        {
          "id": "S3.4",
          "title": "As a Claude Code Native developer, I want .env.example updated with ANTHROPIC_API_KEY and a config.yaml.example committed with the full claude_code: reference block, so that I can configure Maestro for Claude Code in under 5 minutes from a fresh clone.",
          "acceptance_criteria": [
            "Given .env.example is opened, when its contents are inspected, then ANTHROPIC_API_KEY=sk-ant-... appears as a documented entry alongside existing keys, with a comment indicating it is required when agent_type is claude-code.",
            "Given config.yaml.example is opened, when its contents are inspected, then agent_type field shows both valid values ('cursor' | 'claude-code') in a comment, and the full claude_code: block with all defaults is present and syntactically valid YAML.",
            "Given a developer copies config.yaml.example to config.yaml and sets agent_type: 'claude-code', when config_loader.py loads the file, then no KeyError or validation error is raised and a valid MaestroConfig is returned.",
            "Given .env is in .gitignore, when git status is run after adding a real ANTHROPIC_API_KEY to .env, then .env does not appear in tracked files."
          ],
          "size": "S",
          "blocked_by": ["S3.1"],
          "sprint": 3
        }
      ]
    },
    {
      "id": "E4",
      "title": "Test Coverage and Documentation",
      "stories": [
        {
          "id": "S4.1",
          "title": "As a Maestro maintainer, I want unit tests for ClaudeCodeAgent covering successful execution, is_error response, timeout, and CLI-not-installed scenarios with mocked subprocess.run, so that every critical code path is regression-protected without requiring a live claude CLI or API key.",
          "acceptance_criteria": [
            "Given tests/test_claude_code_agent.py exists, when pytest is run, then tests covering at minimum these four scenarios pass: (1) subprocess returns success JSON fixture → AgentResult.success=True with all fields populated, (2) subprocess returns is_error:true JSON fixture → AgentResult.success=False with error populated, (3) subprocess.run raises TimeoutExpired → AgentTimeoutError is raised and subprocess is terminated, (4) shutil.which returns None → ClaudeCodeNotInstalledError is raised with correct installation message.",
            "Given the --allowedTools test case runs, when the mocked subprocess.run call arguments are asserted, then '--no-permission-prompt' is absent from the cmd list in all four scenarios.",
            "Given the success scenario test runs, when cost_usd and num_turns are asserted, then both match the fixture JSON values exactly — neither is None nor 0.0 when the fixture provides real values.",
            "Given all four test scenarios run, when log output is captured, then cost_usd appears in a log entry for every scenario including the timeout and CLI-absent paths."
          ],
          "size": "M",
          "blocked_by": ["S2.6"],
          "sprint": 3
        },
        {
          "id": "S4.2",
          "title": "As a Maestro maintainer, I want regression tests for CursorAgent confirming that the extraction refactor has not changed any Cursor behaviour, so that the CI gate can enforce NFR-01 on every commit to feature/claude-code-support.",
          "acceptance_criteria": [
            "Given tests/test_cursor_agent.py exists, when pytest tests/test_cursor_agent.py is run, then all tests that existed before the Epic 1 refactor pass without modification.",
            "Given the test suite is run with agent_type: 'cursor' configured, when the test for provider isolation executes, then ClaudeCodeAgent is never instantiated and no claude subprocess is spawned.",
            "Given a new test asserts the AgentFactory routing, when AgentFactory.create() is called with agent_type='cursor', then the returned instance is of type CursorAgent (not BaseCodeAgent or ClaudeCodeAgent).",
            "Given the full test suite runs in CI on ubuntu-22.04 and macos-13, when results are collected across Python 3.10, 3.11, and 3.12 matrix entries, then zero failures are reported on any combination."
          ],
          "size": "M",
          "blocked_by": ["S1.3", "S4.1"],
          "sprint": 4
        },
        {
          "id": "S4.3",
          "title": "As a Maestro maintainer, I want unit tests for AgentFactory covering correct adapter construction, unrecognised agent_type rejection, and ClaudeCodeNotInstalledError propagation, so that the dispatch gate is independently verified.",
          "acceptance_criteria": [
            "Given tests/test_agent_factory.py exists, when AgentFactory.create() is called with agent_type='claude-code' and shutil.which is patched to return a valid path, then a ClaudeCodeAgent instance is returned.",
            "Given AgentFactory.create() is called with agent_type='cursor', when the return value is type-checked, then isinstance(result, CursorAgent) is True.",
            "Given AgentFactory.create() is called with agent_type='gemini' (unrecognised), when the exception is caught, then ValueError is raised with a message listing 'cursor' and 'claude-code' as valid options.",
            "Given shutil.which is patched to return None and agent_type='claude-code', when AgentFactory.create() is called, then ClaudeCodeNotInstalledError propagates out of the factory without being swallowed."
          ],
          "size": "S",
          "blocked_by": ["S1.3", "S2.1"],
          "sprint": 3
        },
        {
          "id": "S4.4",
          "title": "As a Maestro maintainer, I want CI configured with a GitHub Actions workflow that runs the full test suite on ubuntu-22.04 and macos-13 across Python 3.10, 3.11, and 3.12, with flake8 and mypy --strict gates, so that NFR-01, NFR-05, and NFR-06 are enforced automatically on every push.",
          "acceptance_criteria": [
            "Given .github/workflows/ci.yml is committed, when a push is made to feature/claude-code-support, then the workflow triggers and runs pytest on the matrix of [ubuntu-22.04, macos-13] × [3.10, 3.11, 3.12].",
            "Given the CI workflow runs, when the lint step executes, then flake8 agents/ config/ utils/ passes with zero errors and mypy agents/ config/ utils/ --strict passes with zero type errors.",
            "Given the CI workflow runs, when the regression gate step executes, then pytest tests/test_cursor_agent.py produces zero failures — this step is explicitly labelled 'Cursor Regression Gate' in the workflow.",
            "Given no live claude CLI or ANTHROPIC_API_KEY is present in CI, when all test steps complete, then the full suite passes because all subprocess.run calls are mocked — no test requires a real CLI invocation."
          ],
          "size": "M",
          "blocked_by": ["S4.2"],
          "sprint": 4
        },
        {
          "id": "S4.5",
          "title": "As a new Maestro user, I want the README to contain a Claude Code setup section documenting prerequisites, ANTHROPIC_API_KEY configuration, and a working end-to-end example, so that I can go from a fresh clone to my first successful task in 15 minutes or less.",
          "acceptance_criteria": [
            "Given the README Claude Code section is read, when prerequisites are listed, then Node.js ≥ 18, npm, and the claude CLI install command (npm install -g @anthropic-ai/claude-code) are all present.",
            "Given the README is followed, when the ANTHROPIC_API_KEY section is read, then a .env example snippet shows ANTHROPIC_API_KEY=sk-ant-... and a note clarifies the key is never stored in config.yaml.",
            "Given the README end-to-end example is followed, when a developer with no prior Maestro knowledge runs the sample command on a clean machine with claude CLI installed, then a successful task result is produced without any additional configuration steps.",
            "Given the README contributing guide section is present, when it is read, then it explains that adding a new provider requires: (1) creating an adapter file in agents/, (2) implementing BaseCodeAgent.execute(), (3) registering the new agent_type in AgentFactory — and explicitly states that maestro.py must not be modified."
          ],
          "size": "M",
          "blocked_by": ["S3.2", "S3.4"],
          "sprint": 4
        }
      ]
    }
  ]
}
```