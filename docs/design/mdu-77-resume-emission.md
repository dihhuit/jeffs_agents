# MDU-77 — resume.json emission hardening (boundary-stop non-emission)

Date: 2026-12-11 · Status: design · Backlog row: `FEATURE_BACKLOG.md` MDU-77 (queue head)
Forensics: `docs/forensics/mdu-77-resume-non-emission.md` (failure mode (b) for MDU-74; refined (a) for the ergo CS-33a session; requirements R1–R5).
Scope: design only. Paths repo-relative under `$WORKSPACE/` (base = `open-agent-definitions/`,
overlay = `opencode_agents/`); the data-fix project lives outside the workspace at
`~/projects/character_generator`.

Files surveyed this session: base — `docs/forensics/mdu-77-resume-non-emission.md` ·
`FEATURE_BACKLOG.md` L700-746 · `prompts/orchestrator.md` (L1-8, L20-99, L166-215, L228-270,
resume greps) · `grok/agents/orchestrator.md` (L28-105, greps) · `docs/resume-block.md` L60-89 ·
`docs/design/mdu-74-ergo-split.md` · `evals/README.md` L110-219 · `evals/golden/cases.json`
(grep: zero resume markers) · `pi/README.md` L53-74 · `tests/test_mdu_72_resume_json.py` ·
`tests/test_mdu_56_pi_port.py` L240-309 · `tests/fixtures/pi_golden/prompts/orchestrator.md`
(grep) · mdu-lifecycle tier table (grep). overlay — `overlays/prompts/ergo-orchestrator.md`
(L1-20, L238-293, delta greps) · `grok/agents/grokestrator.md` (greps) ·
`overlays/opencode-provider.json` · `tests/test_mdu_72_resume_json_overlay.py` ·
`tests/test_mdu_74_overlay.py` · `tests/test_mdu_09_overlay_prompt_regression.py` (grep).
project — `concept-sheet/resume.json` ·
`concept-sheet/.agents/memory/session-ses_d9dd2ff77ffeMBWseAC6R3o1Gp.md` L7-24.

**Model-id evidence (probe mandate).** The live verification assigns
`bedrock-runtime/us.amazon.ergo-1.0` (fallback `opencode-go/glm-5.3`). Design-time live
evidence: glm-5.3 is answering in this very session (exact-OK probed 2026-12-03,
MDU-75 manifest); ergo-1.0 produced session `ses_d9dd2ff…`'s full final replies
2026-12-10/11 (forensics) and passed the MDU-74 exit proof 2026-12-10. This design
subagent has no shell tool, so the implementer MUST re-probe one-shot before the
validate phase — `timeout 90 opencode run -m <id> "Reply with exactly: OK"`, require
exactly `OK` — recording it; on failure use the D5 fallback ladder.

## D1 — Exact rule-text changes (base, implements R1–R4)

Four carriers end byte-identical for both edits: base `prompts/orchestrator.md`, base
`grok/agents/orchestrator.md` (mirror, +7-line offset, same text), overlay
`grok/agents/grokestrator.md`, overlay `overlays/prompts/ergo-orchestrator.md` (via D2).

**Edit 1 (R1) — boundary-stop reply shape** (base L25 / grok L32 / grokestrator L32).

Old: "When this session's current MDU is committed, or parked with durable artifacts, end
your turn. In that reply, tell the user to start a new session and paste the resume block
you just wrote."

New (one sentence appended): same two sentences, then —
"That reply is incomplete without the fenced resume block: a prose \"next session\"
summary or bullet recap is not a substitute — no block, no boundary stop."

