"""Tests for the BaseAgent abstract interface, shared types, and import boundaries."""

from __future__ import annotations

import ast
import inspect
import threading
from pathlib import Path

import pytest

from maestro.agent.base import (
    AgentAuthError,
    AgentError,
    AgentExecutionError,
    AgentInputRequiredError,
    AgentTimeoutError,
    BackendCapabilities,
    BackendMessage,
    BaseAgent,
    CodingTask,
    TurnResult,
)


# ---------------------------------------------------------------------------
# BaseAgent ABC contract
# ---------------------------------------------------------------------------

class TestBaseAgentContract:
    """Verify the abstract interface defines the required methods."""

    def test_cannot_instantiate_directly(self):
        with pytest.raises(TypeError):
            BaseAgent()  # type: ignore[abstract]

    def test_execute_task_is_abstract(self):
        assert getattr(BaseAgent.execute_task, "__isabstractmethod__", False)

    def test_health_check_is_abstract(self):
        assert getattr(BaseAgent.health_check, "__isabstractmethod__", False)

    def test_capabilities_is_abstract_property(self):
        # capabilities is defined via @property + @abc.abstractmethod
        assert isinstance(
            inspect.getattr_static(BaseAgent, "capabilities"), property
        )
        prop = inspect.getattr_static(BaseAgent, "capabilities")
        assert getattr(prop.fget, "__isabstractmethod__", False)

    def test_concrete_subclass_must_implement_all(self):
        """A subclass missing any abstract method cannot be instantiated."""

        class Partial(BaseAgent):
            def execute_task(self, task, *, on_message=None, cancel_event=None):
                ...

            def health_check(self):
                return True

            # capabilities intentionally missing

        with pytest.raises(TypeError):
            Partial()  # type: ignore[abstract]

    def test_complete_subclass_can_be_instantiated(self):
        """A fully implementing subclass is instantiable."""

        class Complete(BaseAgent):
            def execute_task(self, task, *, on_message=None, cancel_event=None):
                return TurnResult(
                    session_id="s1", duration_ms=100,
                    success=True, output_text="done",
                )

            def health_check(self):
                return True

            @property
            def capabilities(self):
                return BackendCapabilities()

        agent = Complete()
        assert agent.health_check() is True
        assert agent.capabilities.streaming is False

        result = agent.execute_task(
            CodingTask(workspace=Path("/tmp"), prompt="test"),
        )
        assert result.success is True

    def test_execute_task_signature(self):
        """execute_task accepts task, on_message, and cancel_event."""
        sig = inspect.signature(BaseAgent.execute_task)
        params = list(sig.parameters.keys())
        assert "self" in params
        assert "task" in params
        assert "on_message" in params
        assert "cancel_event" in params


# ---------------------------------------------------------------------------
# Shared value types
# ---------------------------------------------------------------------------

class TestCodingTask:
    def test_required_fields(self):
        task = CodingTask(workspace=Path("/ws"), prompt="fix bug")
        assert task.workspace == Path("/ws")
        assert task.prompt == "fix bug"
        assert task.resume_session_id is None
        assert task.model_override is None

    def test_optional_fields(self):
        task = CodingTask(
            workspace=Path("/ws"), prompt="fix",
            resume_session_id="s1", model_override="opus",
        )
        assert task.resume_session_id == "s1"
        assert task.model_override == "opus"

    def test_is_frozen(self):
        task = CodingTask(workspace=Path("/ws"), prompt="p")
        with pytest.raises(AttributeError):
            task.prompt = "other"  # type: ignore[misc]


class TestBackendMessage:
    def test_defaults(self):
        msg = BackendMessage(kind="text")
        assert msg.content == ""
        assert msg.tool_name == ""
        assert msg.session_id == ""

    def test_all_fields(self):
        msg = BackendMessage(
            kind="tool_use", content="running",
            tool_name="Bash", tool_path="/bin/ls", session_id="s",
        )
        assert msg.kind == "tool_use"
        assert msg.tool_name == "Bash"


