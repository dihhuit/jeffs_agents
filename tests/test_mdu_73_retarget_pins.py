"""MDU-73 retarget pins: live snapshot, README, and registry doc.

MDU-73 retired the dead ``grok-build-0.1`` id. Grok-side bare ids moved to
``grok-4.5`` (bulk) and OpenCode model fields moved to ``xai/grok-4.3``
(build roles) / ``xai/grok-4.7`` (reasoning roles).

These pins read the real surfaces on disk (no monkeypatching of
``DEFAULT_SNAPSHOT`` and no fixture copies): a drift back to the dead id or
the old build-role id turns them red. The only allowed mention of the dead id
is the dated dead-probe evidence in the registry doc's caps table.
"""

from __future__ import annotations

import re
from pathlib import Path

import model_registry
from model_registry import load_registry

REPO_ROOT = Path(__file__).resolve().parents[1]
README = REPO_ROOT / "README.md"
REGISTRY_DOC = REPO_ROOT / "docs" / "model-registry.md"
LIVE_SNAPSHOT = REPO_ROOT / "config" / "model-registry.txt"

BUILD_ID = "xai/" + "grok-4.3"
REASONING_ID = "xai/" + "grok-4.7"
DEAD_ID = "xai/" + "grok-build-0.1"
BULK_BARE = "grok-4.5"


# ---------------------------------------------------------------------------
# 1. Live registry snapshot (the file the build validator actually reads)
# ---------------------------------------------------------------------------


def test_default_snapshot_points_at_the_real_live_registry() -> None:
    """Guard the no-monkeypatch claim: the module default is the on-disk file."""
    assert Path(model_registry.DEFAULT_SNAPSHOT).resolve() == LIVE_SNAPSHOT.resolve()
    assert LIVE_SNAPSHOT.is_file()


def test_live_snapshot_has_build_id_and_not_the_dead_id() -> None:
    registry = load_registry(model_registry.DEFAULT_SNAPSHOT)
    assert BUILD_ID in registry, f"{BUILD_ID} missing from live snapshot"
    assert DEAD_ID not in registry, f"dead {DEAD_ID} still in live snapshot"


def test_live_snapshot_still_has_the_reasoning_id() -> None:
    """The retarget must not have dropped the reasoning id it sits beside."""
    registry = load_registry(model_registry.DEFAULT_SNAPSHOT)
    assert REASONING_ID in registry


# ---------------------------------------------------------------------------
# 2. README pins
# ---------------------------------------------------------------------------


def _single_line_containing(text: str, needle: str) -> str:
    lines = [line for line in text.splitlines() if needle in line]
    assert len(lines) == 1, f"expected exactly one line with {needle!r}, got {len(lines)}"
    return lines[0]


def test_readme_grok_review_row_names_the_build_id() -> None:
    line = _single_line_containing(README.read_text(encoding="utf-8"), "prompts/grok-review.md")
    assert BUILD_ID in line
    assert DEAD_ID not in line


def test_readme_bulk_roles_sentence_names_bulk_bare_id() -> None:
    line = _single_line_containing(README.read_text(encoding="utf-8"), "bulk roles")
    assert f"**{BULK_BARE}**" in line
    assert "MDU-73" in line
    assert "grok-build-0.1" not in line


# ---------------------------------------------------------------------------
# 3. docs/model-registry.md pins
# ---------------------------------------------------------------------------


def _registry_doc_lines() -> list[str]:
    return REGISTRY_DOC.read_text(encoding="utf-8").splitlines()


def test_caps_table_row_pins_both_xai_ids_and_counts() -> None:
    lines = [line for line in _registry_doc_lines() if line.startswith(f"| `{REASONING_ID}`")]
    assert len(lines) == 1, "caps-table row for the xai ids not found exactly once"
    row = lines[0]
    assert BUILD_ID in row
    assert REASONING_ID in row
    assert "14 + 9" in row


def test_caps_table_row_carries_the_dated_evidence() -> None:
    row = next(
        line
        for line in _registry_doc_lines()
        if line.startswith(f"| `{REASONING_ID}`")
    )
    assert f"grok-4.3 exact-OK 2026-12-02" in row
    assert f"grok-4.7 exact-OK 2026-10-29" in row
    assert f"dead grok-build-0.1 `Model unavailable` 2026-12-02" in row


def test_no_live_row_still_names_the_dead_id_as_a_build_role() -> None:
    """The only dead-id mention allowed is the dated dead-probe evidence."""
    mentions = [line for line in _registry_doc_lines() if "grok-build-0.1" in line]
    assert len(mentions) == 1, (
        "expected exactly one grok-build-0.1 mention (the dated dead-probe "
        f"evidence), got {len(mentions)}"
    )
    assert "dead grok-build-0.1 `Model unavailable`" in mentions[0]


def test_hard_rule_build_role_line_names_the_build_id() -> None:
    """The prose hard rule must not point build roles back at the dead id."""
    line = _single_line_containing(REGISTRY_DOC.read_text(encoding="utf-8"), "for build roles")
    assert BUILD_ID in line
    assert "grok-build-0.1" not in line


def test_registry_doc_has_no_other_dead_id_compound_in_tables() -> None:
    """Belt-and-braces: no second table row or bullet lists it as a live model."""
    text = REGISTRY_DOC.read_text(encoding="utf-8")
    bad = re.findall(r"^\|[^|\n]*grok-build-0\.1[^|\n]*\|", text, re.MULTILINE)
    assert len(bad) <= 1, f"unexpected table row(s) naming the dead id: {bad}"