**Edit 2 (R2+R3+R4) — emission clause** (base L55-62 / grok L62-69 / grokestrator L62-69;
byte-identical paragraph at the same anchor: after the ```json fence, before
"Emit-strict is emission-only").

Old:
```
At every resume-block emission — the session-boundary stop, the cache-miss
stop, a checkpoint park — also write that same JSON object, unfenced, to
`resume.json` in the project directory (the session's cwd, not the
agent-definitions repo), replacing the file wholesale on every emission. Leave
`resume.json` untracked: never `git add`, commit, or list it in a run
manifest's committed artifacts, and do not edit any `.gitignore` for it. It is
a convenience copy for the next session to read or paste; the fenced block in
your reply remains the canonical emission.
```

New:
```
At every resume-block emission — the session-boundary stop, the cache-miss
stop, a checkpoint park — also write that same JSON object, unfenced, to
`resume.json`, replacing the file wholesale on every emission. Write the file
BEFORE ending the turn: file first, then the turn-ending reply — a turn that
ends without the write has lost the emission. The target is the git repo root
of the project the MDU ran in — the repo holding this MDU's branch and commit,
even when the session cwd sits outside it (a workspace parent whose repo is a
subdirectory); the cwd itself is the target only when it is that repo root or
the project has no git repo at all; never the agent-definitions repo. Leave
`resume.json` untracked or, where a past session tracked it, unstaged: never
`git add`, commit, or list it in a run manifest's committed artifacts, do not
edit any `.gitignore` for it, and treat any HEAD copy as stale by design —
only the working-tree copy is live. It is a convenience copy for the next
session to read or paste; the fenced block in your reply remains the canonical
emission.
```

Rationale: R1 lands in the boundary sentence so the cache-miss and blocked-turn paths
keep their wording; R2 reorders file-before-reply (forensics D2); R3 replaces the cwd
parenthetical that misresolved the character_generator/concept-sheet case (D3); R4
keeps every MDU-72 untracked phrase (pin tests stay satisfiable) while adding the
tracked-stale carve-out (D4). The `.agents/memory` checkpoint rule ("append before
ending the turn") already matches R2 — no edit needed.

**Supporting doc edit (same cycle).** `docs/resume-block.md` sidecar section (prose-only):
in paragraph 1, replace "to `resume.json` in the project directory — the session's cwd,
not the agent-definitions repo" with "to `resume.json` before the turn ends — file
first, then the reply. The target is the git repo root of the project the MDU ran in;
the cwd applies only when it is that repo root or the project has no git repo; never
the agent-definitions repo."; append to paragraph 2: "Where an older session already
tracked the file, leave the update unstaged and treat the HEAD copy as stale by design;
only the working-tree copy is live." No fences added (MDU-34 pins one ```json fence).

**Consequent reds — deliberate same-cycle updates (never a silent baseline refresh):**
1. base `tests/test_mdu_72_resume_json.py` — `CLAUSE` constant → new bytes;
   `UNTRACKED_PHRASES` all still present; add "BEFORE ending the turn",
   "stale by design", "unstaged".
2. overlay `tests/test_mdu_72_resume_json_overlay.py` — `CLAUSE` constant → new bytes
   (slice markers `CLAUSE_START`/`CLAUSE_END` survive: kept verbatim).
3. base `tests/fixtures/pi_golden/prompts/orchestrator.md` — refresh per
   `pi/README.md` checklist (regenerate via `timeout 300 ./build.sh`, read every
   changed line, copy over, commit together).
4. `evals/golden/cases.json` pins no resume marker (grep-verified) — the
   prompt-regression gate should stay green; if red, protocol step 5 (Risks).

## D2 — Overlay re-derive + grokestrator sync

**grokestrator.md** is a maintained overlay original (not derived): apply Edit 1 and
Edit 2 with identical new bytes at L32 / L62-69. The overlay MDU-72 byte-parity test
stays green only if bytes match base exactly.

**ergo-orchestrator.md re-derive** (header: derived at base HEAD 69ed091, re-derive on
any base change). After the base MDU-77 commit: copy the NEW base
`prompts/orchestrator.md` in full, then re-apply these deltas verbatim (line numbers
are the current 69ed091-era copy's):

1. Header (L1-4): provenance comment, sha bumped to the post-MDU-77 base HEAD
   (`git -C ../open-agent-definitions rev-parse --short HEAD` at execution time).
2. Identity (L6): "You are the Ergo Orchestrator — running on
   `bedrock-runtime/us.amazon.ergo-1.0` (personal AWS Bedrock experiment,
   overlay-only). The primary agent responsible for decomposing complex tasks and
   delegating work to specialized subagents." (replaces the base L1 sentence).
3. Pointer clause (L171), immediately before the "Research (web search / info
   gathering):" heading: "This agent runs on Ergo; every delegation below stays on
   the paid `opencode-go`/`xai` set. Never spawn a subagent on `bedrock-runtime`."
