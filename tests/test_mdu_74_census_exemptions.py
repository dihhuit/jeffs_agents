#!/usr/bin/env python3
"""MDU-74 tests: dated model exemptions for the paid census + registry checks.

The base repo ships the *mechanism* with zero entries. ``validate.py`` loads an
optional ``<build_dir>/model-exemptions.json``; each entry must carry exactly
``{model, date, reason}`` with non-empty string values and must match an
agent's model string EXACTLY (full-string equality, no globs, no case
folding). An absent file leaves validation output unchanged; a malformed or
stale file drops every exemption (fail closed).

Pins assert error TEXT, not just truthiness: an empty-assertion test would pass
even if the census stopped naming the offending agent.
"""

from __future__ import annotations

import json
from pathlib import Path

import model_registry
import validate

ERGO = "bedrock-runtime/us.amazon.ergo-1.0"
EXEMPTIONS = "model-exemptions.json"


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _build(
    tmp_path: Path, models: dict[str, str], *, default_agent: str | None = None
) -> Path:
    build = tmp_path / "build"
    build.mkdir()
    config = {
        "default_agent": default_agent if default_agent is not None else next(iter(models), None),
        "agents": {name: {"model": model} for name, model in models.items()},
    }
    (build / "opencode.json").write_text(json.dumps(config), encoding="utf-8")
    return build


def _entry(
    model: str = ERGO, date: str = "2026-12-10", reason: str = "MDU-74 test entry"
) -> dict:
    return {"model": model, "date": date, "reason": reason}


def _write_exemptions(build: Path, payload: object) -> Path:
    path = build / EXEMPTIONS
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def _snapshot(tmp_path: Path, *models: str) -> Path:
    path = tmp_path / "model-registry.txt"
    path.write_text("\n".join(models) + "\n", encoding="utf-8")
    return path


def _census_errors(build: Path) -> list[str]:
    return validate.validate_paid_census(build)


# ---------------------------------------------------------------------------
# (a) absent exemptions file — behaviour is unchanged / fail-closed
# ---------------------------------------------------------------------------

def test_absent_exemptions_file_loads_as_empty(tmp_path: Path) -> None:
    build = _build(tmp_path, {"ergo-orchestrator": ERGO})
    assert validate.load_model_exemptions(build) == (set(), [])
    assert not (build / EXEMPTIONS).exists()


def test_absent_exemptions_file_census_still_errors_on_bedrock_model(
    tmp_path: Path,
) -> None:
    build = _build(tmp_path, {"ergo-orchestrator": ERGO})
    errors = _census_errors(build)
    assert errors == [
        f"agent 'ergo-orchestrator' uses non-paid model '{ERGO}' (paid-only census)"
    ]


def test_absent_exemptions_file_registry_check_still_errors(tmp_path: Path) -> None:
    build = _build(tmp_path, {"ergo-orchestrator": ERGO})
    snapshot = _snapshot(tmp_path, "opencode-go/glm-5.3")
    errors = validate.validate_model_refs(build, snapshot)
    assert errors == [f"agent 'ergo-orchestrator' references unknown model '{ERGO}'"]


# ---------------------------------------------------------------------------
# (b) a well-formed exact-matching entry exempts both checks
# ---------------------------------------------------------------------------

def test_exact_entry_exempts_the_paid_census(tmp_path: Path) -> None:
    build = _build(tmp_path, {"ergo-orchestrator": ERGO})
    _write_exemptions(build, [_entry()])
    assert validate.load_model_exemptions(build) == ({ERGO}, [])
    assert _census_errors(build) == []


def test_exact_entry_exempts_the_unknown_model_error(tmp_path: Path) -> None:
    build = _build(tmp_path, {"ergo-orchestrator": ERGO})
    _write_exemptions(build, [_entry()])
    snapshot = _snapshot(tmp_path, "opencode-go/glm-5.3")
    assert validate.validate_model_refs(build, snapshot) == []


def test_non_exempted_unknown_model_still_errors_alongside_exempted_one(
    tmp_path: Path,
) -> None:
    build = _build(
        tmp_path,
        {"ergo-orchestrator": ERGO, "ghost": "bedrock-runtime/other-model"},
    )
    _write_exemptions(build, [_entry()])
    snapshot = _snapshot(tmp_path, "opencode-go/glm-5.3")
    errors = validate.validate_model_refs(build, snapshot)
    assert errors == [
        "agent 'ghost' references unknown model 'bedrock-runtime/other-model'"
    ]
    # And the census still flags the non-exempted non-paid row.
    assert _census_errors(build) == [
        "agent 'ghost' uses non-paid model 'bedrock-runtime/other-model' "
        "(paid-only census)"
    ]


