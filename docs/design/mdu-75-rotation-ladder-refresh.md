# MDU-75 design — refresh the rotation-ladder + role-table model lists (dead glm-5.2 / kimi-k2.7-code sweep)

Status: design complete, ready for implement. Date: 2026-12-04.
Owner path note: `$WORKSPACE` below means the local workspace root that contains
both repos (`open-agent-definitions` = base, `opencode_agents` = overlay). All
other paths are repo-relative.

## 0. Scope — files surveyed (reads only; grep beyond this list)

Base repo (`$WORKSPACE/open-agent-definitions`):

- FEATURE_BACKLOG.md — MDU-75 row L685–720 (plus MDU-32/59/73 rows via grep)
- prompts/orchestrator.md — L150–270 (role table L172–198, ladder L206, dispatch clause L261)
- grok/agents/orchestrator.md — L195–267 (ladder L210, dispatch clause L259)
- skills/mdu-lifecycle/SKILL.md — L18–47 (model-tier table L28–37)
- docs/fallback-ladder.md — full (block fence, live list, dead list, maintenance procedure)
- evals/README.md — L108–192 (prompt change protocol + gate 5)
- pi/README.md — L48–77 (golden refresh checklist)
- tests/test_mdu_41_fallback_ladder.py — full
- tests/test_mdu_59_dispatch_truth.py — full
- tests/test_mdu_40_paid_default.py — L140–234
- tests/test_mdu_38_model_probe.py — L330–354, L555–579
- tests/test_mdu_42_grok_xai.py — L15–54
- tests/fixtures/pi_golden/prompts/orchestrator.md — grep hits only (L240, L289)
- .gitignore — full (`build/`, `/runs/`, `evals/results/`, `config/model-probe-report.json` ignored)
- greps: dead ids in scripts/ (0 hits), config/ (2 commented rows), opencode.json
  (0 hits, MDU-73 verified), evals/golden/ (0 hits for the swept ids and
  "rotation list"), evals/tasks/05-fallback-ladder/ (0 hits), full-tree both
  repos; "[Ss]even" in tests/ of both repos

Overlay repo (`$WORKSPACE/opencode_agents`):

- grok/agents/grokestrator.md — L130–212 (role lines L148–154, ladder L160, dispatch L203)
- tests/test_mdu_41_overlay_fallback_ladder.py — L1–90
- tests/test_mdu_40_overlay_paid_default.py — L30–168 (LIVE_OK_MODELS def + single use at L104)
- tests/test_mdu_42_grok_xai.py — L90–119
- .gitignore — full (build/ NOT ignored → tracked), scripts/lib/prompt_regression.py exists

Evidence (design-time, per the architect probe rule and apply-now 20261202-1):

- runs/mdu-75-rotation-ladder-refresh/probe-evidence.md (2026-12-04T01:33Z):
  glm-5.3, deepseek-v4.1-flash, mimo-v2.6-flash, mimo-v2.6-pro all returned
  exact `OK`; glm-5.3-flash live by construction (the orchestrator runs on it).
- Dead: glm-5.2 and kimi-k2.7-code both returned `Model unavailable`
  (2026-12-02 probe evidence, MDU-73).

## 1. Trigger and mapping

MDU-73 retargeted the configs (opencode.json verified clean today); the live
prompt surfaces still name the dead ids, so a ladder rotation or a
table-following dispatch now first-tries a dead model. Sweep every live surface
with the MDU-73 mapping, keeping the ladder block byte-identical across its
three mirrors:

| Role | Old id | New id |
| --- | --- | --- |
| just-code-mid | kimi-k2.7-code | mimo-v2.6-pro |
| just-code-pro | glm-5.2 | glm-5.3 |
| test-agent-pro | kimi-k2.7-code | mimo-v2.6-pro |
| code-reviewer-pro | glm-5.2 | glm-5.3 |
| architect | glm-5.2 | glm-5.3 |
| architect-premium | glm-5.2 | glm-5.3 |
| devops-pro | glm-5.2 | glm-5.3 |
| qa-pro | kimi-k2.7-code | mimo-v2.6-pro |
| ui-ux-designer-pro | kimi-k2.7-code | mimo-v2.6-pro |

## 2. Design rulings

**D1 — New rotation list (Q1).** The old seven-id list minus the two dead ids,
order preserved (alphabetical):