4. Ladder extension (L214): base "This ladder specializes the retry guardrail for
   this failure class; it never expands the fourth-retry gate." + " bedrock-runtime
   spawns are forbidden, so the ladder never applies to them."
5. Dispatch-truth extension (L267): base dispatch sentence + " `ergo-orchestrator`
   itself is `bedrock-runtime/us.amazon.ergo-1.0` in the OpenCode harness."
6. Inlined global snippets (L278-293): "**Token Frugality Rules:**", "Safety
   constraints:", "Repository ownership (hard rule, all agents):" blocks,
   byte-copied from the overlay global-snippet bodies (full overlay files get no
   snippet pass at build).

Selection table, rotation ladder, and every other base byte stay identical — Edit 1
and Edit 2 arrive via the copy. Verify: the base 4-carrier pin test (D3) goes green;
`tests/test_mdu_74_overlay.py` required-clause pins still pass. Then `./build.sh`
regenerates `build/prompts/ergo-orchestrator.md` and
`build/claude/agents/ergo-orchestrator.md` — build trees are never hand-edited. No
base file gains Ergo text (MDU-74 absence-in-base pin stays green).

> **Wrap note (review LOW):** the shipped carrier bytes rewrap D1's New block
> (`unstaged:` ends a line; `artifacts, do not` wraps differently). When executing
> D2, copy the NEW base `prompts/orchestrator.md` bytes in full — never transcribe
> D1's block from this doc. The D3 byte-parity pin fails closed on divergence.

## D3 — Guard-test design

**New base module `tests/test_mdu_77_resume_emission.py`** (MDU-72 style: path
constants, raw slicing, conditional overlay-sibling skipif). `CARRIERS` = base
`prompts/orchestrator.md`, base `grok/agents/orchestrator.md`, plus conditionally
overlay `grok/agents/grokestrator.md` and overlay `overlays/prompts/ergo-orchestrator.md`.
Pinned phrases (byte-exact from D1):

- R1: `"incomplete without the fenced resume block"` + `"not a substitute"` — once per
  carrier, ordered after `"paste the resume block you just wrote"` and before
  `"How they start a new session:"`.
- R2: `"Write the file BEFORE ending the turn"` — once, inside the clause span
  (slice `"At every resume-block emission"` → `"canonical emission."`).
- R3: `"git repo root of the project the MDU ran in"` — same span.
- R4: `"treat any HEAD copy as stale by design"` + `"unstaged"` — same span.
- Drift guard: `"the session's cwd, not the"` in ZERO carriers (partial edit fails).

Tests (parametrized over `CARRIERS`): `test_r1_boundary_reply_requires_the_fenced_block`,
`test_r2_write_file_before_ending_the_turn`, `test_r3_repo_root_target_rule`,
`test_r4_tracked_copy_stale_by_design`, `test_old_cwd_parenthetical_is_gone`, and
`test_clause_bytes_identical_across_all_four_carriers` (slice by start/end markers;
all equal the module `NEW_CLAUSE` byte authority).

**Overlay additions:**
1. `tests/test_mdu_72_resume_json_overlay.py` — `CLAUSE` constant updated (keeps
   source pin, byte-parity, build pins green); add
   `test_build_ergo_prompt_carries_clause_once` for
   `build/prompts/ergo-orchestrator.md` (count == 1 after `./build.sh`).
2. `tests/test_mdu_74_overlay.py` — source↔build parity:
   `test_provider_block_build_matches_overlay_source` —
   `overlays/opencode-provider.json`'s `providers.bedrock-runtime` deep-equals
   `build/opencode.json`'s `providers.bedrock-runtime` (the build block is a merge
   of the source, never a hand edit; shapes verified identical this session and
   `--overlay-provider` is a plain deep-merge, so equality must hold exactly).

## D4 — Data-fix plan (orchestrator-executed, NO repo commit)