def test_wrapper_shape_is_accepted(tmp_path: Path) -> None:
    build = _build(tmp_path, {"ergo-orchestrator": ERGO})
    _write_exemptions(build, {"exemptions": [_entry()]})
    assert validate.load_model_exemptions(build) == ({ERGO}, [])
    assert _census_errors(build) == []


# ---------------------------------------------------------------------------
# (c) exact full-string matching only
# ---------------------------------------------------------------------------

def test_wrong_model_entry_does_not_exempt(tmp_path: Path) -> None:
    build = _build(tmp_path, {"ergo-orchestrator": ERGO})
    _write_exemptions(build, [_entry(model=ERGO + "-other")])
    exempt, errors = validate.load_model_exemptions(build)
    assert exempt == set()
    assert errors == [
        f"{EXEMPTIONS}: entry for model '{ERGO}-other' matches no agent model "
        "(stale exemption)"
    ]
    assert any(f"uses non-paid model '{ERGO}'" in err for err in _census_errors(build))


def test_case_mismatched_entry_does_not_exempt(tmp_path: Path) -> None:
    build = _build(tmp_path, {"ergo-orchestrator": ERGO})
    _write_exemptions(build, [_entry(model=ERGO.upper())])
    exempt, errors = validate.load_model_exemptions(build)
    assert exempt == set()
    assert len(errors) == 1 and "matches no agent model" in errors[0]
    assert any(f"uses non-paid model '{ERGO}'" in err for err in _census_errors(build))


def test_glob_or_superset_entry_does_not_exempt(tmp_path: Path) -> None:
    build = _build(tmp_path, {"ergo-orchestrator": ERGO})
    _write_exemptions(build, [_entry(model="bedrock-runtime/*")])
    exempt, errors = validate.load_model_exemptions(build)
    assert exempt == set()
    assert len(errors) == 1 and "matches no agent model" in errors[0]
    assert any(f"uses non-paid model '{ERGO}'" in err for err in _census_errors(build))


# ---------------------------------------------------------------------------
# (d) malformed files fail closed
# ---------------------------------------------------------------------------

def test_bad_json_fails_closed(tmp_path: Path) -> None:
    build = _build(tmp_path, {"ergo-orchestrator": ERGO})
    (build / EXEMPTIONS).write_text("{not json", encoding="utf-8")
    exempt, errors = validate.load_model_exemptions(build)
    assert exempt == set()
    assert len(errors) == 1
    assert errors[0].startswith(f"{EXEMPTIONS}: invalid JSON:")
    assert any("non-paid model" in err for err in _census_errors(build))


def test_top_level_object_without_wrapper_fails_closed(tmp_path: Path) -> None:
    build = _build(tmp_path, {"ergo-orchestrator": ERGO})
    _write_exemptions(build, _entry())
    exempt, errors = validate.load_model_exemptions(build)
    assert exempt == set()
    assert errors == [f"{EXEMPTIONS}: top level must be a JSON array of entries"]
    assert any("non-paid model" in err for err in _census_errors(build))


def test_non_object_entry_fails_closed(tmp_path: Path) -> None:
    build = _build(tmp_path, {"ergo-orchestrator": ERGO})
    _write_exemptions(build, ["not-an-object"])
    exempt, errors = validate.load_model_exemptions(build)
    assert exempt == set()
    assert errors == [f"{EXEMPTIONS}: entry 0 is not an object"]


def test_missing_key_fails_closed(tmp_path: Path) -> None:
    build = _build(tmp_path, {"ergo-orchestrator": ERGO})
    only_model = {"model": ERGO}
    _write_exemptions(build, [only_model])
    exempt, errors = validate.load_model_exemptions(build)
    assert exempt == set()
    assert len(errors) == 1
    assert errors[0].startswith(f"{EXEMPTIONS}: entry 0 must have exactly the keys")
    assert "found ['model']" in errors[0]


def test_extra_key_fails_closed(tmp_path: Path) -> None:
    build = _build(tmp_path, {"ergo-orchestrator": ERGO})
    _write_exemptions(build, [{**_entry(), "until": "2027-01-01"}])
    exempt, errors = validate.load_model_exemptions(build)
    assert exempt == set()
    assert len(errors) == 1 and "found ['date', 'model', 'reason', 'until']" in errors[0]


def test_empty_string_value_fails_closed(tmp_path: Path) -> None:
    build = _build(tmp_path, {"ergo-orchestrator": ERGO})
    _write_exemptions(build, [_entry(reason="   ")])
    exempt, errors = validate.load_model_exemptions(build)
    assert exempt == set()
    assert errors == [
        f"{EXEMPTIONS}: entry 0 'reason' must be a non-empty string"
    ]


