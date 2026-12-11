"""Regression contracts for MDU-72 (resume.json sidecar emission).

MDU-72 adds one clause to the base orchestrator mirrors: every resume-block
emission is also written, unfenced, to ``resume.json`` in the project
directory, left untracked. It also extends ``scripts/lib/resume_block.py`` with
a file-or-inline-JSON disambiguation ladder and moves operational failures
(missing/unreadable fixture) from exit 1 to exit 2.

Coverage maps to design doc ``docs/design/mdu-72-resume-json-emission.md``:

* AC-1 - clause present exactly once per mirror, byte-identical, at the D2
  anchor (after the fence, before the "Emit-strict" paragraph).
* AC-2 - validator accepts a real file path, inline JSON, and the ladder.
* AC-3 - a second wholesale emission overwrites and re-validates.
* AC-4 - untracked semantics pinned; neither base ``.gitignore`` nor the doc
  gains a ``resume.json`` entry.
* AC-8 - missing/unreadable fixture exits 2 with the ``[error]`` marker (the
  MDU-34 pin is updated alongside this file).

House style follows ``test_mdu_34_resume_block.py``: path constants, raw
slicing from anchors, and conditional overlay checks.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

import resume_block

REPO_ROOT = Path(__file__).resolve().parents[1]

DOC = REPO_ROOT / "docs" / "resume-block.md"
ORCHESTRATOR_PROMPT = REPO_ROOT / "prompts" / "orchestrator.md"
ORCHESTRATOR_GROK = REPO_ROOT / "grok" / "agents" / "orchestrator.md"
GITIGNORE = REPO_ROOT / ".gitignore"

# Private overlay sibling; absent in a standalone clone of the public base.
OVERLAY_GROKESTRATOR = (
    REPO_ROOT.parent / "opencode_agents" / "grok" / "agents" / "grokestrator.md"
)

BASE_MIRRORS = [ORCHESTRATOR_PROMPT, ORCHESTRATOR_GROK]

# Byte authority: design doc D2 (MDU-72), refreshed by MDU-77 D1 (Edit 2).
CLAUSE = (
    "At every resume-block emission — the session-boundary stop, the cache-miss\n"
    "stop, a checkpoint park — also write that same JSON object, unfenced, to\n"
    "`resume.json`, replacing the file wholesale on every emission. Write the file\n"
    "BEFORE ending the turn: file first, then the turn-ending reply — a turn that\n"
    "ends without the write has lost the emission. The target is the git repo root\n"
    "of the project the MDU ran in — the repo holding this MDU's branch and commit,\n"
    "even when the session cwd sits outside it (a workspace parent whose repo is a\n"
    "subdirectory); the cwd itself is the target only when it is that repo root or\n"
    "the project has no git repo at all; never the agent-definitions repo. Leave\n"
    "`resume.json` untracked or, where a past session tracked it, unstaged:\n"
    "never `git add`, commit, or list it in a run manifest's committed artifacts, do\n"
    "not edit any `.gitignore` for it, and treat any HEAD copy as stale by design —\n"
    "only the working-tree copy is live. It is a convenience copy for the next\n"
    "session to read or paste; the fenced block in your reply remains the canonical\n"
    "emission."
)

CLAUSE_OPENING = "At every resume-block emission"
CLAUSE_ANCHOR = "The resume block you write must be the canonical shape"
CLAUSE_CLOSER = "Emit-strict is emission-only"

# Pre-MDU-77 bytes, kept only to recognize an overlay sibling still awaiting the
# overlay phase. Never asserted as valid policy.
OLD_CLAUSE = (
    "At every resume-block emission — the session-boundary stop, the cache-miss\n"
    "stop, a checkpoint park — also write that same JSON object, unfenced, to\n"
    "`resume.json` in the project directory (the session's cwd, not the\n"
    "agent-definitions repo), replacing the file wholesale on every emission. Leave\n"
    "`resume.json` untracked: never `git add`, commit, or list it in a run\n"
    "manifest's committed artifacts, and do not edit any `.gitignore` for it. It is\n"
    "a convenience copy for the next session to read or paste; the fenced block in\n"
    "your reply remains the canonical emission."
)

JSON_FENCE = re.compile(r"```json\n(.*?)\n[ \t]*```", re.S)

# Untracked invariants the clause must state (AC-4), case-insensitive.
UNTRACKED_PHRASES = [
    "`resume.json` untracked",
    "never `git add`",
    "commit",
    "manifest's committed artifacts",
    "`.gitignore`",
    # MDU-77 D1 additions (R2 timing, R4 tracked-stale carve-out).
    "BEFORE ending the turn",
    "stale by design",
    "unstaged",
]


def _mirrors() -> list[Path]:
    files = list(BASE_MIRRORS)
    if OVERLAY_GROKESTRATOR.exists():
        files.append(OVERLAY_GROKESTRATOR)
    return files


def _clause_paragraph(path: Path) -> str:
    """Return the mirror's clause paragraph bytes (up to the next blank line)."""
    text = path.read_text(encoding="utf-8")
    start = text.find(CLAUSE_OPENING)
    assert start != -1, f"{path.name}: missing the resume.json sidecar clause"
    return text[start:].split("\n\n", 1)[0]


