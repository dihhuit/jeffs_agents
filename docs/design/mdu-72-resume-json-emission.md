# MDU-72 — resume.json sidecar emission (design)

**Date:** 2026-12-03 · **Repos:** base `open-agent-definitions` (public) + overlay `opencode_agents` (personal) · **Commits:** two, three-file rule (§D8).

**Files surveyed for this design** (auditable read surface; line numbers are current HEAD):
`prompts/orchestrator.md` (full), `grok/agents/orchestrator.md` (full), `../opencode_agents/grok/agents/grokestrator.md` (full), `scripts/lib/resume_block.py` (full), `tests/test_mdu_34_resume_block.py` (full), `../opencode_agents/tests/test_mdu_71_trio_fold.py` (full), `evals/golden/cases.json` (full), `evals/README.md:110-217`, `docs/resume-block.md` (full), `../opencode_agents/scripts/build.sh` (full), `../opencode_agents/scripts/lib/prompt_regression.py:1-30`, `scripts/lib/prompt_regression.py` (grep of exit paths), `../opencode_agents/scripts/deploy.sh:68-69` (grep), `.gitignore` (both repos, full), `tests/conftest.py` (full), `../opencode_agents/overlays/manifest.json` (grep for `grokestrator` — no entry), repo-wide grep for `resume.json` (no existing uses).

## What done looks like

One new clause (identical bytes, §D2) sits in all three orchestrator mirrors between the fenced resume-block template and the "Emit-strict is emission-only" paragraph: base `prompts/orchestrator.md` (insert after fence closing at L53, before L55), base `grok/agents/orchestrator.md` (after L60, before L62), overlay `grok/agents/grokestrator.md` (after L60, before L62). `scripts/lib/resume_block.py validate` accepts an existing `.json` file (as today) **and** inline JSON text, with missing/unreadable file moved to exit 2 (§D4). `docs/resume-block.md` gains a prose-only sidecar section (no new fence). Base adds `tests/test_mdu_72_resume_json.py` and updates one MDU-34 pin (`test_ac_3e_missing_fixture_exits_one` → exit 2); overlay adds `tests/test_mdu_72_resume_json_overlay.py` and commits the regenerated `build/` tree. Verdict format: implementer reports `python3 -m pytest tests/ -q` green in base, `./build.sh` + overlay pin tests green, prompt-regression snapshot/diff clean, then two commits per §D8. **No `.gitignore` is touched in either repo, and `evals/golden/baseline.json` is not refreshed** (AC-4, AC-7).

## D1. User-ruled semantics (scope)

At every resume-block emission, the orchestrator also writes the identical JSON object, unfenced, to `resume.json` in the project directory (session cwd). Each emission replaces the file wholesale. The file is left untracked — no commit, no `git add`, no `.gitignore` entry, no manifest `artifacts` entry. The fenced block in the reply remains canonical; `resume.json` is a convenience copy a next session can read without pasting.

**Non-goals:** no change to gate input recognition (emit-strict stays emission-only); no change to the canonical shape or its 11 keys; no new mandatory per-stop shell command (the clause adds a file write, not a validator invocation); no cleanup/rotation of stale `resume.json` files (overwrite is the only lifecycle); no change to `.agents/memory/` checkpoints (they keep their own shape, `docs/resume-block.md:141-144`).

## D2. The clause (byte authority)

Insert this exact text as a new paragraph between the fenced template and the "Emit-strict" paragraph in each of the three mirrors. Identical bytes in all three:

```markdown
At every resume-block emission — the session-boundary stop, the cache-miss
stop, a checkpoint park — also write that same JSON object, unfenced, to
`resume.json` in the project directory (the session's cwd, not the
agent-definitions repo), replacing the file wholesale on every emission. Leave
`resume.json` untracked: never `git add`, commit, or list it in a run
manifest's committed artifacts, and do not edit any `.gitignore` for it. It is
a convenience copy for the next session to read or paste; the fenced block in
your reply remains the canonical emission.
```

