#!/usr/bin/env python3
"""MDU-75 pins: dead model ids swept from every live prompt surface.

``glm-5.2`` and ``kimi-k2.7-code`` died upstream on 2026-12-02 (configs were
retargeted by MDU-73 to ``glm-5.3`` and ``mimo-v2.6-pro``). MDU-75 sweeps the
live prompt surfaces and pins the result:

* the absence walk fails on any remaining live hit and prints file:line — it
  never asserts a bare file count, so a future file that names a dead id is red
  on arrival;
* ``docs/fallback-ladder.md`` may name dead ids, but only inside its dead-list
  region;
* role lines, SKILL rows, the ladder list and the dispatch example are pinned by
  their exact new text;
* ``opencode.json`` and the prompt role table cannot drift apart again.

Exclusions below mirror the MDU-75 design §4 census, each with its reason.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]

PROMPT = REPO_ROOT / "prompts" / "orchestrator.md"
GROK_ORCHESTRATOR = REPO_ROOT / "grok" / "agents" / "orchestrator.md"
SKILL = REPO_ROOT / "skills" / "mdu-lifecycle" / "SKILL.md"
DOC = REPO_ROOT / "docs" / "fallback-ladder.md"
OPENCODE_JSON = REPO_ROOT / "opencode.json"
BUILD_DIR = REPO_ROOT / "build"

#: Dead upstream 2026-12-02; never a live rotation target or dispatch example.
DEAD_IDS = ("glm-5.2", "kimi-k2.7-code")

#: §3.1 — the exact rotation sentence, byte-identical across the mirrors.
LADDER_SENTENCE = (
    "rotation list: deepseek-v4.1-flash, glm-5.3, glm-5.3-flash, "
    "mimo-v2.6-flash, mimo-v2.6-pro."
)

#: §3.2 — the dispatch-truth clause example.
DISPATCH_EXAMPLE = (
    "(bare `architect` is `opencode-go/glm-5.3` in the OpenCode harness and "
    "grok-4.7-family in the Grok harness)"
)

#: §3.3 role lines (labels unchanged, ids swept) — the live prompt table.
ROLE_LINES = {
    "just-code-mid": (
        "- `just-code-mid` — complex feature implementation needing deeper "
        "reasoning (Go mid, mimo-v2.6-pro)"
    ),
    "just-code-pro": (
        "- `just-code-pro` — architecture-sensitive code, refactoring, "
        "performance-critical (Go premium, glm-5.3)"
    ),
    "test-agent-pro": (
        "- `test-agent-pro` — security tests, deep coverage analysis "
        "(Go premium, mimo-v2.6-pro)"
    ),
    "code-reviewer-pro": (
        "- `code-reviewer-pro` — deep security audit, architecture review "
        "(Go premium, glm-5.3)"
    ),
    "architect": (
        "- `architect` — design docs, API specs, component design "
        "(Go premium, glm-5.3)"
    ),
    "architect-premium": (
        "- `architect-premium` — complex system architecture, ADRs, "
        "trade-off analysis (Go top-tier, glm-5.3)"
    ),
    "devops-pro": (
        "- `devops-pro` — complex multi-service deploys, IaC, cloud "
        "architecture (Go premium, glm-5.3)"
    ),
    "qa-pro": (
        "- `qa-pro` — thorough regression, edge case validation "
        "(Go premium, mimo-v2.6-pro)"
    ),
    "ui-ux-designer-pro": (
        "- `ui-ux-designer-pro` — polished production UI with design systems "
        "(Go premium, mimo-v2.6-pro)"
    ),
}

#: §3.5 model-tier table rows, exactly as written in skills/mdu-lifecycle.
SKILL_ROWS = (
    "| Coding | just-code (deepseek-v4.1-flash) | just-code-mid (mimo-v2.6-pro) | just-code-pro (glm-5.3) |",
    "| Testing | test-agent (deepseek-v4.1-flash) | test-agent-mid (mimo-v2.6-flash) | test-agent-pro (mimo-v2.6-pro) |",
    "| Review | code-reviewer (mimo-v2.6-flash) | — | code-reviewer-pro (glm-5.3) |",
    "| Architecture | architect (glm-5.3) | — | architect-premium (glm-5.3) |",
    "| DevOps | devops (mimo-v2.6-flash) | — | devops-pro (glm-5.3) |",
    "| QA | qa (mimo-v2.6-flash) | — | qa-pro (mimo-v2.6-pro) |",
    "| UI/UX | ui-ux-designer (mimo-v2.6-flash) | — | ui-ux-designer-pro (mimo-v2.6-pro) |",
)

#: Directories excluded from the absence walk (design §4, with reasons).
EXCLUDED_DIR_PREFIXES = {
    ".git/": "VCS internals",
    "build/": "generated tree, gitignored; pinned by the dedicated build test",
    "runs/": "gitignored run artefacts (probe evidence + manifest live here)",
    ".agents/": "append-only memory; never rewrite existing entries",
    "docs/design/": "prior MDU design docs, historical (this refactor's doc names the ids)",
    "evals/results/": "gitignored eval run manifests",
    "__pycache__/": "bytecode caches",
    ".pytest_cache/": "pytest caches",
}

#: Files excluded from the absence walk (design §4, with reasons).
EXCLUDED_FILES = {
    "docs/model-registry.md": "historical MDU-32 audit + MDU-73 retarget record",
    "docs/opencode-v2.md": "MDU-32-era migration history",
    "FEATURE_BACKLOG.md": "append-only past MDU rows (only MDU-75 status flips)",
    "agent-improvements.md": "introspector run log, historical",
    "config/model-registry.txt": "commented dead rows are the MDU-43 convention",
    "config/model-probe-report.json": "generated probe artefact, gitignored",
    "skills/session-introspect/scripts/session_signals.py": (
        "FLAGSHIP_MODELS keeps glm-5.2 for historical run-data classification"
    ),
    "skills/session-introspect/SKILL.md": (
        "explains the MDU-73 retarget; not a live pin"
    ),
    "tests/test_mdu_40_paid_default.py": "synthetic tmp_path paid-prefix token",
    "tests/test_mdu_38_model_probe.py": "synthetic tmp_path remap/hash token",
    "tests/test_mdu_42_grok_xai.py": "synthetic non-xai token for the xai gate",
    "tests/test_mdu_41_fallback_ladder.py": "pin constants assert the ids absent",
    "tests/test_mdu_59_dispatch_truth.py": "id-agnostic clause fragments",
    "tests/test_mdu_75_dead_model_sweep.py": "self: names DEAD_IDS to assert absence",
    "docs/fallback-ladder.md": (
        "names dead ids in its dead-list region only — scoped by the doc test"
    ),
}

#: Generated copies inside build/ of the frozen-historical session-introspect
#: skill (same reason as the source rows above; everything else in build/ is
#: swept by the dedicated build test).
BUILD_EXCLUDED_FILES = {
    "build/skills/session-introspect/scripts/session_signals.py": (
        "generated copy of the frozen-historical FLAGSHIP_MODELS skill"
    ),
    "build/skills/session-introspect/SKILL.md": (
        "generated copy of the frozen-historical retarget explanation"
    ),
}

#: Generated, gitignored artefacts that are legitimately absent on a fresh
#: clone: the probe report regenerates at the deploy gate and everything under
#: build/ is regenerated by ./build.sh. Absence is therefore expected, not a
#: stale exclusion — only tracked paths must exist.
GENERATED_MAY_BE_ABSENT = frozenset(
    {"config/model-probe-report.json"}
) | frozenset(BUILD_EXCLUDED_FILES)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _dead_hits(path: Path) -> list[str]:
    """Return every ``file:line`` hit of a dead id in ``path``.

    Bytes that are not valid UTF-8 are replaced rather than skipped, so a dead
    id in a non-UTF-8 file still surfaces on the walk (the id itself is ASCII).
    """
    text = path.read_bytes().decode("utf-8", errors="replace")
    hits = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        for dead in DEAD_IDS:
            if dead in line:
                hits.append(f"{path.relative_to(REPO_ROOT)}:{lineno}: {dead}")
    return hits


#: Excluded directory prefixes that also occur nested, next to the source that
#: produced them. Every other prefix is root-only per the §4 census: matching
#: ``/runs/`` at any depth would hide a tracked ``tests/examples/runs/**``.
NESTED_EXCLUDED_DIR_PREFIXES = ("__pycache__/", ".pytest_cache/")


def _is_excluded_dir(rel: str) -> bool:
    """True when an excluded directory appears at its censused location.

    ``__pycache__/`` and ``.pytest_cache/`` occur next to the source that
    produced them, not only at the repo root, so they match at any depth and a
    root-only prefix match would let generated bytecode name a dead id on the
    walk. All other prefixes are root-only.
    """
    return any(
        rel.startswith(prefix)
        or (prefix in NESTED_EXCLUDED_DIR_PREFIXES and f"/{prefix}" in rel)
        for prefix in EXCLUDED_DIR_PREFIXES
    )


def _walked_files() -> list[Path]:
    files = []
    for path in sorted(REPO_ROOT.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(REPO_ROOT).as_posix()
        if rel in EXCLUDED_FILES:
            continue
        if _is_excluded_dir(rel):
            continue
        files.append(path)
    return files


# ---------------------------------------------------------------------------
# 1. Absence walk — the AC-2 pin (fails on any remaining live hit)
# ---------------------------------------------------------------------------

def test_no_live_surface_names_a_dead_model_id() -> None:
    hits: list[str] = []
    for path in _walked_files():
        hits.extend(_dead_hits(path))
    assert not hits, (
        "dead model id(s) still on a live surface; sweep them or document an "
        "exclusion with its reason:\n" + "\n".join(hits)
    )


def test_walk_exclusions_are_documented_and_relative() -> None:
    for rel in EXCLUDED_FILES:
        if rel in GENERATED_MAY_BE_ABSENT:
            # generated + gitignored: absent on a fresh clone by design.
            continue
        assert (REPO_ROOT / rel).exists(), f"stale exclusion path: {rel}"
    for rel in BUILD_EXCLUDED_FILES:
        # Generated by ./build.sh (gitignored): absence on a fresh clone is
        # expected; if the tree exists, the exclusion must name a real file.
        if BUILD_DIR.is_dir():
            assert (REPO_ROOT / rel).is_file(), f"stale exclusion path: {rel}"
    for prefix, reason in EXCLUDED_DIR_PREFIXES.items():
        assert reason, prefix
    for rel, reason in {**EXCLUDED_FILES, **BUILD_EXCLUDED_FILES}.items():
        assert reason, rel


# ---------------------------------------------------------------------------
# 2. docs/fallback-ladder.md scoping — dead ids only in the dead-list region
# ---------------------------------------------------------------------------

def test_docs_dead_ids_appear_only_in_the_dead_list() -> None:
    text = _read(DOC)

    fenced = text[text.index("```markdown"): text.index("```", text.index("```markdown") + 10)]
    for dead in DEAD_IDS:
        assert dead not in fenced, f"{dead!r} leaked into the fenced block"

    live_section = text[text.index("## Verified live rotation list"): text.index("**Dead list")]
    for dead in DEAD_IDS:
        assert dead not in live_section, f"{dead!r} leaked into the live list"

    dead_section = text[text.index("**Dead list"):]
    for dead in DEAD_IDS:
        assert f"`{dead}`" in dead_section, f"{dead!r} missing from the dead list"


# ---------------------------------------------------------------------------
# 3. Positive line pins — the new wording, exactly once in its carrier
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("carrier", [PROMPT, GROK_ORCHESTRATOR, DOC], ids=lambda p: p.name)
def test_rotation_list_is_the_five_verified_ids(carrier: Path) -> None:
    assert _read(carrier).count(LADDER_SENTENCE) == 1, carrier


@pytest.mark.parametrize("carrier", [PROMPT, GROK_ORCHESTRATOR], ids=lambda p: p.name)
def test_dispatch_example_names_the_live_architect_model(carrier: Path) -> None:
    assert _read(carrier).count(DISPATCH_EXAMPLE) == 1, carrier


@pytest.mark.parametrize("role", sorted(ROLE_LINES), ids=sorted(ROLE_LINES))
def test_prompt_role_line_carries_the_new_id(role: str) -> None:
    assert _read(PROMPT).count(ROLE_LINES[role]) == 1, role


@pytest.mark.parametrize("row", SKILL_ROWS, ids=lambda r: r.split("|")[1].strip())
def test_skill_tier_row_carries_the_new_id(row: str) -> None:
    assert _read(SKILL).count(row) == 1, row


# ---------------------------------------------------------------------------
# 4. Config parity — prompt role table vs opencode.json (the drift guard)
# ---------------------------------------------------------------------------

def test_prompt_role_table_matches_opencode_json() -> None:
    config = json.loads(_read(OPENCODE_JSON))
    agents = config["agents"]
    # The drift guard is only real if it reads both sides: the prompt table line
    # must exist verbatim in prompts/orchestrator.md AND name the config's id.
    prompt_text = _read(PROMPT)

    for role, line in ROLE_LINES.items():
        assert prompt_text.count(line) == 1, (
            f"{role}: prompt role line missing or duplicated in "
            "prompts/orchestrator.md — it has drifted from opencode.json"
        )
        model = agents[role]["model"]
        parts = model.split("/", 1)
        assert len(parts) == 2, (
            f"{role}: malformed model string {model!r} in opencode.json "
            "(expected 'provider/model')"
        )
        resolved = parts[1]
        assert line.endswith(f", {resolved})"), (
            f"{role}: prompt names a different id than opencode.json ({model})"
        )


def test_opencode_json_names_no_dead_model_id() -> None:
    text = _read(OPENCODE_JSON)
    for dead in DEAD_IDS:
        assert dead not in text, dead


# ---------------------------------------------------------------------------
# 5. Rotation sanity — the mirror ladder lists equal the five-tuple
# ---------------------------------------------------------------------------

def test_mirror_rotation_lists_agree_with_the_ladder_pin() -> None:
    prefix = "rotation list: "
    suffix = ". A role-rung escalation"
    for carrier in (PROMPT, GROK_ORCHESTRATOR):
        text = _read(carrier)
        start = text.index(prefix) + len(prefix)
        end = text.index(suffix, start)
        ids = [part.strip() for part in text[start:end].split(",")]
        assert ids == [
            "deepseek-v4.1-flash",
            "glm-5.3",
            "glm-5.3-flash",
            "mimo-v2.6-flash",
            "mimo-v2.6-pro",
        ], (carrier, ids)


# ---------------------------------------------------------------------------
# 6. Generated build tree — visible skip when it has not been generated
# ---------------------------------------------------------------------------

def test_base_build_tree_carries_no_dead_model_id() -> None:
    if not BUILD_DIR.is_dir():
        pytest.skip("base build/ not generated — run ./build.sh")
    hits: list[str] = []
    scanned = 0
    for path in sorted(BUILD_DIR.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(REPO_ROOT).as_posix()
        if rel in BUILD_EXCLUDED_FILES:
            continue
        # Nested exclusions are evaluated against build/'s own relative path:
        # every path under build/ starts with "build/", so the root-prefix
        # matcher would exclude the whole tree and sweep nothing. Only the
        # generated bytecode dirs are skipped here; no root-only prefix applies.
        build_rel = path.relative_to(BUILD_DIR).as_posix()
        if any(
            f"{part}/" in NESTED_EXCLUDED_DIR_PREFIXES
            for part in build_rel.split("/")[:-1]
        ):
            continue
        scanned += 1
        hits.extend(_dead_hits(path))
    assert scanned, "build/ exists but the sweep read no files"
    assert not hits, "dead model id(s) in the generated build tree:\n" + "\n".join(hits)
