"""MDU-68 bulk model pin, base side, retargeted by MDU-73.

MDU-73 moved the bulk rung from the dead ``grok-build-0.1`` to ``grok-4.5``.
The frozen design doc ``docs/design/mdu-68-bulk-model-pin.md`` is a historical
record and is never edited: this module now reads its Exact toml block as a
KEY list only (the values there are historical and ignored), and carries the
current clause / suggestion-note literals itself. The census semantics are
therefore key membership, not design-doc value equality.

The one mutation copies grok/agents/orchestrator.md under /tmp, deletes the
clause line, and expects the presence check to exit non-zero. It does not
write the worktree or ~/.grok/config.toml.

The rejected sentence may remain in agent-improvements.md as the historical
suggestion quote. This module does not assert that it is absent there.

Hermetic apart from that /tmp copy: no network, no git calls.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]

DESIGN_DOC = Path("docs") / "design" / "mdu-68-bulk-model-pin.md"
BACKLOG = Path("FEATURE_BACKLOG.md")
IMPROVEMENTS = Path("agent-improvements.md")
GROK_ORCHESTRATOR = Path("grok") / "agents" / "orchestrator.md"
PROMPTS_ORCHESTRATOR = Path("prompts") / "orchestrator.md"

# Exact prompt clause, retargeted by MDU-73 (only the two model ids changed).
# Leading "- " is part of the line.
CLAUSE_LINE = (
    "- On the Grok harness, `spawn_subagent` may have no `model` argument because subagent model inheritance is on and every picker model is xAI. Do not invent one; a named model fails while the argument is hidden. The honored per-type pin is `[subagents.models]` in `~/.grok/config.toml`, read at the next grok process, not by this session. Agent-file `model:` is not that pin. Append the child `effective_model_id` to the manifest phase `notes`. A bulk profile (frontmatter `grok-4.5`) whose `effective_model_id` is `grok-4.7` is a tier miss."
)

# MDU-73 retarget: the bulk frontmatter id, and the frozen fence keys it maps
# to. Values in the frozen fence stay historical and are never read.
BULK_MODEL = "grok-4.5"
FLAGSHIP_MODEL = "grok-4.7"
FROZEN_TOML_KEYS = frozenset(
    {
        "code-reviewer",
        "devops",
        "grok-devops",
        "grok-just-code",
        "grok-qa",
        "grok-research",
        "grok-review",
        "grok-test-agent",
        "grok-ui-ux-designer",
        "just-code",
        "qa",
        "research",
        "test-agent",
        "ui-ux-designer",
    }
)
BASE_BULK_NAMES = frozenset(
    {
        "just-code",
        "test-agent",
        "code-reviewer",
        "qa",
        "devops",
        "research",
        "ui-ux-designer",
        "grok-review",
    }
)

# Carrier-table successor for grok/agents/orchestrator.md. The dash in the
# D5/D6 lines below is U+2014, matching the design fences.
SUCCESSOR_LINE = (
    "- Rotate through role variants for repeated tasks to avoid exhausting any single agent's rate limits."
)

STATUS_LINE = (
    "- **Status:** Done — 2026-11-14 (user-config `[subagents.models]` pins plus the Grok-only clause; inheritance stays on; the pin is read by the next grok process, not this session.)"
)

# MDU-73 deploy phase flipped all 14 live pins and recorded the spawn proof, so
# the suggestion is RESOLVED. The exact line must be present and must name the
# evidence path, so a future premature flip without evidence fails this pin.
RESOLVED_LINE = (
    "- [x] id: 20261114-3 | severity: warn | target: orchestrator | kind: expensive_model_on_bulk_role | **RESOLVED 2026-12-02 (mdu-73)** \u2014 all 14 `~/.grok/config.toml` `[subagents.models]` values = `grok-4.5` (tomllib-verified); one-shot live spawn recorded `effective_model_id` `grok-4.5` (evidence `runs/mdu-73-retarget-bulk-pin/spawn-evidence.json`)"
)

# Interim form while the deploy proof was still owed. Resolved now; must be
# absent so a revert to the shipped-so-far wording reddens HEAD.
SHIPPED_SO_FAR_OPEN_LINE = (
    "- [ ] id: 20261114-3 | severity: warn | target: orchestrator | kind: expensive_model_on_bulk_role | **REPO-SIDE RETARGET SHIPPED 2026-12-02 (mdu-73); OPEN \u2014 pending config.toml pin flip + live spawn proof**"
)

# A previous child closed the suggestion with this evidence-free wording while
# config.toml still pinned the dead id. It must stay absent: RESOLVED requires
# the evidence-bearing line above, not this bare form.
OVERCLAIMED_CHECKED_LINE = (
    "- [x] id: 20261114-3 | severity: warn | target: orchestrator | kind: expensive_model_on_bulk_role | **RESOLVED 2026-12-02 (mdu-73)**"
)

# Historical 2026-11-15 reopening form. MDU-73 moved past it (repo-side work
# shipped) but kept the suggestion open; the REOPENED form is still gone.
OLD_UNCHECKED_LINE = (
    "- [ ] id: 20261114-3 | severity: warn | target: orchestrator | kind: expensive_model_on_bulk_role | **REOPENED 2026-11-15 (mdu-69)**"
)

NOTE_LINE = (
    "  - note (2026-11-15, mdu-69): **REOPENED.** Later session `01a1df4f-7872-7ed0-b888-6090c7a62f0d` created 2026-11-15T13:04:49Z. All eight MDU children still have `effective_model_id` `grok-4.7` and `effective_context_source` `new` (architect is a flagship role and is fine; just-code, test, code-reviewer, both devops, qa are not). `~/.grok/config.toml` `[subagents.models]` still pins `grok-just-code`, `grok-test-agent`, `grok-devops`, and `grok-qa` to `grok-build-0.1`. `grok-code-reviewer` is not a key (`code-reviewer` is). The manifest records the miss and says the pin was not honored and the children were not cancelled to repin. Design states `grok-build-0.1` is absent from the 2026-11-15 catalog; this pass did not list the catalog. The shipped clause at `grok/agents/orchestrator.md` already calls this a tier miss and does not say to stop. Definition change to add: \"A bulk child's `effective_model_id` of `grok-4.7` stops the phase. Do not continue that MDU on the flagship, and do not record 'did not cancel to repin' as a pass. If the pinned id is missing from the live catalog, name it and wait for a live bulk id. The pin key must be the spawned `subagent_type`.\" Repo-side retarget shipped 2026-12-02 (mdu-73): both mirrors' bulk frontmatter are `grok-4.5`, the OpenCode registry twins are `xai/grok-4.3`, and the validator allowlist drops the dead id. **RESOLVED 2026-12-02 (mdu-73)**: all 14 `~/.grok/config.toml` `[subagents.models]` values are `grok-4.5` (tomllib-verified 2026-12-02; toggle untouched), and a one-shot live bulk spawn recorded `effective_model_id` `grok-4.5` for `subagent_type` `grok-just-code` (evidence `runs/mdu-73-retarget-bulk-pin/spawn-evidence.json`). The dead `grok-build-0.1` id is gone from every live pin."
)

REJECTED_SENTENCE = "A subagent spawn must pass the profile's frontmatter model."

_FRONTMATTER = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n", re.DOTALL)
_PIN_LINE = re.compile(r'^([A-Za-z0-9_-]+) = "([^"]*)"$')

_ORCHESTRATOR_FILES = (GROK_ORCHESTRATOR, PROMPTS_ORCHESTRATOR)


def _read(path: Path) -> str:
    resolved = path.resolve()
    assert resolved.is_relative_to(REPO_ROOT.resolve()), f"path escaped the repo: {resolved}"
    assert resolved.is_file(), f"missing target: {resolved}"
    return resolved.read_text(encoding="utf-8")


def _repo_text(rel: Path) -> str:
    assert not rel.is_absolute()
    return _read(REPO_ROOT / rel)


def _full_line_count(text: str, line: str) -> int:
    """`grep -F -x` equivalent: exact full-line matches only."""
    return sum(1 for candidate in text.splitlines() if candidate == line)


def _frontmatter(text: str) -> dict[str, str]:
    match = _FRONTMATTER.match(text)
    if not match:
        return {}
    fields: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        fields[key.strip()] = value.strip().strip('"').strip("'")
    return fields


def _toml_pin_keys(doc: str) -> set[str]:
    """Key names from the frozen design doc's Exact toml block fence.

    The fence is a historical record. Its VALUES are deliberately ignored
    (they still name the dead 2026 id); only key membership is meaningful.
    """
    lines = doc.splitlines()
    start = next((i for i, line in enumerate(lines) if line == "## Exact toml block"), None)
    assert start is not None, "design doc is missing the Exact toml block heading"
    open_idx = next((i for i in range(start + 1, len(lines)) if lines[i] == "```toml"), None)
    assert open_idx is not None, "design doc is missing the toml fence"
    close_idx = next((i for i in range(open_idx + 1, len(lines)) if lines[i] == "```"), None)
    assert close_idx is not None, "design doc toml fence is unclosed"
    keys: set[str] = set()
    for line in lines[open_idx + 1 : close_idx]:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("["):
            continue
        match = _PIN_LINE.fullmatch(stripped)
        assert match, f"toml fence line is not a pin assignment: {line!r}"
        key = match.group(1)
        assert key not in keys, f"duplicate pin key in the toml fence: {key}"
        keys.add(key)
    assert keys, "toml fence has no pin assignments"
    return keys


def _profiles(agents_dir: Path) -> list[tuple[str, str, str]]:
    """(path under agents_dir, frontmatter name, frontmatter model)."""
    assert agents_dir.is_dir(), f"missing agents dir: {agents_dir}"
    found: list[tuple[str, str, str]] = []
    for path in sorted(agents_dir.rglob("*.md")):
        if not path.is_file():
            continue
        meta = _frontmatter(path.read_text(encoding="utf-8"))
        name = meta.get("name", "")
        model = meta.get("model", "")
        rel = path.relative_to(agents_dir).as_posix()
        if model in (BULK_MODEL, FLAGSHIP_MODEL) and not name:
            raise AssertionError(f"{rel}: model {model} without a frontmatter name")
        if name and model:
            found.append((rel, name, model))
    return found


def _census(agents_dir: Path, pin_keys: set[str]) -> None:
    """MDU-73 retarget census.

    Every frontmatter ``grok-4.5`` name (the bulk rung) must be a KEY in the
    frozen historical pin fence: those are the names that need a
    ``[subagents.models]`` pin in ``~/.grok/config.toml``. Values are ignored.
    No ``grok-4.7`` name may be a pin key. This does not count files.
    """
    profiles = _profiles(agents_dir)
    bulk = [(rel, name) for rel, name, model in profiles if model == BULK_MODEL]
    flagship = [(rel, name) for rel, name, model in profiles if model == FLAGSHIP_MODEL]
    assert bulk, f"{agents_dir}: census found no {BULK_MODEL} frontmatter names"
    missing = sorted(f"{name} ({rel})" for rel, name in bulk if name not in pin_keys)
    assert missing == [], f"{BULK_MODEL} names missing from the toml fence: {missing}"
    leaked = sorted(f"{name} ({rel})" for rel, name in flagship if name in pin_keys)
    assert leaked == [], f"{FLAGSHIP_MODEL} names must not be toml pin keys: {leaked}"


def _assert_base_orchestrator_clause(text: str, where: str) -> None:
    """Presence and adjacency for the base grok orchestrator clause."""
    lines = text.splitlines()
    count = _full_line_count(text, CLAUSE_LINE)
    assert text.count(CLAUSE_LINE) == 1 and count == 1, (
        f"{where}: the clause line must occur once as a full line; "
        f"substring {text.count(CLAUSE_LINE)}, full-line {count}"
    )
    idx = lines.index(CLAUSE_LINE)
    assert idx > 0, f"{where}: the clause line has no previous line"
    prev = lines[idx - 1]
    prev_body = prev[2:] if prev.startswith("- ") else prev
    assert prev_body.startswith("Grok Build currently exposes"), (
        f"{where}: previous line does not start with the bulk-rung anchor"
    )
    assert "Bulk profiles use" in prev, (
        f"{where}: previous line does not contain 'Bulk profiles use'"
    )
    assert idx + 1 < len(lines), f"{where}: the clause line has no successor"
    successor = lines[idx + 1]
    successor_body = successor[2:] if successor.startswith("- ") else successor
    assert successor_body.startswith("Rotate through role variants"), (
        f"{where}: successor does not start with the rotate-variants bullet"
    )
    assert successor == SUCCESSOR_LINE, f"{where}: successor drifted: {successor!r}"


def _under_tmp(path: Path) -> None:
    resolved = path.resolve()
    tmp = Path("/tmp").resolve()
    assert resolved == tmp or resolved.is_relative_to(tmp), (
        f"mutation path is not under /tmp: {resolved}"
    )
    assert not resolved.is_relative_to(REPO_ROOT.resolve()), (
        f"mutation path is inside the base worktree: {resolved}"
    )
    overlay = REPO_ROOT.parent / "opencode_agents"
    if overlay.exists():
        assert not resolved.is_relative_to(overlay.resolve()), (
            f"mutation path is inside the overlay worktree: {resolved}"
        )


def _stat_fingerprint(path: Path) -> tuple | None:
    if not path.exists():
        return None
    st = path.stat()
    return (st.st_mode, st.st_size, st.st_mtime_ns, st.st_ino)


# ---------------------------------------------------------------------------
# Frozen design doc — a historical record, read as a KEY list only
# ---------------------------------------------------------------------------

def test_frozen_design_doc_toml_fence_keys_are_the_historical_14():
    doc = _repo_text(DESIGN_DOC)
    keys = _toml_pin_keys(doc)
    assert keys == FROZEN_TOML_KEYS, (
        f"unexpected toml fence keys in the frozen design doc: "
        f"{sorted(keys ^ FROZEN_TOML_KEYS)}"
    )
    # MDU-73 changed wording; the frozen doc must not be rewritten.
    assert _full_line_count(doc, CLAUSE_LINE) == 0, (
        "the frozen mdu-68 design doc must not carry the retargeted clause"
    )


# Historical (pre-MDU-73) literals the frozen doc must keep verbatim. These
# were enforced by the removed full-line test; the keys-only rewrite dropped
# them, letting a future edit mutate the historical record silently.
_FROZEN_HISTORICAL_SINGLE_LINES = (
    # (a) the OLD pin clause, still naming the dead bulk id.
    "- On the Grok harness, `spawn_subagent` may have no `model` argument because subagent model inheritance is on and every picker model is xAI. Do not invent one; a named model fails while the argument is hidden. The honored per-type pin is `[subagents.models]` in `~/.grok/config.toml`, read at the next grok process, not by this session. Agent-file `model:` is not that pin. Append the child `effective_model_id` to the manifest phase `notes`. A bulk profile (frontmatter `grok-build-0.1`) whose `effective_model_id` is `grok-4.7` is a tier miss.",
    # (b) the old D5 resolved id line (RESOLVED 2026-11-14 mdu-68 form).
    "- [x] id: 20261114-3 | severity: warn | target: orchestrator | kind: expensive_model_on_bulk_role | **RESOLVED 2026-11-14 (mdu-68)**",
    # (c) the old mdu-68 note that accompanied that flip.
    "  - note (2026-11-14, mdu-68): **RESOLVED** — shipped mechanism is the `[subagents.models]` pin for every frontmatter `grok-build-0.1` name under base `grok/agents/` and overlay `grok/agents/`, plus the Grok-only clause in `grok/agents/orchestrator.md` and overlay `grok/agents/grokestrator.md`. Not the suggestion sentence and not a spawn `model` argument: while inheritance is on, that argument is hidden. `prompts/orchestrator.md` unchanged. The pin is outside git and applies on the next grok process.",
    # (d) the D6 heading and status line the old test covered.
    "### MDU-68 · Bulk Grok model pins",
)


def test_frozen_design_doc_historical_literals_stay_single_lines():
    doc = _repo_text(DESIGN_DOC)
    for literal in _FROZEN_HISTORICAL_SINGLE_LINES:
        assert _full_line_count(doc, literal) == 1, (
            f"frozen mdu-68 design doc must contain this historical literal "
            f"exactly once as a full line: {literal[:72]!r}..."
        )
    # D6 status line, shared verbatim with the FEATURE_BACKLOG.md assertion.
    assert _full_line_count(doc, STATUS_LINE) == 1, (
        "frozen mdu-68 design doc must keep the D6 status line exactly once"
    )


# ---------------------------------------------------------------------------
# Clause — once, previous line is the bulk-rung anchor, successor stays
# ---------------------------------------------------------------------------

def test_grok_orchestrator_clause_once_and_adjacent():
    _assert_base_orchestrator_clause(
        _repo_text(GROK_ORCHESTRATOR), GROK_ORCHESTRATOR.as_posix()
    )


def test_prompts_orchestrator_does_not_contain_the_clause():
    text = _repo_text(PROMPTS_ORCHESTRATOR)
    assert CLAUSE_LINE not in text, (
        "prompts/orchestrator.md must not contain the Grok pin clause"
    )
    assert _full_line_count(text, CLAUSE_LINE) == 0


@pytest.mark.parametrize(
    "rel",
    _ORCHESTRATOR_FILES,
    ids=[rel.as_posix() for rel in _ORCHESTRATOR_FILES],
)
def test_rejected_sentence_absent_from_base_orchestrators(rel):
    text = _repo_text(rel)
    assert REJECTED_SENTENCE not in text, (
        f"{rel.as_posix()} must not contain the rejected spawn sentence"
    )


# ---------------------------------------------------------------------------
# D6 backlog row and D5 suggestion checkbox
# ---------------------------------------------------------------------------

def test_backlog_d6_status_line_and_heading():
    text = _repo_text(BACKLOG)
    assert _full_line_count(text, STATUS_LINE) == 1, (
        "FEATURE_BACKLOG.md must contain the D6 status line once"
    )
    headings = [line for line in text.splitlines() if line.startswith("### MDU-68")]
    assert len(headings) == 1, (
        f"FEATURE_BACKLOG.md must have one MDU-68 heading; found {headings!r}"
    )
    assert "queue head" not in headings[0], (
        f"MDU-68 heading contains 'queue head': {headings[0]!r}"
    )


# 20261114-3: reopened 2026-11-15 (mdu-69); mdu-73 shipped the repo-side
# retarget and its deploy phase flipped all 14 ~/.grok/config.toml pins and
# recorded the live bulk spawn proof, so the suggestion is RESOLVED. The
# evidence-bearing resolved line must be present; the interim OPEN form and
# the evidence-free overclaim must both stay absent.
def test_suggestion_20261114_3_resolved_by_mdu_73():
    text = _repo_text(IMPROVEMENTS)
    assert _full_line_count(text, RESOLVED_LINE) == 1, (
        "agent-improvements.md is missing the evidence-bearing RESOLVED "
        "2026-12-02 (mdu-73) 20261114-3 id line"
    )
    assert _full_line_count(text, SHIPPED_SO_FAR_OPEN_LINE) == 0, (
        "agent-improvements.md still carries the interim mdu-73 shipped-so-far "
        "OPEN form"
    )
    assert _full_line_count(text, OVERCLAIMED_CHECKED_LINE) == 0, (
        "agent-improvements.md carries the evidence-free RESOLVED 2026-12-02 "
        "form; resolution must cite the spawn evidence"
    )
    assert _full_line_count(text, OLD_UNCHECKED_LINE) == 0, (
        "agent-improvements.md still carries the 2026-11-15 REOPENED form"
    )
    assert _full_line_count(text, NOTE_LINE) == 1, (
        "agent-improvements.md is missing the mdu-69 note with the resolved "
        "mdu-73 status"
    )
    id_lines = [
        line for line in text.splitlines() if line.startswith("- [x] id: 20261114-3")
    ]
    assert len(id_lines) == 1, (
        f"expected exactly one checked 20261114-3 id line; found {len(id_lines)}"
    )
    assert "runs/mdu-73-retarget-bulk-pin/spawn-evidence.json" in id_lines[0], (
        "the RESOLVED id line must name the live spawn evidence path"
    )
    assert "effective_model_id" in id_lines[0] and "grok-4.5" in id_lines[0], (
        "the RESOLVED id line must name the observed effective_model_id grok-4.5"
    )
    assert "14 `~/.grok/config.toml` `[subagents.models]` values" in id_lines[0], (
        "the RESOLVED id line must name the 14-value config.toml pin flip"
    )
    assert "grok-build-0.1" not in id_lines[0], (
        "the RESOLVED id line must not cite the dead bulk id as live"
    )


# ---------------------------------------------------------------------------
# Frontmatter census against the design-doc toml fence. Not a file count.
# ---------------------------------------------------------------------------

def test_frontmatter_census_matches_toml_fence():
    pin_keys = _toml_pin_keys(_repo_text(DESIGN_DOC))
    _census(REPO_ROOT / "grok" / "agents", pin_keys)
    bulk = {
        name
        for _rel, name, model in _profiles(REPO_ROOT / "grok" / "agents")
        if model == BULK_MODEL
    }
    assert bulk == BASE_BULK_NAMES, f"base bulk profile set drifted: {sorted(bulk)}"


# ---------------------------------------------------------------------------
# Mirror parity — the shared clause line is byte-identical across repos
# (MDU-73: only the model ids in it were retargeted)
# ---------------------------------------------------------------------------

OVERLAY_ROOT = REPO_ROOT.parent / "opencode_agents"
OVERLAY_GROKESTRATOR = Path("grok") / "agents" / "grokestrator.md"
_CLAUSE_PREFIX = "- On the Grok harness"


def test_shared_clause_is_identical_in_overlay_grokestrator():
    overlay = OVERLAY_ROOT / OVERLAY_GROKESTRATOR
    if not overlay.is_file():
        pytest.skip("overlay repo (opencode_agents) is not present beside the base")
    base_lines = [
        line for line in _repo_text(GROK_ORCHESTRATOR).splitlines() if line.startswith(_CLAUSE_PREFIX)
    ]
    overlay_lines = [
        line
        for line in overlay.read_text(encoding="utf-8").splitlines()
        if line.startswith(_CLAUSE_PREFIX)
    ]
    assert len(base_lines) == 1, f"base orchestrator clause lines: {base_lines!r}"
    assert len(overlay_lines) == 1, f"overlay grokestrator clause lines: {overlay_lines!r}"
    assert base_lines[0] == overlay_lines[0] == CLAUSE_LINE, (
        "the shared Grok pin clause drifted between base and overlay mirrors"
    )


# ---------------------------------------------------------------------------
# Mutation — /tmp copy only. Presence check must fail. Worktree stays put.
# ---------------------------------------------------------------------------

def test_mutation_deleted_clause_fails_presence():
    src = REPO_ROOT / GROK_ORCHESTRATOR
    original = src.read_bytes()
    config = Path.home() / ".grok" / "config.toml"
    config_before = _stat_fingerprint(config)
    mutant_root = Path(tempfile.mkdtemp(prefix="mdu68-bulk-model-pin-", dir="/tmp"))
    try:
        _under_tmp(mutant_root)
        dest = mutant_root / "grok" / "agents" / "orchestrator.md"
        _under_tmp(dest)
        assert dest.resolve() != config.resolve()
        dest.parent.mkdir(parents=True)
        text = original.decode("utf-8")
        lines = text.splitlines()
        assert _full_line_count(text, CLAUSE_LINE) == 1, (
            "refusing to mutate a copy that does not carry the clause once"
        )
        stripped = [line for line in lines if line != CLAUSE_LINE]
        payload = "\n".join(stripped)
        if text.endswith("\n"):
            payload += "\n"
        dest.write_text(payload, encoding="utf-8")
        _under_tmp(dest)
        assert CLAUSE_LINE not in dest.read_text(encoding="utf-8")
        assert src.read_bytes() == original

        script = "\n".join(
            (
                "import importlib.util",
                "import pathlib",
                f"path = {str(Path(__file__).resolve())!r}",
                "spec = importlib.util.spec_from_file_location('mdu68_pin_check', path)",
                "assert spec and spec.loader",
                "mod = importlib.util.module_from_spec(spec)",
                "spec.loader.exec_module(mod)",
                f"text = pathlib.Path({str(dest)!r}).read_text(encoding='utf-8')",
                "mod._assert_base_orchestrator_clause(text, 'mutant')",
            )
        )
        proc = subprocess.run(
            [sys.executable, "-c", script],
            cwd="/tmp",
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        assert proc.returncode != 0, (
            "presence check on the clause-deleted copy exited 0\n"
            f"stdout: {proc.stdout}\nstderr: {proc.stderr}"
        )
        assert "clause line" in proc.stderr, proc.stderr
        assert src.read_bytes() == original
        assert _stat_fingerprint(config) == config_before
    finally:
        shutil.rmtree(mutant_root, ignore_errors=True)
        assert src.read_bytes() == original
        assert _stat_fingerprint(config) == config_before