- OLD: `deepseek-v4.1-flash, glm-5.2, glm-5.3, glm-5.3-flash, kimi-k2.7-code, mimo-v2.6-flash, mimo-v2.6-pro`
- NEW: `deepseek-v4.1-flash, glm-5.3, glm-5.3-flash, mimo-v2.6-flash, mimo-v2.6-pro`

Five ids, each with live evidence (D-0 evidence block). The surrounding sentence
is byte-unchanged; only the comma list swaps. Carriers of this list (all must
receive the identical substring): base prompts/orchestrator.md L206, base
grok/agents/orchestrator.md L210, overlay grok/agents/grokestrator.md L160,
docs/fallback-ladder.md L26 (fenced block), LADDER_BLOCK in both mdu-41 test
files, the pi golden (regenerated), and the regenerated build copies.

**D2 — Role-table values (Q2).** Id-for-id per the §1 mapping, mirroring
opencode.json exactly. The tier labels (`Go mid`, `Go premium`, `Go top-tier`)
STAY unchanged: the parenthetical is (role cost rung, model id), not a model
family label — precedent inside the same table: kimi-k2.7-code was already
labeled `Go mid` on just-code-mid and `Go premium` on the three pro roles.
Relabeling tiers is out of scope. Census corrections from the audit reads (the
census undercounted): skills/mdu-lifecycle/SKILL.md has glm-5.2 ×5 (not ×4);
grokestrator has glm-5.2 ×7 (not ×6). The per-line hit list in §3 is
authoritative.

**D3 — Dispatch-truth clause example (Q3).** UPDATE, do not freeze. The clause
is a live instruction, and its example must be true: bare `architect` resolves
to `opencode-go/glm-5.3` in the OpenCode harness since MDU-73. AC-2 lists
prompts/ and grok/agents/ as live surfaces that must not pin dead ids, and
docs/fallback-ladder.md L72–73 states the repo convention: "The mirrors must
never name it: a dead id in a prompt invites an LLM to spawn it." Freezing is
for records (docs/model-registry.md), not for instructions.

