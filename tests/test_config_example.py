"""Verify that config.yaml.example is valid and loads without errors."""

from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
CONFIG_EXAMPLE = REPO_ROOT / "config.yaml.example"


class TestConfigYamlExample:
    """config.yaml.example must be syntactically valid YAML and loadable by
    the workflow config parser as a ServiceConfig with backend: claude_code."""

    def test_example_file_exists(self) -> None:
        assert CONFIG_EXAMPLE.exists(), "config.yaml.example must be committed"

    def test_valid_yaml(self) -> None:
        import yaml

        data = yaml.safe_load(CONFIG_EXAMPLE.read_text(encoding="utf-8"))
        assert isinstance(data, dict), "Top-level must be a YAML mapping"

    def test_loads_as_service_config(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Wrap the example YAML in WORKFLOW.md front-matter and load it."""
        monkeypatch.setenv("LINEAR_API_KEY", "lin_test")
        monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
        monkeypatch.setenv("GITHUB_TOKEN", "ghp_test")
        monkeypatch.setenv("GITHUB_OWNER", "test-org")
        monkeypatch.setenv("GITHUB_REPO", "test-repo")
        monkeypatch.setenv("MAESTRO_WORKSPACE_ROOT", str(tmp_path / "workspaces"))
        monkeypatch.setenv("CURSOR_API_KEY", "crsr_test")

        yaml_body = CONFIG_EXAMPLE.read_text(encoding="utf-8")
        workflow_md = tmp_path / "WORKFLOW.md"
        workflow_md.write_text(f"---\n{yaml_body}\n---\nPrompt template\n", encoding="utf-8")

        from maestro.workflow.config import ServiceConfig
        from maestro.workflow.loader import load_workflow

        wd = load_workflow(workflow_md)
        config = ServiceConfig.from_workflow(wd)

        assert config.backend == "claude_code"
        assert config.claude_code is not None
        assert config.claude_code.api_key == "sk-ant-test"
        assert config.claude_code.command == "claude"
        assert config.claude_code.stall_timeout_ms == 300_000
        assert config.claude_code.turn_timeout_ms == 3_600_000
        assert len(config.claude_code.allowed_tools) == 10

    def test_claude_code_block_documents_all_fields(self) -> None:
        """Every field in ClaudeCodeConfig must appear in the example file."""
        import yaml

        from maestro.workflow.config import ClaudeCodeConfig

        data = yaml.safe_load(CONFIG_EXAMPLE.read_text(encoding="utf-8"))
        cc_block = data.get("claude_code", {})

        # Get all fields from the dataclass (exclude internal attrs)
        expected_fields = {f.name for f in ClaudeCodeConfig.__dataclass_fields__.values()}
        example_keys = set(cc_block.keys())

        missing = expected_fields - example_keys
        assert not missing, f"config.yaml.example claude_code: block is missing fields: {missing}"

    def test_backend_comment_mentions_both_values(self) -> None:
        """The example file must document both valid backend values."""
        text = CONFIG_EXAMPLE.read_text(encoding="utf-8")
        assert "cursor" in text
        assert "claude_code" in text

    def test_env_example_has_anthropic_key(self) -> None:
        """The .env.example must document ANTHROPIC_API_KEY with the sk-ant- prefix."""
        env_example = REPO_ROOT / ".env.example"
        assert env_example.exists()
        text = env_example.read_text(encoding="utf-8")
        assert "ANTHROPIC_API_KEY=sk-ant-" in text
        # Must have a comment indicating when it is required
        lines = text.splitlines()
        for i, line in enumerate(lines):
            if "ANTHROPIC_API_KEY=" in line:
                # The comment should be on the preceding line
                assert i > 0, "ANTHROPIC_API_KEY should have a comment above it"
                comment = lines[i - 1]
                assert "claude_code" in comment or "claude-code" in comment, (
                    "Comment must indicate the key is required for claude_code backend"
                )
                break
        else:
            pytest.fail("ANTHROPIC_API_KEY not found in .env.example")