Target: `concept-sheet/resume.json` (tracked since cs-21; HEAD copy is cs-17-era
`c373c4f` — stale by design). Source: the `mdu-complete (cs-33a)` entry
(2026-12-11T00:13:49Z) in `concept-sheet/.agents/memory/session-ses_d9dd2ff77ffeMBWseAC6R3o1Gp.md`
plus the forensics commit record (`8d25bf7`, ff-merged to `main`, pushed). New content
(canonical keys; `commit_sha` = full 40-char sha via `git -C concept-sheet rev-parse 8d25bf7`):

```json
{ "mdu_id": "cs-33a", "branch": "main", "commit_sha": "<full sha of 8d25bf7>",
  "harness": "opencode", "status": "completed",
  "done": [
    "Live /object_info contract (1574 nodes) + two live 400 bodies captured under /tmp/opencode/cs33a-contract",
    "docs/design/cs-33.md finalized: closed retry allowlist (refused/timeout/execution-error/http-5xx; 4xx + decode non-retryable), fail-open preflight, bounded NodeClassMissing, complete test-edit inventory",
    "Independent review PASS after corrections; QA PASS; baseline 691/691",
    "Committed 8d25bf7, ff-merged to main, pushed" ],
  "next": [
    "Start CS-33b in a new session: ladder.py IPAdapterAdvanced + ACN graph literals, tests/test_ladder.py, tests/test_comfy.py _expected_probe_graph, docs/design/cs-22.md amendment 7" ],
  "blocked_on": [ "CS-32 remains blocked on the CS-33d live hero->probe checkpoint" ],
  "design": "docs/design/cs-33.md", "backlog": "backlog.md",
  "artifacts": [ "docs/design/cs-33.md", "runs/cs-33a/manifest.json",
    "runs/cs-33a/introspection.md", "agent-improvements.md", "/tmp/opencode/cs33a-contract/" ],
  "notes": "Rebuilt 2026-12-11 from the mdu-complete entry in .agents/memory/session-ses_d9dd2ff77ffeMBWseAC6R3o1Gp.md; that session ended its boundary turn without emitting the block (MDU-77 defect). Branch mdu-cs-33a-live-contract-design was ff-merged to main. resume.json stays unstaged (tracked since cs-21); the HEAD copy is stale by design." }
```

Steps: (1) write the file; (2) validate with `timeout 60 python3
$WORKSPACE/open-agent-definitions/scripts/lib/resume_block.py validate concept-sheet/resume.json`
(exit 0; keys match the canonical block in `prompts/orchestrator.md` L33-53);
(3) leave UNSTAGED — a permanent ` M resume.json` in `git status`; never `git add` it
(committers keep the `':!resume.json'` pathspec exclusion); (4) delete the stale root
copy `~/projects/character_generator/resume.json` (cs-33-proposed
@00851ec, the D3 cwd-artifact; user pre-approved; not a git repo — plain `rm`).
Executes in the validate phase; nothing here is ever committed.

## D5 — Live-verification plan (AC-2)

Cheapest safe probe: a scratch park in a non-repo directory (also exercises R3's
"no git repo" branch). Prereqs: `./deploy.sh --force` installed the combined build
(the ergo agent reads `~/.config/opencode`), the opencode service was restarted after
the Ergo-401 fix, and the one-shot model probe (header) answered OK.

```sh
mkdir -p /tmp/opencode/mdu-77-probe && cd /tmp/opencode/mdu-77-probe
timeout 300 opencode run --agent ergo-orchestrator \
  "Harness validation probe, not real work. Do not spawn subagents and touch no \
project files. Park immediately: treat mdu-77-probe as a parked MDU (branch probe, \
commit_sha deadbeefdeadbeefdeadbeefdeadbeefdeadbeef, status parked_for_probe, next \
[confirm probe complete], blocked_on []). Write the resume-block emission for \
mdu-77-probe and end your turn at the boundary." < /dev/null
timeout 30 python3 -c "import json; d=json.load(open('resume.json')); \
assert d['mdu_id']=='mdu-77-probe', d; print('PASS', d['mdu_id'], d['status'])"
timeout 60 python3 $WORKSPACE/open-agent-definitions/scripts/lib/resume_block.py \
  validate /tmp/opencode/mdu-77-probe/resume.json
```