Pin-test consequence (verified by reading the test):
tests/test_mdu_59_dispatch_truth.py needs NO text change. Its pinned fragments
are id-agnostic — CLAUSE_MARKER ("Dispatch statements must name harness + agent
id + resolved model explicitly") and CLAUSE_SECOND_FRAGMENT ("never refer to a
dispatched agent by a bare role name"). Neither names a model. The clause edit
keeps both fragments intact, so the pin stays green through the swap; the
dead-id protection for the clause moves to the new sweep pin (§6). The
same-cycle pin rule is satisfied vacuously for that file.

**D4 — Test-hit classification (Q4).**

| Test hit | Class | Action |
| --- | --- | --- |
| base tests/test_mdu_41_fallback_ladder.py (L17, L61, L87–96) | live pin | update same cycle (§6.1) |
| overlay tests/test_mdu_41_overlay_fallback_ladder.py (L45, L57–66) | live pin | update same cycle (§6.1) |
| base tests/test_mdu_59_dispatch_truth.py | id-agnostic pin | no change (D3) |
| base tests/test_mdu_40_paid_default.py (6 hits) | synthetic fixture | leave — tmp_path configs exercising validator/probe-gate logic; the id is an arbitrary paid-prefix token |
| base tests/test_mdu_38_model_probe.py (3 hits) | synthetic fixture | leave — tmp_path remap/hash + warn-only config; arbitrary token |
| base tests/test_mdu_42_grok_xai.py (L29) | synthetic fixture | leave — GO_MODEL constant is an arbitrary non-xai token for the xai-prefix gate |
| overlay tests/test_mdu_42_grok_xai.py (L105) | synthetic fixture | leave — same class: synthetic non-xai agent in a tmp config |
| overlay tests/test_mdu_40_overlay_paid_default.py (L51–61) | stale liveness census | UPDATE — LIVE_OK_MODELS claims "probed live-OK" and currently lists two dead ids; single use site (membership allowlist, L104), so removal is safe (§6.1) |
| base tests/fixtures/pi_golden/prompts/orchestrator.md (L240, L289) | generated golden | regenerate via build + copy (§5) |
| both build trees | generated | regenerate via build scripts (§5) |

**D5 — docs/fallback-ladder.md (Q5).** More than the list swap — four edits:
(1) the fenced block list (D1); (2) the live-list section: "Seven ids … as of
2026-10-30" becomes five ids as of 2026-12-04, the two dead rows drop, the five
surviving rows carry the MDU-75 probe evidence, and the artefact sentence is
updated; (3) the dead-list paragraph gains the two new dead ids with dates and
the MDU-73/75 record — REQUIRED, because extending DEAD_MODEL_IDS in the mdu-41
tests makes `test_docs_dead_list_and_live_list` assert each dead id appears in
backticks in this document; (4) nothing else — section headings, decision table,
worked example, and maintenance procedure are pinned by test_mdu_41 and stay.

**D6 — Absence-pin shape (Q6, pin form).** Per the wording-sweep rule
(orchestrator clause "Wording/term sweeps"): the new sweep tests walk the repo
tree minus a documented exclusion set and FAIL on any remaining live hit,
printing file:line — never a file count. Exclusions are module constants with
reasons, mirroring §4. This makes future files that name a dead id red on
arrival.

## 3. Exact edits (old → new)

### 3.1 The ladder rotation sentence — byte-identical everywhere

In each carrier, replace exactly this substring and nothing else on the line:

- OLD: `rotation list: deepseek-v4.1-flash, glm-5.2, glm-5.3, glm-5.3-flash, kimi-k2.7-code, mimo-v2.6-flash, mimo-v2.6-pro.`
- NEW: `rotation list: deepseek-v4.1-flash, glm-5.3, glm-5.3-flash, mimo-v2.6-flash, mimo-v2.6-pro.`

Carriers (source): base prompts/orchestrator.md L206; base
grok/agents/orchestrator.md L210; overlay grok/agents/grokestrator.md L160;
docs/fallback-ladder.md L26 (inside the fenced block). Carriers (tests):
LADDER_BLOCK string in base tests/test_mdu_41_fallback_ladder.py L61 and
overlay tests/test_mdu_41_overlay_fallback_ladder.py L45 — same substring
inside the string literal. Carriers (generated): pi golden + build trees via
§5, never hand-edited.

### 3.2 The dispatch-truth example — byte-identical across the three mirrors

Replace exactly:

- OLD: `(bare \`architect\` is \`opencode-go/glm-5.2\` in the OpenCode harness and grok-4.7-family in the Grok harness)`
- NEW: `(bare \`architect\` is \`opencode-go/glm-5.3\` in the OpenCode harness and grok-4.7-family in the Grok harness)`

Carriers (source): base prompts/orchestrator.md L261; base
grok/agents/orchestrator.md L259; overlay grok/agents/grokestrator.md L203.
Generated carriers regenerate (§5). test_mdu_59 needs no change (D3).

### 3.3 Base prompts/orchestrator.md — role table (labels unchanged, D2)

Full new lines (L172–198 region; only the ids change):

```markdown
- `just-code-mid` — complex feature implementation needing deeper reasoning (Go mid, mimo-v2.6-pro)
- `just-code-pro` — architecture-sensitive code, refactoring, performance-critical (Go premium, glm-5.3)
- `test-agent-pro` — security tests, deep coverage analysis (Go premium, mimo-v2.6-pro)
- `code-reviewer-pro` — deep security audit, architecture review (Go premium, glm-5.3)
- `architect` — design docs, API specs, component design (Go premium, glm-5.3)
- `architect-premium` — complex system architecture, ADRs, trade-off analysis (Go top-tier, glm-5.3)
- `devops-pro` — complex multi-service deploys, IaC, cloud architecture (Go premium, glm-5.3)
- `qa-pro` — thorough regression, edge case validation (Go premium, mimo-v2.6-pro)
- `ui-ux-designer-pro` — polished production UI with design systems (Go premium, mimo-v2.6-pro)
```

### 3.4 Overlay grok/agents/grokestrator.md — role lines (L148–154)

Full new lines (Go roles only; grok-* roles unchanged):

```markdown
  - Coding: `just-code` (Go deepseek-v4.1-flash), `just-code-mid` (Go mimo-v2.6-pro), `just-code-pro` (Go glm-5.3), `grok-just-code` (grok-4.5), `grok-just-code-mid` (grok-4.7)
  - Testing: `test-agent` (Go deepseek-v4.1-flash), `test-agent-pro` (Go mimo-v2.6-pro), `grok-test-agent` (grok-4.5), `grok-test-agent-pro` (grok-4.7)
  - Review: `code-reviewer` (Go mimo-v2.6-flash), `code-reviewer-pro` (Go glm-5.3), `grok-code-reviewer` (grok-4.5), `grok-code-reviewer-pro` (grok-4.7)
  - Architecture: `architect` (Go glm-5.3), `architect-premium` (Go glm-5.3), `grok-architect` (grok-4.7), `grok-architect-premium` (grok-4.7)
  - DevOps: `devops` (Go mimo-v2.6-flash), `devops-pro` (Go glm-5.3), `grok-devops` (grok-4.5), `grok-devops-pro` (grok-4.7)
  - QA: `qa` (Go mimo-v2.6-flash), `qa-pro` (Go mimo-v2.6-pro), `grok-qa` (grok-4.5), `grok-qa-pro` (grok-4.7)
  - UI/UX: `ui-ux-designer` (Go mimo-v2.6-flash), `ui-ux-designer-pro` (Go mimo-v2.6-pro), `grok-ui-ux-designer` (grok-4.5), `grok-ui-ux-designer-pro` (grok-4.7)
```

### 3.5 Base skills/mdu-lifecycle/SKILL.md — model-tier table (L30–36)

Full new rows:

```markdown
| Coding | just-code (deepseek-v4.1-flash) | just-code-mid (mimo-v2.6-pro) | just-code-pro (glm-5.3) |
| Testing | test-agent (deepseek-v4.1-flash) | test-agent-mid (mimo-v2.6-flash) | test-agent-pro (mimo-v2.6-pro) |
| Review | code-reviewer (mimo-v2.6-flash) | — | code-reviewer-pro (glm-5.3) |
| Architecture | architect (glm-5.3) | — | architect-premium (glm-5.3) |
| DevOps | devops (mimo-v2.6-flash) | — | devops-pro (glm-5.3) |
| QA | qa (mimo-v2.6-flash) | — | qa-pro (mimo-v2.6-pro) |
| UI/UX | ui-ux-designer (mimo-v2.6-flash) | — | ui-ux-designer-pro (mimo-v2.6-pro) |
```

### 3.6 Base docs/fallback-ladder.md

1. Fenced block L26 — the D1 substring swap.
2. Live-list section (L54–67). OLD opening: "Seven ids, all `opencode-go/*`,
   all answering live as of 2026-10-30:". NEW opening: "Five ids, all
   `opencode-go/*`, all answering live as of 2026-12-04:". New table:

   ```markdown
   | Model | Verified by |
   | --- | --- |
   | deepseek-v4.1-flash | MDU-75 design-time probe, 2026-12-04T01:33Z, exact `OK` |
   | glm-5.3 | MDU-75 design-time probe, 2026-12-04T01:33Z, exact `OK` |
   | glm-5.3-flash | live by construction — this repo's orchestrator runs on it (MDU-75) |
   | mimo-v2.6-flash | MDU-75 design-time probe, 2026-12-04T01:33Z, exact `OK` |
   | mimo-v2.6-pro | MDU-75 design-time probe, 2026-12-04T01:33Z, exact `OK` |
   ```

   Artefact sentence (L66–67). OLD: "Probe artefacts: the base
   `config/model-probe-report.json` and the overlay census test's live-ok set."
   NEW: "Probe artefacts: the MDU-75 probe evidence
   (`runs/mdu-75-rotation-ladder-refresh/probe-evidence.md`, local and
   gitignored, recorded in the run manifest) and the overlay census test's
   live-ok set; the base probe report regenerates at the deploy probe gate."
3. Dead-list paragraph (L69–73). Keep the existing mimo-v2.5 sentence, then
   append: "`glm-5.2` and `kimi-k2.7-code` died upstream on 2026-12-02 (both
   returned `Model unavailable`; configs retargeted by MDU-73 to `glm-5.3` and
   `mimo-v2.6-pro`, live prompt surfaces swept by MDU-75)." The closing
   sentences ("A dead id belongs in *this* document only. The mirrors must
   never name it…") stay verbatim — they now cover three ids.

### 3.7 Base FEATURE_BACKLOG.md — MDU-75 row status (commit-phase hygiene)

L710: `- **Status:** Open — queue head (2026-12-03, user picked it ahead of
MDU-74 in a fresh session)` → `- **Status:** Done — 2026-12-04 (live surfaces
swept per this design; both repos committed, base first)`. The row's other
dead-id mentions are historical description and stay.

## 4. Excluded surfaces — census classification (AC-1)

Excluded from the sweep, each with its reason. These are also the exclusion
constants of the new sweep tests (D6).

Base repo:

| Surface | Reason |
| --- | --- |
| docs/model-registry.md | Historical: MDU-32 cost audit (2026-10-24) + the MDU-73 retarget record table; documents the mapping, does not pin it live |
| docs/opencode-v2.md | mdu-32-era migration history (deepseek-v4-pro → glm-5.2 record) |
| docs/design/ | Prior MDU design docs, historical (including this doc, which names the ids by necessity) |
| FEATURE_BACKLOG.md | Past MDU rows are append-only history; only the MDU-75 status flips (§3.7) |
| .agents/memory/ | Append-only memory (mdu-62 gotcha: never edit existing entries) |
| agent-improvements.md | Introspector run log, historical |
| config/model-registry.txt (L9, L19) | Commented dead rows are the mdu-43 convention |
| config/model-probe-report.json | Generated probe artefact, gitignored; regenerates at the deploy probe gate |
| skills/session-introspect/scripts/session_signals.py | FLAGSHIP_MODELS keeps glm-5.2 for historical run-data classification, with the dated mdu-73 comment (deliberate) |
| skills/session-introspect/SKILL.md | Explains the MDU-73 retarget ("retarget from glm-5.2"), not a live pin |
| build/skills/session-introspect/ (whole generated subtree incl. scripts/session_signals.py and SKILL.md) | Generated copies of the frozen-historical base skill (same reasons as the base rows); stage_source_tree copies skills/ wholesale into the base build/, so §6.2.6 needs this row. Added at implement phase (walk-satisfiability gap) |
| runs/ | Gitignored run artefacts (probe evidence + manifest live here, local only) |
| build/ (base) | Generated, gitignored; regenerated before deploy — freshness enforced by §5 + §7, not by a tracked pin |
| docs/fallback-ladder.md | The one live doc allowed to name dead ids — ONLY in its dead-list region; the fenced block and the live-list section must stay clean (scoped pin §6.2.2). Added at implement phase (census-classification gap: the walk needs this row to be satisfiable) |
| tests/test_mdu_40_paid_default.py, tests/test_mdu_38_model_probe.py, tests/test_mdu_42_grok_xai.py | Synthetic tmp_path fixtures; the ids are arbitrary paid/non-xai tokens (D4) |
| tests/test_mdu_41_fallback_ladder.py, tests/test_mdu_59_dispatch_truth.py, tests/test_mdu_75_dead_model_sweep.py | Pin constants: they name dead ids to assert their absence |

Overlay repo:

| Surface | Reason |
| --- | --- |
| grok/agents/grokestrator.md + tracked build/ copies of it and the orchestrator mirrors | LIVE — swept (§3.2, §3.4) and regenerated (§5) |
| build/skills/session-introspect/ (whole generated subtree incl. scripts/session_signals.py and SKILL.md) | Generated copies of the frozen-historical base skill (same reasons as the base rows); also generated Claude/skill copies derived from excluded base sources. Added at implement phase (walk-satisfiability gap) |
| agent-improvements.md | Introspector run log, historical |
| runs/, .agents/ | Gitignored / append-only |
| tests/test_mdu_42_grok_xai.py | Synthetic non-xai token (D4) |
| config/model-probe-report.json | Generated, gitignored probe artefact; mirrors the base §4 row; legitimately records dead ids from gate runs. Added at overlay review round (reviewer-confirmed load-bearing) |
| tests/test_mdu_40_overlay_paid_default.py | Pin constants: RETIRED_MODEL_IDS names the dead ids to assert their absence (§6.1). Added at overlay implement phase (walk-satisfiability gap, mirrors the base pin-constants rows) |
| .ruff_cache/ | Generated cache dir, not in §4 originally; added at overlay implement phase (same class as __pycache__/.pytest_cache) |
| tests/test_mdu_41_overlay_fallback_ladder.py, tests/test_mdu_75_overlay_dead_model_sweep.py | Pin constants / self |

Verified clean (no hits, no action): base opencode.json (MDU-73), base
scripts/, evals/golden/ (cases carry none of the swept ids nor the phrase
"rotation list"), evals/tasks/05-fallback-ladder/ (driver names no model from
the list), overlay opencode.json, base/overlay session-introspect source
(frozen, unchanged).

## 5. Generated artifacts — regeneration steps (never hand-edited)

Base (after §3 source edits, before running the suites):

1. `timeout 300 ./build.sh` — refreshes the gitignored build/ tree including
   build/pi (generated from grok/agents/).
2. Diff the pi output against the golden:
   `diff -ru build/pi tests/fixtures/pi_golden` — expect EXACTLY ONE file
   differing, `prompts/orchestrator.md`, by exactly the two §3.1/§3.2 line
   changes and nothing else. Any other difference: STOP and investigate.
3. Copy the regenerated file over the golden:
   `cp build/pi/prompts/orchestrator.md tests/fixtures/pi_golden/prompts/orchestrator.md`
   — the copy IS the refresh; never type the edit into the golden.
4. Gate C check: `timeout 120 python3 -m pytest tests/test_mdu_56_pi_port.py -q`
   — green.

Overlay (AFTER the base commit is pushed, because overlay build.sh re-runs the
base build from the sibling tree):

5. `timeout 300 ./build.sh` — regenerates the TRACKED build/ copies that carry
   the swept text: the merged orchestrator prompt, the grok-orchestrator and
   grokestrator copies, the two generated Claude copies under
   build/claude/agents/, and build/skills/mdu-lifecycle/SKILL.md. These
   regenerated files are committed with the overlay commit (§8).
6. Base build/ regenerates as part of step 5's base pass; nothing under base
   build/ is committed (gitignored).

## 6. Test plan

### 6.1 Updated pins (same cycle, 20261201-1 rule)

tests/test_mdu_41_fallback_ladder.py (base):

- L61 LADDER_BLOCK — the §3.1 substring swap inside the string literal.
- L88–96 ROTATION_ALLOWED → the five-tuple, in block order:
  `deepseek-v4.1-flash, glm-5.3, glm-5.3-flash, mimo-v2.6-flash, mimo-v2.6-pro`.
- L98 DEAD_MODEL_IDS → `("mimo-v2.5", "glm-5.2", "kimi-k2.7-code")`. This one
  change turns `test_dead_and_retired_model_tokens_absent` into the mirrors'
  absence pin and makes `test_docs_dead_list_and_live_list` require both ids
  in the doc dead list (§3.6.3 supplies them).
- L17 docstring "allowed seven-model set" → "allowed five-model set"; L87
  comment "The seven verified live rotation targets" → "The five verified live
  rotation targets".

tests/test_mdu_41_overlay_fallback_ladder.py (overlay): same three constant
updates (LADDER_BLOCK L45, ROTATION_ALLOWED L57–65 → five-tuple,
DEAD_MODEL_IDS L66 → three-tuple). No "seven" wording exists in this file
(grep-verified).

tests/test_mdu_40_overlay_paid_default.py (overlay):

- LIVE_OK_MODELS (L51–61): remove `"opencode-go/glm-5.2"` and
  `"opencode-go/kimi-k2.7-code"`; update the comment to
  `#: The exact model IDs probed live-OK for this overlay (MDU-40/MDU-42/MDU-75 census).`
  Single use site is the membership assert at L104 — safe.
- RETIRED_MODEL_IDS (L76) → `("opencode-go/mimo-v2.5", "opencode-go/glm-5.2",
  "opencode-go/kimi-k2.7-code")` so `test_no_retired_model_ids` pins the dead
  ids absent from the overlay config (the fallback-ladder doc names this test
  as the config-side absence pin).

tests/test_mdu_59_dispatch_truth.py: NO change (D3 — pinned fragments are
id-agnostic; verified).

### 6.2 New pins

NEW base tests/test_mdu_75_dead_model_sweep.py — `DEAD_IDS =
("glm-5.2", "kimi-k2.7-code")`:

1. Absence walk (the AC-2 pin, fail-on-any-live-hit, not a file count): walk
   the repo tree, skip the §4 base exclusion set (dirs: .git, build, runs,
   .agents, docs/design, evals/results, __pycache__, .pytest_cache; files: the
   §4 table rows), assert zero DEAD_IDS hits; on failure print every
   file:line hit. The walk covers prompts/, grok/agents/, skills/, docs/,
   tests/, opencode.json, and the tracked pi goldens.
2. Doc scoping for docs/fallback-ladder.md (the one file allowed to name dead
   ids): assert DEAD_IDS appear ONLY in the dead-list region — absent from the
   fenced ```markdown block and absent from the text between
   "## Verified live rotation list" and "**Dead list".
3. Positive line pins: each §3.3 role line, each §3.5 SKILL row, the §3.1 and
   §3.2 new strings — present exactly once in their carriers.
4. Config parity pin (the drift guard that would have caught MDU-73→75 drift):
   load opencode.json; for each of the nine §1 roles assert
   `agents[role].model` endswith the new id, and assert the nine §3.3 lines
   name exactly those ids. Also assert no DEAD_IDS substring in opencode.json.
5. Rotation sanity: the mirror ladder lists equal the five-tuple (already
   pinned by test_mdu_41; restate cheaply via the §3.1 string).
6. Base build/, when present, carries no DEAD_IDS (separate test;
   `pytest.skip` with the explicit reason "base build/ not generated — run
   ./build.sh" when absent; visible skip, never silent).

NEW overlay tests/test_mdu_75_overlay_dead_model_sweep.py:

1. Absence walk over the overlay tree minus the §4 overlay exclusions —
   INCLUDING tracked build/ (hard requirement, no skip: build/ is tracked).
2. Positive line pins: the seven §3.4 grokestrator lines, the §3.1/§3.2 new
   strings in grokestrator; the §3.1 string in the four tracked build
   orchestrator/grokestrator copies.
3. Sibling parity: read the sibling base opencode.json (existing
   optional-sibling pattern); assert the nine role models match the ids the
   grokestrator table names.
4. LIVE_OK_MODELS carries no DEAD_IDS (regression pin for the §6.1 edit).

### 6.3 Mutation checks (test phase, /tmp sandbox copies; live trees verified
unmutated before and after)

- M1: reinsert `glm-5.2` into the base prompt ladder list → base test_mdu_41
  block pin + base sweep walk both red.
- M2: reinsert `kimi-k2.7-code` into the grokestrator ladder → overlay
  test_mdu_41 red; base test_mdu_41 cross-mirror byte-identity red (sibling
  read).
- M3: revert the dispatch example to glm-5.2 in one mirror → sweep walk red;
  test_mdu_59 STAYS GREEN by design (id-agnostic fragments, D3) — this is
  expected and documented, not a gap.
- M4: reorder the five-id list in one mirror only → test_mdu_41
  byte-identity red.
- M5: revert the pi golden to the old text → test_mdu_56 Gate C red + sweep
  walk red (golden is walked).
- M6: set just-code-pro back to glm-5.2 in the prompt only (config stays
  glm-5.3) → base sweep config-parity pin red.
- M7: re-add glm-5.2 to overlay LIVE_OK_MODELS → the overlay live-ok census pin red
  (tests/test_mdu_40_overlay_paid_default.py is in the walk exclusion set — the
  census regression pin is the firing surface, not the walk; corrected at test
  phase, the original "(that file is walked, not excluded)" wording was stale).
- M6 evidence (test phase): the config-parity test originally compared only its
  hardcoded ROLE_LINES to opencode.json (tautological vs the prompt); fixed in
  the third fix cycle to also assert the nine lines exist in
  prompts/orchestrator.md, so prompt-vs-config drift fails the parity pin
  directly.

### 6.4 Suites and gates

- Full suites: base `timeout 300 python3 -m pytest tests/ -q` green (plus the
  new sweep tests); overlay suite green. Zero failures; report counts in the
  manifest.
- Prompt-regression protocol (this MDU changes prompts/ and grok/agents/ in
  BOTH repos; both repos have scripts/lib/prompt_regression.py — verified):
  1. Before editing: `timeout 120 python3 scripts/lib/prompt_regression.py
     snapshot --out /tmp/opencode/mdu-75/before.json` (forgot → stash, snapshot,
     pop).
  2. Edit (§3), snapshot after (same command, after.json), then `diff` before
     vs after.
  3. Expected: diff exit 0 — grep-verified this session that evals/golden/
     carries none of the swept ids nor "rotation list", so no golden case
     encodes the changed text. If exit 1 occurs: fix the regressing hunk or,
     for an intentional behavior change a case encodes, update the case FIRST
     per protocol step 6 and re-snapshot both sides. NEVER refresh the
     baseline to make a red gate green; `baseline --update` only after the
     change is QA-validated and intentional, cases + baseline committed
     together. Baseline refresh is NOT expected for MDU-75.
  4. Pre-commit: `timeout 60 python3 scripts/lib/prompt_regression.py gate`
     exit 0 in each repo (runs on pushes that touch prompts/ or grok/agents/).
- Secret gate: `timeout 60 python3 scripts/lib/secret_scan.py --staged` (or the
  skill checklist where the script is absent) exit 0 on both commits. This
  design doc is written to the no-long-path-lexeme convention; implementation
  briefs must keep it (no 32+ char runs of alphanumerics/slashes — split
  absolute paths, prefer repo-relative).

## 7. Deploy verification (devops phase)

1. Base: `timeout 300 ./build.sh` → probe gate exit 0 (config ids are all
   live per D-0 evidence).
2. Overlay: `timeout 300 ./build.sh` (inherits the committed base) →
   `./deploy.sh` dry-run review → `./deploy.sh --force`.
3. Installed-copy verification (AC-4): grep the installed orchestrator and
   grokestrator copies in the three deployed trees (the OpenCode config dir,
   the Grok agents dir, the Claude agents dir) — zero DEAD_IDS hits; the new
   five-id rotation list and the glm-5.3 dispatch example present. Record
   hit counts in the manifest.
4. If a local pi install references build/pi, re-run `pi install ./build/pi`
   so installed templates match (pi README note).

## 8. Commit plan — two repos, base first

Order rationale: overlay build.sh re-runs the base build from the sibling
tree, and the overlay's tracked build copies embed base text; committing base
first means the overlay's regenerated artifacts derive from committed, green
base text (workspace AGENTS.md cross-repo order). Commits go to main directly
(no PRs for these repos — MDU-62 policy); push after QA PASS.

Base commit (first) — subject
`feat(mdu-75): sweep dead glm-5.2 and kimi-k2.7-code from live prompt surfaces`:

- prompts/orchestrator.md
- grok/agents/orchestrator.md
- skills/mdu-lifecycle/SKILL.md
- docs/fallback-ladder.md
- tests/test_mdu_41_fallback_ladder.py
- tests/test_mdu_75_dead_model_sweep.py (new)
- tests/fixtures/pi_golden/prompts/orchestrator.md (regenerated)
- docs/design/mdu-75-rotation-ladder-refresh.md (this doc)
- FEATURE_BACKLOG.md (MDU-75 row status → Done)
- agent-improvements.md (only if introspection changed it)

Overlay commit (second) — subject
`feat(mdu-75): refresh grokestrator model table and overlay ladder pins`:

- grok/agents/grokestrator.md
- tests/test_mdu_41_overlay_fallback_ladder.py
- tests/test_mdu_40_overlay_paid_default.py
- tests/test_mdu_75_overlay_dead_model_sweep.py (new)
- regenerated tracked build/ copies (the six files listed in §5 step 5)

runs/mdu-75-rotation-ladder-refresh/manifest.json: finalize per the inline
contract (all phases, verification block, fix_iterations, artifacts, summary),
`python3 scripts/lib/run_ledger.py validate` exit 0 — local/gitignored, but
recorded before commit.

## 9. Acceptance-criteria traceability

- AC-1 census classified → §0 survey list + §4 exclusion tables (with the §2
  count corrections).
- AC-2 no live surface pins a dead id, pin fails on any remaining live hit →
  §6.2 walks + §6.1 DEAD_MODEL_IDS extension (not a file count).
- AC-3 ladder byte-identical across 3 mirrors, only probed-live ids, pins
  same cycle → §3.1, §6.1, D-0 evidence.
- AC-4 suites green, prompt-regression gate exit 0, secret gates clean,
  deploy verified → §6.4, §7, §8.
- AC-5 live probe evidence for every id written into a prompt → D-0 evidence
  block (2026-12-04 probes; recorded in the manifest).
