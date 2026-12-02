"""--tier expansion: per-provider models from config, mixable per provider."""

from __future__ import annotations

import json

import pytest
from typer.testing import CliRunner

from llm_council.cli.main import _resolve_tiers, app

CONFIG = {
    "tiers": {
        "complex": {"claude": "claude-opus-5-5", "antigravity-cli": "gemini-4-neon-high"},
        "general": {"claude": "claude-sonnet-5-5", "antigravity-cli": "gemini-4-hydrogen-medium"},
    }
}


def test_whole_tier():
    assert _resolve_tiers("complex", CONFIG) == (
        ["claude", "antigravity-cli"],
        ["claude-opus-5-5", "gemini-4-neon-high"],
        {},
    )


def test_mix_per_provider():
    assert _resolve_tiers("claude=complex,antigravity-cli=general", CONFIG) == (
        ["claude", "antigravity-cli"],
        ["claude-opus-5-5", "gemini-4-hydrogen-medium"],
        {},
    )


@pytest.mark.parametrize(
    ("spec", "config", "message"),
    [
        ("complex,general", CONFIG, "selected twice"),
        ("nope", CONFIG, "Unknown tier 'nope'"),
        ("codex=complex", CONFIG, "no model for provider 'codex'"),
        ("complex", {}, "'tiers:' section"),
        ("complex", {"tiers": {"complex": {"claude": ""}}}, "model ID strings"),
    ],
)
def test_rejections(spec, config, message):
    with pytest.raises(ValueError, match=message):
        _resolve_tiers(spec, config)


def test_cli_dry_run_uses_tier(tmp_path, monkeypatch):
    config = tmp_path / "config.yaml"
    config.write_text(
        "tiers:\n  complex:\n    claude: claude-opus-5-5\n    antigravity-cli: gemini-4-neon-high\n",
        encoding="utf-8",
    )
    monkeypatch.setattr("llm_council.cli.main._get_config_file", lambda: config)
    runner = CliRunner()
    result = runner.invoke(
        app,
        ["run", "drafter", "task", "--mode", "arch", "--tier", "complex", "--dry-run", "--json"],
    )
    assert result.exit_code == 0, result.output
    plan = json.loads(result.stdout)
    assert plan["providers"] == ["claude", "antigravity-cli"]
    assert plan["models"] == ["claude-opus-5-5", "gemini-4-neon-high"]
    clash = runner.invoke(app, ["run", "drafter", "task", "--tier", "complex", "-p", "claude"])
    assert clash.exit_code != 0


@pytest.fixture
def council(tmp_path, monkeypatch):
    config = tmp_path / "config.yaml"
    config.write_text(
        "providers:\n- name: openrouter\n  api_key: ${OPENROUTER_API_KEY}\n", encoding="utf-8"
    )
    monkeypatch.setenv("OPENROUTER_API_KEY", "must-not-reach-disk")
    monkeypatch.setattr("llm_council.cli.main._get_config_file", lambda: config)

    def invoke(*args):
        return CliRunner().invoke(app, list(args))

    invoke.config = config
    return invoke


def test_add_edit_default_and_remove(council):
    assert council("tier", "set", "big", "claude", "-m", "claude-opus-5-5").exit_code == 0
    assert council("tier", "set", "big", "agy", "-m", "gemini-4-neon", "-e", "low").exit_code == 0
    assert council("tier", "set", "big", "claude", "--effort", "xhigh").exit_code == 0
    assert council("tier", "default", "big").exit_code == 0
    listing = json.loads(council("tier", "list", "--json").stdout)
    assert listing == {
        "default": "big",
        "tiers": {
            "big": [
                {"provider": "claude", "model": "claude-opus-5-5", "effort": "xhigh"},
                {"provider": "antigravity-cli", "model": "gemini-4-neon", "effort": "low"},
            ]
        },
    }
    plan = json.loads(council("run", "drafter", "task", "--dry-run", "--json").stdout)
    assert plan["providers"] == ["claude", "antigravity-cli"]
    assert plan["reasoning_efforts"] == {"claude": "xhigh", "antigravity-cli": "low"}
    assert council("tier", "set", "big", "claude", "-e", "auto").exit_code == 0
    assert council("tier", "remove", "big", "antigravity-cli").exit_code == 0
    assert council("tier", "remove", "big").exit_code != 0  # still the default
    text = council.config.read_text(encoding="utf-8")
    assert "${OPENROUTER_API_KEY}" in text and "must-not-reach-disk" not in text
    assert council("config", "--set", "defaults.timeout", "200").exit_code == 0
    assert "must-not-reach-disk" not in council.config.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "args",
    [
        ("set", "x", "nope", "-m", "m"),
        ("set", "x", "claude", "-e", "high"),
        ("set", "x", "claude"),
        ("set", "x", "claude", "-m", "m", "-e", "extreme"),
        ("set", "x", "openrouter", "-m", "m", "-e", "high"),
        ("set", "x", "agy", "-m", "gemini-4-neon-low", "-e", "high"),
        ("set", "a=b", "claude", "-m", "m"),
        ("remove", "x"),
        ("default", "x"),
    ],
)
def test_bad_edits_leave_the_config_untouched(council, args):
    before = council.config.read_bytes()
    assert council("tier", *args).exit_code != 0
    assert council.config.read_bytes() == before


def test_broken_config_is_never_overwritten(council):
    council.config.write_text("tiers: [oops", encoding="utf-8")
    assert council("tier", "set", "x", "claude", "-m", "m").exit_code != 0
    assert council.config.read_text(encoding="utf-8") == "tiers: [oops"


@pytest.mark.parametrize("identity", ["claude", "codex"])
def test_user_effort_reaches_native_cli_but_policy_effort_does_not(identity):
    from llm_council.providers.base import GenerateRequest, ReasoningConfig
    from llm_council.providers.compiler import compile_request_for_provider

    def compiled(**kwargs):
        reasoning = ReasoningConfig(enabled=True, effort="medium", **kwargs)
        request = GenerateRequest(prompt="x", model="some-model", reasoning=reasoning)
        return compile_request_for_provider(identity, request).request.reasoning

    assert compiled() is None
    assert compiled(user_selected=True).effort == "medium"


def test_member_effort_is_per_provider_and_yields_to_a_run_profile():
    from llm_council.engine.orchestrator import Orchestrator, OrchestratorConfig

    efforts = {"claude": "max"}
    engine = Orchestrator(["claude", "codex"], OrchestratorConfig(reasoning_efforts=efforts))
    assert engine._reasoning_for("claude").effort == "max"
    assert engine._reasoning_for("codex") is None
    engine = Orchestrator(
        ["claude"], OrchestratorConfig(reasoning_efforts=efforts, reasoning_profile="light")
    )
    assert engine._reasoning_for("claude") is None