class TestBackendCapabilities:
    def test_defaults_are_false(self):
        caps = BackendCapabilities()
        assert caps.streaming is False
        assert caps.multi_turn is False
        assert caps.tool_use is False
        assert caps.model_override is False
        assert caps.budget_control is False
        assert caps.supported_models == ()

    def test_custom_values(self):
        caps = BackendCapabilities(
            streaming=True, multi_turn=True,
            supported_models=("opus", "sonnet"),
        )
        assert caps.streaming is True
        assert "opus" in caps.supported_models


class TestTurnResult:
    def test_success(self):
        r = TurnResult(session_id="s", duration_ms=500, success=True, output_text="ok")
        assert r.success
        assert r.error is None

    def test_failure(self):
        r = TurnResult(
            session_id="s", duration_ms=100,
            success=False, output_text="", error="stall_timeout",
        )
        assert not r.success
        assert r.error == "stall_timeout"


# ---------------------------------------------------------------------------
# Error hierarchy
# ---------------------------------------------------------------------------

class TestAgentErrorHierarchy:
    def test_all_errors_inherit_from_agent_error(self):
        for cls in (AgentTimeoutError, AgentAuthError,
                    AgentInputRequiredError, AgentExecutionError):
            assert issubclass(cls, AgentError)

    def test_agent_error_inherits_from_exception(self):
        assert issubclass(AgentError, Exception)

    def test_can_catch_subclass_as_agent_error(self):
        with pytest.raises(AgentError):
            raise AgentTimeoutError("stalled")

    def test_error_message(self):
        err = AgentAuthError("bad token")
        assert str(err) == "bad token"


# ---------------------------------------------------------------------------
# stdlib-only imports (AC3)
# ---------------------------------------------------------------------------

class TestStdlibOnlyImports:
    """Verify that agents/base.py imports only from the standard library."""

    # Modules that are part of stdlib (the ones base.py actually uses)
    _STDLIB_MODULES = frozenset({
        "__future__", "abc", "threading", "dataclasses", "pathlib", "typing",
    })

    def test_base_py_imports_only_stdlib(self):
        base_path = Path(__file__).resolve().parent.parent / "src" / "maestro" / "agent" / "base.py"
        source = base_path.read_text()
        tree = ast.parse(source)

        imported_modules: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported_modules.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imported_modules.add(node.module.split(".")[0])

        non_stdlib = imported_modules - self._STDLIB_MODULES
        assert non_stdlib == set(), (
            f"agents/base.py must import only stdlib, but found: {non_stdlib}"
        )


# ---------------------------------------------------------------------------
# Import boundary enforcement (AC2)
# ---------------------------------------------------------------------------

class TestImportBoundary:
    """Verify no module outside agents/ directly imports a concrete adapter class.

    Concrete adapters (HeadlessRunner, ClaudeCodeRunner) should only be
    imported within the agents/ package itself or via lazy/conditional
    imports inside backend-selection logic (e.g. Worker.__init__).
    """

    # Concrete adapter classes that should not be imported at module level
    # from outside agents/
    _CONCRETE_CLASSES = {"HeadlessRunner", "ClaudeCodeRunner"}

    # Files inside agents/ are allowed to cross-import
    _AGENTS_PACKAGE = "src/maestro/agent"

    def _collect_module_level_imports(self, filepath: Path) -> list[tuple[str, str]]:
        """Return (module, name) pairs for top-level imports of concrete adapters."""
        source = filepath.read_text()
        tree = ast.parse(source)
        violations: list[tuple[str, str]] = []

        for node in ast.iter_child_nodes(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                if "maestro.agent" in node.module:
                    for alias in node.names:
                        if alias.name in self._CONCRETE_CLASSES:
                            violations.append((node.module, alias.name))
        return violations

    def test_no_module_level_concrete_imports_outside_agents(self):
        src_root = Path(__file__).resolve().parent.parent / "src" / "maestro"
        violations: list[str] = []

        for py_file in src_root.rglob("*.py"):
            # Skip files inside the agents package itself
            rel = str(py_file.relative_to(src_root))
            if rel.startswith("agent"):
                continue

            for module, name in self._collect_module_level_imports(py_file):
                violations.append(f"{rel}: imports {name} from {module}")

        assert violations == [], (
            "Modules outside agents/ must not import concrete adapter classes "
            "at module level. Use lazy imports or the BaseAgent interface.\n"
            + "\n".join(f"  - {v}" for v in violations)
        )