def test_non_string_value_fails_closed(tmp_path: Path) -> None:
    build = _build(tmp_path, {"ergo-orchestrator": ERGO})
    _write_exemptions(build, [_entry(date=20261210)])  # type: ignore[arg-type]
    exempt, errors = validate.load_model_exemptions(build)
    assert exempt == set()
    assert errors == [
        f"{EXEMPTIONS}: entry 0 'date' must be a non-empty string"
    ]


def test_non_iso_date_fails_closed(tmp_path: Path) -> None:
    build = _build(tmp_path, {"ergo-orchestrator": ERGO})
    _write_exemptions(build, [_entry(date="soon")])
    exempt, errors = validate.load_model_exemptions(build)
    assert exempt == set()
    assert errors == [
        f"{EXEMPTIONS}: entry 0 'date' must be YYYY-MM-DD, found 'soon'"
    ]
    assert any(f"uses non-paid model '{ERGO}'" in err for err in _census_errors(build))


# ---------------------------------------------------------------------------
# (e) stale entry drops every exemption
# ---------------------------------------------------------------------------

def test_stale_entry_errors_and_drops_all_exemptions(tmp_path: Path) -> None:
    build = _build(tmp_path, {"ergo-orchestrator": ERGO})
    _write_exemptions(build, [_entry(), _entry(model="opencode-go/retired-model")])
    exempt, errors = validate.load_model_exemptions(build)
    assert exempt == set()
    assert errors == [
        f"{EXEMPTIONS}: entry for model 'opencode-go/retired-model' matches no "
        "agent model (stale exemption)"
    ]
    # The valid entry is discarded too, so the census re-reds.
    assert any(f"uses non-paid model '{ERGO}'" in err for err in _census_errors(build))


# ---------------------------------------------------------------------------
# (f) grok-xAI rule and free-token scan are immune to exemptions
# ---------------------------------------------------------------------------

def test_grok_xai_rule_unaffected_by_exemptions_file(tmp_path: Path) -> None:
    build = _build(
        tmp_path,
        {
            "ergo-orchestrator": ERGO,
            "grok-architect": "opencode-go/glm-5.3",
        },
    )
    _write_exemptions(build, [_entry()])
    config = json.loads((build / "opencode.json").read_text(encoding="utf-8"))
    errors = model_registry.grok_xai_errors(config["agents"], label="opencode.json")
    assert errors == [
        "opencode.json grok-named agent 'grok-architect' uses model "
        "'opencode-go/glm-5.3', which does not start with 'xai/'"
    ]


def test_free_model_tokens_unaffected_by_exemptions_file(tmp_path: Path) -> None:
    build = _build(tmp_path, {"ergo-orchestrator": ERGO, "ghost-free": "opencode-go/glm-5.3"})
    _write_exemptions(build, [_entry()])
    errors = _census_errors(build)
    # The raw-text scan still names the free token despite the exemption.
    assert any("free-model token 'ghost-free'" in err for err in errors), errors


# ---------------------------------------------------------------------------
# (g) exemptions never weaken default_agent or the census shape
# ---------------------------------------------------------------------------

def test_exemptions_do_not_weaken_default_agent_check(tmp_path: Path) -> None:
    build = _build(tmp_path, {"ergo-orchestrator": ERGO}, default_agent="ghost")
    _write_exemptions(build, [_entry()])
    errors = _census_errors(build)
    assert errors == [
        "default_agent 'ghost' is not a declared agent (paid-only census)"
    ]


def test_exemptions_do_not_cover_a_missing_default_agent(tmp_path: Path) -> None:
    build = _build(tmp_path, {"ergo-orchestrator": ERGO})
    config = json.loads((build / "opencode.json").read_text(encoding="utf-8"))
    config.pop("default_agent")
    (build / "opencode.json").write_text(json.dumps(config), encoding="utf-8")
    _write_exemptions(build, [_entry()])
    assert _census_errors(build) == [
        "opencode.json has no default_agent (paid-only census)"
    ]


def test_exemptions_do_not_disable_the_agents_object_requirement(tmp_path: Path) -> None:
    build = tmp_path / "build"
    build.mkdir()
    (build / "opencode.json").write_text(
        json.dumps({"default_agent": "ergo-orchestrator"}), encoding="utf-8"
    )
    _write_exemptions(build, [_entry()])
    # With no agent rows the entry is stale: it drops the exemption and the
    # census still refuses the empty agents shape.
    exempt, load_errors = validate.load_model_exemptions(build)
    assert exempt == set()
    assert load_errors == [
        f"{EXEMPTIONS}: entry for model '{ERGO}' matches no agent model "
        "(stale exemption)"
    ]
    assert validate.validate_paid_census(build) == [
        *load_errors,
        "opencode.json has no agents object (paid-only census)",
    ]
