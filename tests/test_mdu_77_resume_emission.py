"""Regression contracts for MDU-77 (resume.json emission hardening).

MDU-77 hardens the resume-block emission rule in both base orchestrator
mirrors (and, in the overlay phase, in ``grokestrator.md`` and
``ergo-orchestrator.md``) against four failure modes recorded in
``docs/forensics/mdu-77-resume-non-emission.md``:

* R1 - the boundary stop reply names the fenced block as mandatory: a prose
  "next session" summary is not a substitute.
* R2 - the file is written BEFORE the turn-ending reply (file first).
* R3 - the target is the git repo root of the project the MDU ran in, not
  blindly the session cwd.
* R4 - a past session's tracked copy stays unstaged and its HEAD copy is stale
  by design; only the working-tree copy is live.

Coverage maps to design doc ``docs/design/mdu-77-resume-emission.md`` D3.

The clause's three emission paths (``the session-boundary stop``, ``the
cache-miss stop``, ``a checkpoint park``) are also pinned here as literals,
asserted once per carrier independently of ``NEW_CLAUSE``, so dropping a path
while updating both byte constants in lockstep cannot go green.

Overlay siblings are optional here: in a standalone clone of the public base
they do not exist (skip entirely). When they do exist they are still allowed to
carry the pre-MDU-77 bytes until the overlay phase lands them; a carrier that
has neither the old clause nor the full new one is a partial edit and fails.
"""

from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]

ORCHESTRATOR_PROMPT = REPO_ROOT / "prompts" / "orchestrator.md"
ORCHESTRATOR_GROK = REPO_ROOT / "grok" / "agents" / "orchestrator.md"

# Private overlay siblings; absent in a standalone clone of the public base.
OVERLAY_ROOT = REPO_ROOT.parent / "opencode_agents"
OVERLAY_GROKESTRATOR = OVERLAY_ROOT / "grok" / "agents" / "grokestrator.md"
OVERLAY_ERGO_PROMPT = (
    OVERLAY_ROOT / "overlays" / "prompts" / "ergo-orchestrator.md"
)

BASE_CARRIERS = [ORCHESTRATOR_PROMPT, ORCHESTRATOR_GROK]
OVERLAY_CARRIERS = [OVERLAY_GROKESTRATOR, OVERLAY_ERGO_PROMPT]