def _canonical_block(mdu_id: str = "mdu-72") -> dict:
    return {
        "mdu_id": mdu_id,
        "branch": "main",
        "commit_sha": "deadbeefdeadbeefdeadbeefdeadbeefdeadbeef",
        "harness": "opencode",
        "status": "implemented_tests_pending",
        "done": ["scripts/lib/resume_block.py: inline-JSON ladder"],
        "next": ["tests/test_mdu_72_resume_json.py: sidecar coverage"],
        "blocked_on": [],
        "design": "docs/design/mdu-72-resume-json-emission.md",
        "backlog": "FEATURE_BACKLOG.md",
        "artifacts": ["docs/resume-block.md"],
    }


def _write_emission(path: Path, block: dict) -> str:
    text = json.dumps(block, indent=2)
    path.write_text(text, encoding="utf-8")
    return text


# --- AC-1: clause presence, bytes, and ordering -----------------------------


@pytest.mark.parametrize("path", BASE_MIRRORS, ids=[p.name for p in BASE_MIRRORS])
def test_ac_1a_clause_appears_exactly_once(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    assert text.count(CLAUSE) == 1, (
        f"{path.name}: the D2 clause must appear exactly once "
        f"(found {text.count(CLAUSE)})"
    )
    assert text.count(CLAUSE_OPENING) == 1, f"{path.name}: clause opening drifted"


@pytest.mark.skipif(
    not OVERLAY_GROKESTRATOR.exists(),
    reason="overlay sibling not present (drift in a present sibling must fail)",
)
def test_ac_1a_overlay_clause_appears_exactly_once() -> None:
    text = OVERLAY_GROKESTRATOR.read_text(encoding="utf-8")
    if OLD_CLAUSE in text and CLAUSE not in text:
        pytest.skip(
            "grokestrator.md still carries the pre-MDU-77 clause bytes; "
            "the overlay phase lands the new clause and flips this pin"
        )
    assert text.count(CLAUSE) == 1, (
        f"grokestrator.md: the D2 clause must appear exactly once "
        f"(found {text.count(CLAUSE)})"
    )


@pytest.mark.parametrize("path", BASE_MIRRORS, ids=[p.name for p in BASE_MIRRORS])
def test_ac_1b_clause_sits_between_fence_and_emit_strict(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    anchor = text.index(CLAUSE_ANCHOR)
    fence_close = text.index("\n  ```\n", anchor)
    clause = text.index(CLAUSE_OPENING)
    emit_strict = text.index(CLAUSE_CLOSER)
    assert anchor < fence_close < clause < emit_strict, (
        f"{path.name}: clause must follow the fence close ({fence_close}) and "
        f"precede the Emit-strict paragraph ({emit_strict}); clause at {clause}"
    )


def test_ac_1c_clause_bytes_are_identical_across_mirrors() -> None:
    reference = _clause_paragraph(ORCHESTRATOR_PROMPT)
    assert reference == CLAUSE, (
        "prompts/orchestrator.md clause drifted from the design-doc authority"
    )
    for path in BASE_MIRRORS:
        assert _clause_paragraph(path) == reference, (
            f"{path.name}: clause bytes differ from prompts/orchestrator.md"
        )


# --- AC-2: validator file-path and inline modes -----------------------------


def test_ac_2a_emitted_sidecar_file_validates(tmp_path: Path, capsys) -> None:
    sidecar = tmp_path / "resume.json"
    _write_emission(sidecar, _canonical_block())

    assert resume_block.main(["validate", str(sidecar)]) == 0
    out = capsys.readouterr().out
    assert "[ok]" in out, out
    assert f"{sidecar} is a canonical resume block" in out, out


def test_ac_2b_inline_json_validates(tmp_path: Path, capsys) -> None:
    inline = json.dumps(_canonical_block())

    assert resume_block.main(["validate", inline]) == 0
    out = capsys.readouterr().out
    assert "[ok]" in out, out
    assert "inline JSON is a canonical resume block" in out, out


def test_ac_2c_inline_json_violation_exits_one(capsys) -> None:
    block = _canonical_block()
    del block["commit_sha"]

    assert resume_block.main(["validate", json.dumps(block)]) == 1
    out = capsys.readouterr().out
    assert "[fail]  inline JSON:" in out, out
    assert "missing required key: 'commit_sha'" in out, out


def test_ac_2d_ladder_statuses_are_three_way(tmp_path: Path) -> None:
    path = tmp_path / "resume.json"
    _write_emission(path, _canonical_block())

    assert resume_block.load_and_validate(path)[0] == "ok"
    assert resume_block.validate_text('{"mdu_id": "only-this"}')[0] == "invalid"
    assert resume_block.validate_text("not json at all")[0] == "invalid"
    assert resume_block.load_and_validate(tmp_path / "absent.json")[0] == (
        "operational"
    )

    ok, errors = resume_block.validate_file(path)
    assert ok is True and errors == []
    ok, errors = resume_block.validate_file(tmp_path / "absent.json")
    assert ok is False and any("not found" in error for error in errors)


# --- AC-3: overwrite semantics ----------------------------------------------


def test_ac_3a_second_emission_overwrites_wholesale(tmp_path: Path, capsys) -> None:
    sidecar = tmp_path / "resume.json"
    _write_emission(sidecar, _canonical_block("mdu-72-first"))
    assert resume_block.main(["validate", str(sidecar)]) == 0
    capsys.readouterr()

    second_text = _write_emission(sidecar, _canonical_block("mdu-72-second"))
    assert resume_block.main(["validate", str(sidecar)]) == 0, "second emission red"
    out = capsys.readouterr().out
    assert "[ok]" in out, out

    assert sidecar.read_text(encoding="utf-8") == second_text, (
        "resume.json must hold exactly the latest emission (no merge or append)"
    )
    assert "mdu-72-first" not in sidecar.read_text(encoding="utf-8")


# --- AC-8: operational failures exit 2 --------------------------------------


def test_ac_8a_missing_sidecar_exits_two(tmp_path: Path, capsys) -> None:
    missing = tmp_path / "resume.json"

    assert resume_block.main(["validate", str(missing)]) == 2
    out = capsys.readouterr().out
    assert "[error]" in out, out
    assert "resume block not found" in out, out


def test_ac_8b_arg_that_is_neither_file_nor_json_exits_two(
    tmp_path: Path, capsys
) -> None:
    missing = tmp_path / "also-not-here.json"

    assert resume_block.main(["validate", str(missing)]) == 2
    out = capsys.readouterr().out
    assert "[error]" in out, out
    assert f"resume block not found: {missing}" in out, out


# --- AC-4: untracked semantics ----------------------------------------------


def test_ac_4a_clause_states_the_untracked_invariants() -> None:
    for phrase in UNTRACKED_PHRASES:
        assert phrase in CLAUSE, f"D2 clause lost invariant {phrase!r}"


def test_ac_4b_base_gitignore_has_no_resume_json_entry() -> None:
    text = GITIGNORE.read_text(encoding="utf-8")
    entries = [
        line.strip()
        for line in text.splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    assert "resume.json" not in entries, (
        ".gitignore must stay untouched: resume.json is untracked by design"
    )
    assert all("resume.json" not in entry for entry in entries), entries


# --- docs: prose-only sidecar section --------------------------------------


def test_docs_sidecar_section_is_prose_only() -> None:
    text = DOC.read_text(encoding="utf-8")
    start = text.index("## The `resume.json` sidecar")
    section = text[start:].split("\n## ", 1)[0]

    assert "`resume.json`" in section, "sidecar section must name the file"
    assert "untracked" in section, "sidecar section must state untracked"
    assert "```" not in section, (
        "the sidecar section is prose-only: MDU-34 pins exactly one ```json fence"
    )
    assert len(JSON_FENCE.findall(text)) == 1, (
        "docs/resume-block.md must keep exactly one ```json template"
    )


def test_docs_exit_table_documents_operational_exit_two() -> None:
    text = DOC.read_text(encoding="utf-8")
    start = text.index("## Validator")
    section = text[start:]

    assert "fixture-or-inline-JSON" in section, section
    exit_two_line = next(
        (line for line in section.splitlines() if "Exit **2**" in line), None
    )
    assert exit_two_line is not None, "validator section has no exit-2 line"
    assert "operational" in exit_two_line, exit_two_line
    exit_two_block = section[section.index(exit_two_line) :]
    exit_two_block = exit_two_block.split("\n- Exit", 1)[0]
    assert "not utf-8" in exit_two_block, exit_two_block