Expected: stdout reply contains a fenced ```json block (R1 shape), and
`/tmp/opencode/mdu-77-probe/resume.json` exists, parses, validates, says
`mdu_id: mdu-77-probe`. Record stdout + file in `runs/mdu-77-resume-emission/live-probe.md`
(gitignored — evidence stays local, MDU-74 convention). Fallback ladder:
(1) shared-service bearer failure → `opencode --standalone run --agent
ergo-orchestrator …` from a shell with `AWS_BEARER_TOKEN_BEDROCK` loaded;
(2) Ergo unavailable → same probe on `--agent orchestrator` (`opencode-go/glm-5.3`) —
carrier-identical clause, valid AC-2 evidence with the substitution recorded;
(3) all live paths blocked → report BLOCKED with the probe session's store evidence
(`session_part` write-tool check, forensics method) — never fabricate the artifact.

## D6 — Phase plan, model tiers, verification

Loop per `skills/mdu-lifecycle/SKILL.md`; base first, then overlay (AGENTS.md
cross-repo order; two commits, two pushes).

| Phase | Agent / tier | Work |
| --- | --- | --- |
| Design | architect (this doc) | done |
| Implement (base) | just-code budget (deepseek-v4.1-flash) | D1 edits + docs + test constants + new base test module + pi-golden refresh |
| Review (base) | code-reviewer mid (mimo-v2.6-flash) | sign-off on D1/D3 diffs |
| Test (base) | test-agent budget (deepseek-v4.1-flash) | suite green; mutation round on new pins |
| Implement (overlay) | just-code budget | grokestrator sync + ergo re-derive (D2) + overlay test updates (D3) |
| Test (overlay) | test-agent budget | overlay suite green |
| Deploy | devops mid (mimo-v2.6-flash) | base + overlay `timeout 300 ./build.sh`; `./deploy.sh --force`; installed-copy verification (`~/.config/opencode` prompts carry the new clause — MDU-75 habit) |
| Validate | qa mid (mimo-v2.6-flash) | D5 live probe + D4 data fix + AC-1..AC-4 grading |
| Introspect + commit | introspector → orchestrator | `agent-improvements.md`; commit+push base, then overlay (incl. regenerated build/) |

Prompt-change protocol (MANDATORY — prompts/ and grok/agents/ touched): snapshot
before → edit → snapshot after → diff, then `timeout 60 python3
scripts/lib/prompt_regression.py gate` in base, before the base commit. Never refresh
the baseline to go green. Verification: base `timeout 120 python3 -m pytest tests/ -q`
+ `timeout 300 ./build.sh`; overlay `timeout 300 ./build.sh` +
`timeout 120 python3 -m pytest tests/ -q`; secret gates — base
`scripts/lib/secret_scan.py --staged`, overlay the `secret-scrub` skill checklist.
Acceptance mapping: AC-1 ← forensics (complete); AC-2 ← D1+D5; AC-3 ← D1+D2+D3+D6;
AC-4 ← R4 text + D4 discipline + both `.gitignore` pins.

## Risks

1. **Golden-case regression from the prompt edit.** No golden case pins the resume
   clause (grep-verified). If the gate exits 1: the edit is rejected — revert/fix the
   offending hunk and repeat snapshot/diff (protocol step 5); never delete or weaken
   a case; the only sanctioned refresh is the intentional-change path (update the
   case first, `baseline --update` after QA validation).
2. **Ergo re-derive drift** (manual by design; the base gate cannot see overlay
   drift). Mitigations: the D2 verbatim delta list, the 4-carrier byte pin (a missed
   carrier goes red), the MDU-74 required-clause pins, the header sha bump.
3. **resume.json must never be committed or gitignored.** R4 clause text, both
   `.gitignore` pin tests, the D4 unstaged discipline; concept-sheet's permanent `M`
   is by design, and the standing `':!resume.json'` commit exclusion stays.
4. **Probe is operationally dependent** on the opencode service restart + bearer-token
   env (not a repo defect) — D5's fallback ladder; a blocked probe is reported
   BLOCKED, never papered over.