# Byte authority: design doc D1, copied verbatim. Both base mirrors carry
# exactly these bytes; the overlay phase lands the same bytes in its carriers.
NEW_CLAUSE = (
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

# MDU-72 bytes, kept only to recognize an overlay carrier still awaiting the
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

CLAUSE_START = "At every resume-block emission"
CLAUSE_END = "canonical\nemission."

# The clause's three emission paths, pinned as literals. Deliberately not
# derived from NEW_CLAUSE: the byte-parity checks and these literals must fail
# independently, so a lockstep edit of every byte constant cannot hide a
# dropped path. Matched against whitespace-normalized text because the phrase
# ``the cache-miss stop`` straddles a soft wrap in every carrier.
EMISSION_PATHS = (
    "the session-boundary stop",
    "the cache-miss stop",
    "a checkpoint park",
)

R1_ANCHOR = "paste the resume block you just wrote"
R1_PHRASES = (
    "incomplete without the fenced resume block",
    "not a substitute",
)
R1_NEXT_SECTION = "How they start a new session:"

STALE_CWD_MARKER = "the session's cwd, not the"


def _carriers() -> list[Path]:
    files = list(BASE_CARRIERS)
    files.extend(path for path in OVERLAY_CARRIERS if path.exists())
    return files


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _carrier_id(path: Path) -> str:
    """Repo-relative test id so the base mirrors never collide in output."""
    for root in (REPO_ROOT, OVERLAY_ROOT):
        try:
            return f"{root.name}/{path.relative_to(root).as_posix()}"
        except ValueError:
            continue
    return path.name


CARRIER_IDS = [_carrier_id(path) for path in _carriers()]


def _normalized(text: str) -> str:
    """Collapse line wraps so a pinned phrase matches across soft wraps."""
    return " ".join(text.split())


def _is_legacy_overlay(path: Path) -> bool:
    """True only for an overlay carrier still holding exactly the old bytes."""
    if path not in OVERLAY_CARRIERS:
        return False
    text = _text(path)
    return OLD_CLAUSE in text and R1_PHRASES[0] not in text


def _require_new_bytes(path: Path) -> None:
    if _is_legacy_overlay(path):
        pytest.skip(
            f"{path.name}: still carries the pre-MDU-77 bytes; "
            "the overlay phase has not landed the new clause yet"
        )


def _clause_span(path: Path) -> str:
    """Return the carrier's clause paragraph bytes (up to the next blank line)."""
    text = _text(path)
    start = text.find(CLAUSE_START)
    assert start != -1, f"{path.name}: missing the resume.json emission clause"
    span = text[start:].split("\n\n", 1)[0]
    assert span.endswith(CLAUSE_END), (
        f"{path.name}: clause span does not close on the canonical emission line"
    )
    return span


# --- R1: boundary reply requires the fenced block ---------------------------


@pytest.mark.parametrize("path", _carriers(), ids=CARRIER_IDS)
def test_r1_boundary_reply_requires_the_fenced_block(path: Path) -> None:
    _require_new_bytes(path)
    text = _text(path)
    normalized = _normalized(text)

    for phrase in R1_PHRASES:
        assert normalized.count(phrase) == 1, (
            f"{path.name}: expected exactly one {phrase!r} in the boundary reply"
        )

    anchor = text.index(R1_ANCHOR)
    requirement = text.index(R1_PHRASES[0])
    next_section = text.index(R1_NEXT_SECTION)
    assert anchor < requirement < next_section, (
        f"{path.name}: the fenced-block requirement must sit after the resume "
        "block sentence and before the new-session instructions"
    )


# --- R2: file first, then the turn-ending reply -----------------------------


@pytest.mark.parametrize("path", _carriers(), ids=CARRIER_IDS)
def test_r2_write_file_before_ending_the_turn(path: Path) -> None:
    _require_new_bytes(path)
    span = _normalized(_clause_span(path))
    phrase = "Write the file BEFORE ending the turn"
    assert span.count(phrase) == 1, (
        f"{path.name}: clause must order the file write before the reply"
    )


# --- R3: repo-root target rule ---------------------------------------------


@pytest.mark.parametrize("path", _carriers(), ids=CARRIER_IDS)
def test_r3_repo_root_target_rule(path: Path) -> None:
    _require_new_bytes(path)
    span = _normalized(_clause_span(path))
    phrase = "git repo root of the project the MDU ran in"
    assert span.count(phrase) == 1, (
        f"{path.name}: clause must name the git repo root as the target"
    )


# --- R4: tracked copy is stale by design -----------------------------------


@pytest.mark.parametrize("path", _carriers(), ids=CARRIER_IDS)
def test_r4_tracked_copy_stale_by_design(path: Path) -> None:
    _require_new_bytes(path)
    span = _normalized(_clause_span(path))
    stale = "treat any HEAD copy as stale by design"
    assert span.count(stale) == 1, (
        f"{path.name}: clause must mark a HEAD copy stale by design"
    )
    assert span.count("unstaged") == 1, (
        f"{path.name}: clause must allow the tracked-file unstaged carve-out"
    )


# --- drift guard: the misresolving parenthetical is gone --------------------


@pytest.mark.parametrize("path", _carriers(), ids=CARRIER_IDS)
def test_old_cwd_parenthetical_is_gone(path: Path) -> None:
    _require_new_bytes(path)
    assert STALE_CWD_MARKER not in _text(path), (
        f"{path.name}: the old cwd parenthetical survived; R3 is only partially "
        "applied"
    )


# --- emission-path invariant: all three paths in every carrier --------------


@pytest.mark.parametrize("path", _carriers(), ids=CARRIER_IDS)
def test_all_three_emission_paths_pinned_in_each_carrier(path: Path) -> None:
    """Each carrier must name all three emission paths exactly once.

    Independent of NEW_CLAUSE/OLD_CLAUSE by design: this is the only check that
    survives a lockstep rewrite of both byte constants that drops a path.
    """
    _require_new_bytes(path)
    normalized = _normalized(_text(path))
    carrier = _carrier_id(path)

    for phrase in EMISSION_PATHS:
        assert normalized.count(phrase) == 1, (
            f"{carrier}: expected exactly one {phrase!r} among the clause's "
            f"emission paths, found {normalized.count(phrase)}"
        )


# --- byte parity: one authority across every carrier ------------------------


def test_clause_bytes_identical_across_all_four_carriers() -> None:
    reference = _clause_span(ORCHESTRATOR_PROMPT)
    assert reference == NEW_CLAUSE, (
        "prompts/orchestrator.md clause drifted from the D1 authority"
    )

    checked = []
    for path in _carriers():
        if _is_legacy_overlay(path):
            continue
        assert _clause_span(path) == NEW_CLAUSE, (
            f"{path.name}: clause bytes differ from the D1 authority"
        )
        checked.append(path)

    assert ORCHESTRATOR_GROK in checked, (
        "the grok mirror must always be part of the byte-parity check"
    )