Three sentences, covering (a) emission scope + same object + unfenced + cwd + overwrite, (b) wholesale replacement, (c) untracked / never added / never committed / never in manifest artifacts / no `.gitignore` edit, (d) convenience copy vs. canonical reply block. The enumeration is illustrative, not exhaustive: the invariant is "every resume-block emission", so a future fourth emission site inherits the sidecar write automatically without another mirror edit.

Insertion anchors (current line numbers; both shift down by the insertion):

| Mirror | Anchor paragraph | Fence closes | "Emit-strict" paragraph |
| --- | --- | --- | --- |
| `prompts/orchestrator.md` | L31 | L53 | L55 |
| `grok/agents/orchestrator.md` | L38 | L60 | L62 |
| `../opencode_agents/grok/agents/grokestrator.md` | L38 | L60 | L62 |

**Why one clause at the anchor, not three site edits:** all emission instructions funnel through "the resume block you write" defined at the anchor (each mirror's L31/L38/L38). Editing each stop site would trip the diff-minimal principle and drift byte-identity. MDU-34's tests slice this region (`tests/test_mdu_34_resume_block.py:100-109` — anchor → "Emit-strict" → first ```json fence); inserting *after* the fence keeps `_resume_fence_raw`, `test_ac_1a`, and `test_ac_2d` passing untouched.

**Dogfooding note for the implementer:** while MDU-72 is in flight, the deployed mirrors do not yet carry the clause; it takes effect for orchestrator sessions after the overlay `./deploy.sh --force`. Do not expect this MDU's own stops to produce `resume.json`.

## D3. Emission coverage (verified sites)

The clause's "at every resume-block emission" covers all existing emission instructions with zero site edits:

| Emission site | `prompts/orchestrator.md` | `grok/agents/orchestrator.md` | `grokestrator.md` |
| --- | --- | --- | --- |
| Session-boundary stop ("paste the resume block you just wrote") | L25 | L32 | L32 |
| Cache-miss stop ("plus a filled resume block") | L84 | L91 | L91 |
| Checkpoint park (30-min forced checkpoint; memory entry "mirroring the resume block you give the user") | L12 + L247 | L19 + L245 | L18 + L189 |

A repo-wide grep for `resume.json` across both repos finds no existing uses (only the workspace `AGENTS.md` backlog note), so the name is unclaimed. The untracked rule means the file shows up in `git status` of whatever repo is the cwd — that visible-but-untracked state is the intended design, not an omission.

## D4. Validator change (`scripts/lib/resume_block.py`)

**Decision: yes, extend it.** The orchestrator needs to verify the emitted `resume.json` with the same validator; path mode already exists (`validate_file`, L131-150) but the CLI hard-treats the arg as a path (L173-179). Inline support also lets an orchestrator validate the exact fenced reply text without a temp file. Minimal change:

1. **Disambiguation ladder** in the `validate` branch of `main()` (L177-194):
   - `Path(arg).is_file()` → file mode (all existing behavior preserved).
   - else if `json.loads(arg)` succeeds → inline mode.
   - else → path mode as fallback (missing/unreadable → exit 2). A filesystem path never parses as JSON, so the ladder is deterministic. Known edge: a file literally named like a JSON scalar (e.g. `42`) loses to inline mode; acceptable and documented here.
2. **New statuses:** `load_and_validate(path) -> tuple[str, list[str]]` returning `ok | invalid | operational`, and `validate_text(text)` with the same signature (JSON decode failure → `invalid` + the existing `READ_PERMISSIVE_NOTE`). Keep `validate_file` as a thin wrapper (`ok ⇔ status == "ok"`) for API stability; it has no other callers (grep: only `main()` at L179 and design/test references; `run_ledger.py:208` is a different module's function).
3. **Exit-code migration (user-ruled):** operational failures move from exit 1 to exit **2**, matching the repo's standing convention (secret gate, prompt-regression gate: exit 2 = operational, escalate; not a validation verdict).

| Input | Old exit | New exit | Output marker |
| --- | --- | --- | --- |
| Canonical fixture file | 0 | 0 | `[ok] <path> is a canonical resume block` (unchanged) |
| Shape violation / non-JSON file content / top-level not object | 1 | 1 | `[fail]` + reasons (unchanged, keeps read-permissive note) |
| **Missing** file (incl. non-path-shaped arg falling back) | 1 | **2** | `[error] <arg>` + `- resume block not found: <arg>` |
| Unreadable (OSError) / not utf-8 | 1 | **2** | `[error]` + reason |
| Inline JSON, canonical | n/a | 0 | `[ok] inline JSON is a canonical resume block` |
| Inline JSON, violating | n/a | 1 | `[fail] inline JSON:` + reasons |
| No subcommand / argparse usage error | 2 | 2 | unchanged (`test_ac_3f` pin, `tests/test_mdu_34_resume_block.py:365-368`) |

All output stays on stdout (consistent with current `[fail]` prints). Keep the `resume block not found:` reason phrase byte-identical so the MDU-34 assertion substring survives.

**Contract churn this causes (intentional, list in the implement brief):**
- `tests/test_mdu_34_resume_block.py:357-362` `test_ac_3e_missing_fixture_exits_one` → rename to `..._exits_two`, assert exit 2, `"resume block not found"` still present, plus the new `[error]` marker.
- `docs/resume-block.md` validator section (L121-139): update the exit table (exit 1 drops "unreadable file"; exit 2 gains "missing/unreadable fixture (operational)"), document inline mode and the `[error]` marker.
- Module docstring usage line (`resume_block.py:20-22`) → `validate <fixture-or-inline-JSON>`.

## D5. `.gitignore` decision — untouched

The user said "left untracked"; the most conservative reading is adopted wholesale: **no `.gitignore` edit in either repo** (base `.gitignore:1-5` and overlay `.gitignore:1-3` keep no `resume.json` entry), no cleanup scripts, no rotation. Rationale: a `.gitignore` entry would itself be a committed policy change the user did not ask for, and untracked-but-visible in `git status` keeps the sidecar's presence honest. Lifting this requires a new user ruling; both test suites pin it (AC-4).

## D6. Overlay build & deploy flow (verified)

- `grokestrator.md` is a **root overlay** `grok/agents/` file (full-file copy, not snippet-merged; no `overlays/manifest.json` entry exists for it). It flows via `sync_root_additions` (`opencode_agents/scripts/build.sh:84-93`): copied into `build/grok/agents/grokestrator.md` only because the base layer has no same-named file, then global snippets are appended (`apply_overlays_to_file`). The clause survives the append untouched — pin count stays exactly 1 in the build copy.
- The generated Claude mirror **derives from the merged OpenCode prompts**, not from grokestrator: `build_claude_agents` (`build.sh:62-66`) regenerates `build/claude/agents/` from merged `build/opencode.json` + `build/prompts/`, which include the base `prompts/orchestrator.md` after the base commit. So the clause lands in the Claude-generated `orchestrator.md` mirror under `build/claude/agents/` **automatically — no separate Claude edit, ever hand-edit `build/claude/`**.
- Overlay `build/` is tracked (overlay `.gitignore` omits it) → the overlay commit carries the regenerated tree. Base `build/` is gitignored (base `.gitignore:1`) → the base commit carries no build output, and base tests must pass on a clean clone **without** build pins.
- Deploy: `opencode_agents/scripts/deploy.sh:68` installs built Grok agents to `~/.grok/agents/`; OpenCode prompts to `~/.config/opencode/`, Claude subagents to `~/.claude/agents/`. AC-5 greps the installed copies after `./deploy.sh --force`.
- Overlay prompt-regression gate is a **delegating wrapper** (`opencode_agents/scripts/lib/prompt_regression.py:1-23`) that re-execs the base gate with the base tree as root. It protects base source prompts; `grokestrator.md` itself is protected by the overlay pin tests (this design), not by golden cases. Run it anyway per the mirror clause — it must be green given the base commit landed first.

## D7. Test plan

House style: MDU-34 for base (`tests/test_mdu_34_resume_block.py:89-97` conditional-overlay `_all_mirrors()` + skipif), MDU-71 for overlay (`tests/test_mdu_71_trio_fold.py`: exact-line counts, guarded roots, `MDU*_TEST_ROOT` mutation override, build pins, byte-authority cross-check against the base sibling with `needs_base` skipif).

**Base — new `tests/test_mdu_72_resume_json.py`:**
1. **Presence + byte parity:** the §D2 clause appears exactly once per mirror (`text.count(CLAUSE) == 1`), parametrized over both base mirrors plus the overlay sibling when present (skipif `../opencode_agents` absent).
2. **Ordering:** anchor < fence-close < clause < "Emit-strict is emission-only" index chain per mirror.
3. **Cross-mirror byte identity:** clause bytes extracted from `prompts/orchestrator.md` equal the bytes in `grok/agents/orchestrator.md` and, when present, `grokestrator.md`.
4. **File-path mode (AC-2):** canonical block written to a tmp `resume.json` → `main(["validate", str(path)]) == 0`.
5. **Overwrite semantics (AC-3):** write a second, different canonical block to the same path → exit 0 again, and file content equals the second emission exactly (no merge/append).
6. **Inline mode:** `main(["validate", json.dumps(block)]) == 0`; violating inline JSON → exit 1 with the expected reason; arg that is neither file nor JSON → exit 2 with `resume block not found`.
7. **Untracked pin (AC-4):** base `.gitignore` contains no `resume.json` entry, and the clause text contains "untracked".
8. **MDU-34 churn:** update `test_ac_3e_missing_fixture_exits_one` per §D4.

**Overlay — new `tests/test_mdu_72_resume_json_overlay.py`:**
1. **Source pin:** clause exactly once in `grok/agents/grokestrator.md`, same ordering chain; `MDU72_TEST_ROOT` env overrides reads of that one file for mutation rounds (MDU-71 `_guarded` pattern); build/base reads always real.
2. **Byte authority:** the test module's clause constant must equal the base sibling mirrors' bytes when the sibling exists (`needs_base` skipif) — no second byte copy with authority.
3. **Build pins:** clause once in `build/grok/agents/grokestrator.md`, `build/prompts/orchestrator.md`, and the Claude-generated `orchestrator.md` mirror under `build/claude/agents/` (the last proves Claude inheritance).
4. **Untracked pin:** overlay `.gitignore` contains no `resume.json` entry.

**Acceptance grep hit list (run from base root after implement; one hit per file, `grep -c`):**
from the base root: `grep -c "At every resume-block emission" prompts/orchestrator.md grok/agents/orchestrator.md`; from the overlay repo: `grep -c "At every resume-block emission" grok/agents/grokestrator.md build/grok/agents/grokestrator.md build/prompts/orchestrator.md build/claude/agents/*.md` → `1` on every line; and after `./deploy.sh --force`, the same count is 1 in `~/.grok/agents/grokestrator.md` and the installed OpenCode `orchestrator.md` prompt.

## D8. Gates & commits

**Base commit (first, per cross-repo change order):** mirrors ×2 + `scripts/lib/resume_block.py` + `tests/test_mdu_34_resume_block.py` (one pin update) + `tests/test_mdu_72_resume_json.py` + `docs/resume-block.md` + this design doc. Gates: `timeout 60 python3 scripts/lib/secret_scan.py --staged` → 0; `timeout 60 python3 scripts/lib/prompt_regression.py gate` → 0. **Expected green:** the seven golden cases — six targeting the orchestrator mirrors, one pinning just-code (`evals/golden/cases.json:4-81`) — are ordered traces of markers (secret-gate order, run-ledger order, responsibilities loop, prompt-regression clause) — none of those markers move, and the insertion sits in the session-boundary emission region no case traces. Run the snapshot/diff protocol anyway (`evals/README.md:137-191`): snapshot before → edit → snapshot after → `diff`, snapshots under `/tmp/opencode/mdu-72/`. If red: revert/fix the hunk, never weaken a case, never refresh the baseline (AC-7: no golden case is added or changed by this MDU; pin tests already enforce presence/ordering/bytes more strictly than a 3-marker trace would — a golden case can ride a later MDU if wanted).

**Overlay commit (second):** `grok/agents/grokestrator.md` + `tests/test_mdu_72_resume_json_overlay.py` + regenerated `build/` tree (tracked) + any README/resume-note updates. `./build.sh` first (runs the base validator, `build.sh:123`). Secret gate: the overlay has no `secret_scan.py` — apply the `secret-scrub` skill checklist to the staged diff manually (fallback, never skipped silently). Prompt-regression: the wrapper gate runs against the base tree — green because the base commit landed first; grokestrator's protection is the pin tests.

Deploy from the overlay after both commits: `./deploy.sh` (dry run), then `--force` — never deploy the base by itself (it would wipe personal agents).

**Manifest artifacts lists** include the design doc, mirrors, validator, tests, docs — and never `resume.json` (the clause itself forbids it; the orchestrator's own MDU-72 `runs/` manifest must honor this).

## D9. Acceptance criteria

- **AC-1** Clause present exactly once per mirror, byte-identical across all three, at the §D2 anchor position. Pin tests green in both repos.
- **AC-2** `resume_block.py validate` accepts a path to a real emission sample (exit 0) and inline JSON; disambiguation ladder per §D4.
- **AC-3** Overwrite semantics: a second wholesale emission re-validates (exit 0) and file content equals the latest emission exactly.
- **AC-4** Untracked semantics pinned: clause states never-add/never-commit/never-manifest/no-`.gitignore`-edit; both repos' `.gitignore` untouched (no `resume.json` entry).
- **AC-5** Overlay `./build.sh` output carries the clause in `build/grok/agents/grokestrator.md`, `build/prompts/orchestrator.md`, and the Claude-generated `orchestrator.md` mirror under `build/claude/agents/`; after `./deploy.sh --force`, installed `~/.grok/agents/grokestrator.md` and the installed OpenCode orchestrator prompt carry it.
- **AC-6** Prompt-regression snapshot/diff protocol run; `gate` exit 0 pre-commit in both repos.
- **AC-7** `evals/golden/baseline.json` NOT refreshed; no golden case changed.
- **AC-8** Validator exit migration: missing/unreadable fixture exits 2 with `[error]`; updated MDU-34 pin passes; `docs/resume-block.md` exit table updated.
- **AC-9** `python3 -m pytest tests/ -q` green in base (clean clone, no build dependency); overlay pin tests green after `./build.sh`.

## D10. Delegation notes

No model ids are pinned by this design — phase agents follow the orchestrator's standing model-selection table (`prompts/orchestrator.md:155-189`), so no live model probe is required at hand-off. Suggested tiering only: implement + tests are routine wording/tooling work (budget/mid coder + budget test agent); QA standard; no production code beyond the validator CLI branch, so a standard code-review pass suffices. The clause constant in §D2 is the single byte authority — implementers copy it verbatim, tests import or re-declare it with a cross-check, never reword it.

## Open questions

None blocking. Two deferred-by-design items, both requiring a new user ruling if revisited later: (1) adding a golden case for the clause (deliberately skipped, AC-7); (2) any `.gitignore` or cleanup policy for `resume.json` (deliberately untouched, D5).
