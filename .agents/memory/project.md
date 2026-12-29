---
type: project
created: 2026-10-27T13:24:20Z
updated: 2026-12-29T17:49:08Z
---

# Project facts — open-agent-definitions (base agent-team repo)

- Verify: `python3 -m pytest tests/ -q` + `./build.sh` (both must be green); overlay sibling `opencode_agents/` builds via its own `./build.sh` (re-runs base build, then merges overlays); live deploy from overlay `./deploy.sh --force`.
- Oracle storage layout (learned 2026-10-27, mdu-35): OpenCode v2 moved parts inline into `session_message.data.$.content[]` between 2026-10-13/15; the legacy `part` table is frozen after that cutoff (0 rows for all newer sessions). Census/forensics over recent sessions must go `part.message_id = session_message.id` → `session_v2`; tool parts for post-cutoff sessions are NOT in the `part` table.
- `scripts/lib/secret_scan.py` high-entropy rule (`[A-Za-z0-9+/]` runs of 32+, threshold 3.5 bpc) trips on plain repo paths of 32+ chars because `/` is in the char class (the overlay mirror path under `overlays/` reaches 33 chars). **Irony noted:** the example path in this very line trips the scanner — that is why the mdu-35 design doc reworded its path lexemes; keep paths short or split them in committed docs.
- The overlay third orchestrator mirror is overlay-root `grok/agents/grokestrator.md` (full file, snippets not re-applied onto it); there is no `overlays/grok/agents/` path.

## 2026-10-27T14:32:09Z
- scripts/lib/resume_block.py validate <fixture> — exit 0 canonical / 1 violations / 2 usage; canonical resume-block shape documented in docs/resume-block.md; grokestrator mirror edited via overlay repo (both repos must be committed for one orchestrator-file change).
- The completed_at manifest field must be an ISO-8601 string even while status is in_progress (set an interim timestamp, update at finalize) — run_ledger validate rejects null.

## 2026-10-27T22:20:00Z (mdu-36)
- Overlay now builds two tiers: its build.sh runs the base gen_zen_config.py (via GENERIC_DIR) on the MERGED config -> build/opencode.zen.json (zen map = base map + optional config/zen-model-map.json layer + xai/*-only big-pickle fallback; any other unmapped model fails the build). Overlay deploy.sh gained --tier=zen|go (default zen; both tiers installed; parked file inert by name). Invalid --tier exits 1 in the overlay but exit 2 in base — intentional local convention.
- Overlay deploy.sh grok-dir edge fixed: missing harness source dirs warn-skip (never abort, dry-run or --force); true find-based counts; the old live bug printed '1 grok agent profile(s)' with 41 profiles; regression test asserts the anchored count line.
- runs/ is gitignored in the OVERLAY repo (mdu-29/mdu-36 manifests stay local-only, unlike the base).
- Gotcha (2026-10-28): OpenCode's model registry can list dead models as "active" — verify with `timeout 90 opencode run -m <id> "Reply with exactly: OK"` before adding to zen-model-map.json or prompts (mdu-37).

## 2026-10-29 (mdu-38)
- scripts/lib/probe_models.py --refresh --gate: probes zen-map targets (hard, exit 1 if any not ok/stale/missing) + alternates (warn-only); success = exit 0 AND stdout stripped == "OK" exactly; success rule pins the F1 "NOT OK"/"OKChrome" substring finding; report exits 0 as data even when models fail — only --gate grades.
- Base /runs/ is gitignored too (manifests local-only in BOTH repos now, contrary to the older mdu-36 note); runs/ ledger validate still required pre-commit.
- qa child regression (new 20261029-1): a QA subagent can return an empty/corrupted first reply; the protocol is to re-request in the same session before accepting.

## 2026-10-29 (mdu-42)
- Grok-xai hard rule, four enforcement layers: base validate.py clauses (go + zen variants), base deploy.sh grok_xai_gate (hard, both tier files), overlay deploy.sh run_grok_xai_gate over active+parked (inline scripts/lib/check_grok_xai.py), probe_models.py --include-xai (xai_results report section + gate rule 6.5; ok==1-among-duplicates is green, mirroring the zen branch). Grok-named = grok-* prefix or exactly grokestrator/grok-plan; bare `xai/` suffix is a violation in both engines.
- Overlay zen build treats xai/* as IDENTITY pass-through for ALL agents (family rule, not name-scoped; thought-leadership-coach stays on xai in zen — correct, not a violation); no xai rows ever land in zen-model-map.json.
- Spawn model overrides: the deployed default tier still routes coder/reviewer/test/qa/devops defaults to free models (big-pickle / lightning-free) that cap mid-loop — every dispatch this MDU used an explicit paid model override `opencode-go/glm-5.3-flash` on the spawn (apply-now 20261029-2). Keep until MDU-39/40/41 change the default tier; mutate away from big-pickle defaults then.
- Verbatim free-cap refusal string (for MDU-39): `Error: Free usage limit reached. Free models work in OpenCode (https://opencode.ai); subscribe to OpenCode Go to keep going: https://opencode.ai/go` — big-pickle + deepseek-v4.1-flash-free + mimo-v2.6-flash-free + nemotron-3.5-super-vl-free; evidence /tmp/opencode/mdu-42-deploy-evidence.md.
- Introspector shell permission regression (first denial since the mdu-30 fix): session_signals.py did not run in this MDU's introspection — regression watch attached to closed suggestion 20261014-6; machine signals UNKNOWN, not zero (20261029-2 note).

## 2026-10-30 (mdu-39)
- Free-cap census gotcha: `session_message.data` free-cap rows carry the refusal text TWICE (error message + `response.body` echo), and sweep by-day buckets were mis-slotted, inflating/deflating substring counts — the discriminating count is per JSON object with `"type":"provider.quota"`, not per substring mention. Reconciled truth: 68 objects = 60 canonical wording + 8 old wording (old only on 2026-10-24); real-agent rows 34 (orchestrator 18, just-code 5, just-code-mid 4, just-code-free 2, architect 2, qa-free 1, grok-architect 1, devops-free 1), probe/cli rows 34 (no agent field).
- Live-measured (2026-10-30 ~02:57 UTC): all four refused-while-capped free models (big-pickle, deepseek-v4.1-flash-free, mimo-v2.6-flash-free, nemotron-3.5-super-vl-free) probe exact-OK simultaneously after the 10-29→30 boundary — the free cap is account-shared DAILY (reset confirmed live), never per-model; a probe-OK model is not quota-exempt. Cap size remains undocumented (official 200/day figure retracted 2026-10-22).
- Free-cap refusal error shape in the DB: inline part `error = {"type":"provider.quota","status":429,"message":"<refusal>","response.body":"{\"error\":...FreeUsageLimitError...}"}` on assistant rows with `finish:"error"`; legacy `part`/`message` tables have 0 cap rows.
- Known high-entropy scanner trap (next fix): `mdu-42-deploy-evidence.md` "(text refs remain)" phrasing ok; but 40-char `/tmp/...` lexemes in committed docs trip the split rule — always split at the directory slash as docs/design does on its own line 5.

## 2026-10-30 (mdu-40)
- POST-MDU-40 REALITY: single paid config — zen tier machinery deleted from both repos; canonical opencode.json is 20 agents, ALL opencode-go/* (no free opencode/* rows; 5 *-free agents + 3 free research agents deleted; research delegation = deep-research). Validator paid census is fail-closed (rejects any non opencode-go|xai prefix, big-pickle/free tokens, missing default_agent). Deploy default TIER=paid; --tier=zen exits 2 (retired); paid|go synonyms.
- Live model gotcha confirmed again: opencode-go/mimo-v2.5 deprecated upstream (registry listed it anyway) — paid rotation now deepseek-v4.1-flash, glm-5.2, glm-5.3, glm-5.3-flash, kimi-k2.7-code, mimo-v2.6-flash, mimo-v2.6-pro, xai/grok-4.7, xai/grok-build-0.1 (all exact-OK probed 2026-10-30). Run a live probe on EVERY model id chosen by design, before implementation (introspection 20261030-1).
- probe_models.py is config-driven now (no --map; alternates retired; map_sha256 → config_sha256; --include-xai accepted no-op; ANSI stripped from captured errors). Pre-deploy routine: `--refresh --gate --config build/opencode.json`.
- Commit-stage gotcha: `git add -A` in the overlay sweeps long-standing untracked dirs (.rollback-20260916-054427/, untracked personal skill files, gitignored runs) into the commit — stage the intended file list explicitly; restore build/ via a fresh `./build.sh` after any HEAD checkout.
- Dispatch note: per-dispatch paid override (opencode-go/glm-5.3-flash) is NO LONGER required — the paid default deployed mid-MDU-40 (20261029-2 closed). If a spawn still dies on a free-cap refusal, suspect a stale deployed config, not the repo.
- Introspector: always pass `--session-id <root session id>` in the brief — a bare run silently returns a stale session tree (20261021-4 recurred twice).

## 2026-10-30 (mdu-41)
- Paid-spawn failure ladder live in all three orchestrator mirrors (base prompt replaced the old one-up-escalation bullet; base grok mirror + overlay grokestrator got it as an additive column-0 bullet; byte-identical block pinned by 3-repo tests + docs/fallback-ladder.md + skills/mdu-lifecycle/SKILL.md line + evals/tasks/05-fallback-ladder six-case offline driver demo; evals numbering now has an 05-*).
- Scanner path-lexeme trap hit twice more (new design doc + new overlay test file): works reliably = split the path at a directory slash across lines, or build the path from an existing constant; lexemes as short as 32 chars trip it. Also: grepping a staged diff for that pattern innocent hits diff file headers (`b/build/claude/agents/…`) — restrict manual scans to `^\+` lines.
- Overlay repo has NO local scripts/lib/secret_scan.py but its pre-commit hook runs the base scanner anyway — overlay commits are gated, plan 2 free minutes for a text-only fix cycle.
- Child-subagent sandbox regression this loop: code-reviewer AND qa ran with shell hard-denied in the same MDU (reviewer correctly refused to fake gate runs). Reactive fix: orchestrator runs the 4 gates itself and re-issues the verdict. Durable fix waiting on introspection apply-now 20261030-2: briefs must state "shell denied by design / static-trace scope + gate outputs attached" BEFORE dispatch.
- The overlay repo has NO `scripts/lib/secret_scan.py`; only the base scanner exists (and the overlay prompt wrappers re-exec only validate.py). Overlay commits therefore run the secret gate as the manual `secret-scrub` checklist on the staged diff (applied mdu-43, clean).
- `timeout 60 opencode models` catalog output still lists deprecated/dead IDs (e.g. mimo-v2.5, commented out of config/model-registry.txt in mdu-43); the catalog is NOT a liveness oracle — probe_models.py live probes are.

## 2026-10-30 (mdu-44)
- Design docs must write repo paths WITHOUT the absolute workspace prefix — use a `$WORKSPACE`-style variable (20261030-5); the secret-scan high-entropy rule flags 32+ char [A-Za-z0-9+/] runs regardless of credential content, and the fixed rule costs a fix cycle (base scanner runs it), so write it clean the first time (20261024-1 style: also survey-proof design docs to the read-file range).
- Post-mdu-44 overlay layout: overlay root prompts/ contains exactly grok-plan.md; root grok/agents/ = 18 LIVE grok profiles; dead copies no longer exist — do not recreate shadow copies at overlay root.
- process slip to watch: mdu-44 finalized the manifest AFTER QA again (20261027-3 regression facet #2); apply-before-QA is the rule and QA/introspector should be dispatched against the finalized file.

## 2026-10-31 (mdu-45)
- Registry convention: every grok/agents/*.md needs a same-name agent in the merged build-tree opencode.json (census in validate.py, allowlist research only, dated). grok-review was REGISTERED (user ruling) on xai/grok-build-0.1; base 21 agents / 12 prompts / 20 grok profiles; merged overlay 43 agents / 41 profiles.
- probe_models.py config_sha256: ANY opencode.json agent addition invalidates the committed probe report — mandatory --refresh --gate from both repos follows every registry change (D11 runbook step; caught live in mdu-45).
- Test-writing rule (review-derived): a validator-wiring test pinning rc==1 alone is vacuous if an unrelated validator error also fires — assert the emitted error text in captured stdout (capsys) as well as rc.
## 2026-11-01 (mdu-49)
- Base runs/ are gitignored entirely — run manifests are local-only in the base repo; do not stage them (mdu-47's "artifacts" listing referenced a gitignored path).
- Secret-scan design-doc path-lexeme trap recurring form: slash-joined role name compounds (e.g. orchestrator/grokestrator) trip the 32+ char lexeme rule too — split at the slash like absolute paths.
- QA brief must carry the pre-QA manifest diff context as well as the manifest path; QA caught summary-vs-record contradictions in rounds 1-2 that the finalize grep missed (20261101-1's grep-at-introspection lesson applies to finalize time too).

## 2026-11-02 (mdu-50)
- session_signals.py (1143 lines, in skills/session-introspect/scripts/) detectors reworked: no-id cwd run now picks the FRESHER of v1 `session` vs v2 `session_v2` by max time_updated (EPS_MS=300000, ties favor v2); with-id wrong-directory emits `session id X belongs to D, not cwd` + parent/children recovery and the with-id match is the cwd prefix predicate (fixes the mdu-45 workspace-vs-repo-dir facet); JSON gained top-level `info` = {store, store_candidates, time_range}, additive only.
- Family tier suffixes (-pro/-mid/-premium/-free) are stripped by `_family()` for counter-dict pooling (streak/qa_fails/error_counts/read_counts/misses/long_counts/long_high + `reject` phrase added); NOT for `metrics.agents`, token_hotspot, long_cycle, or the expensive_model bulk check — that call site must pass the RAW name (`_family` would strip the suffix the exclusion needs) — regression-pinned after the review MAJOR.
- v2 stores carry NO part text (0/216 live events have text, 20261101-3 high): on `info.store=="v2"` treat review_rejections/qa_fail_repeat/permission/tool-error/reread zeros as UNKNOWN and derive friction from manifest phase notes until the live-store schema probe MDU lands; QA GRADE regex `(?im)^qa grade:\s*fail\b`, once per message, `FAILED` never fires.
- Test conventions: unit tests go to tests/test_session_signals.py (33), store-selection hermetic fixtures to tests/test_mdu_50_session_store_selection.py (17, tmp_path SQLite + db_path= inject + HOME-override CLI subtests); suite 754; pytest -q only, mutants in /tmp/opencode copies.

## 2026-11-02 (mdu-51)
- v2 text/tool extraction LANDED (20261101-3 closed): `_collect_opencode_v2` now extracts `text` parts (reasoning excluded) as one message event + one synthetic `role="tool"` event per FINALIZED tool part (running/streaming/nameless skipped, D-3 pattern-first grep targeting, D-4 metric guards so tool events don't inflate metrics.agents/long_cycle counts); JSON `info["v2_extraction"]` = {messages, text_events, tool_events, text, tools, permission} + Note T (zero text extracted) + Note P (permission UNKNOWN — the `permission` table is project-scoped, not session-scoped). SKILL.md documents the v2 `content` part shapes and the UNKNOWN semantics.
- Watch: `_is_rejection` bare-"reject" substring can false-fire on reviewer NITs quoting "review_reject_streak" — live first-run FP (20261101-4, warn): treat review_rejections>0 as UNVERIFIED (trace the matching event) until matcher hardening MDU lands.
- Suite 785; v2 fixtures in tests/test_mdu_51_v2_text_extraction.py (29, hermetic tmp_path sqlite incl. HOME-override CLI); note-wording trap: v2 notes must not contain `v1` or `store selected` substrings (mdu-50 test assertion); SQL-unmodified tripwire pin (`FROM session_v2` ×4 / `FROM session_message` ×1, AC-12).
- Gotcha (2026-11-02, mdu-52): opencode_agents has NO scripts/lib/secret_scan.py — overlay commits must apply the secret-scrub checklist manually BEFORE `git commit`, not after (mdu-52 committed first, then verified; content was identical to already-scanned base source, so no exposure, but the gate order was violated). runs/ is untracked in the base per repo policy — commit it with the MDU only via explicit path because the manifest is durable evidence for QA/introspector disputability.

## 2026-11-03 (mdu-53)
- Scanner path-lexeme class widened: slash-joined PHASE/role-name compounds also trip the 32+ char rule with no repo path involved (a 37-char design-implement-test... style compound flagged in agent-improvements.md) — the same class as mdu-45's slash-joined role names. Split at slashes everywhere, including prose enumerations.
- Manifest lesson re-proven at scale: edit-anchored manifest writes lost a required field (fix_iterations), retro-inserted stray text, and left a trailing comma in one MDU — the whole-file rewrite rule covers ALL future edits, even single-field ones (extra validate after every edit).
- The mounted blind spot: mdu-53's FP grew IN the previous session while the fix shipped after; live gates must target the session id recorded at FP time, and children re-verify from the INSTALLED copy post-deploy (same guard as the model-audit row).

## 2026-11-04 (mdu-54)
- Overlay-root personal grok/agents profiles are ROOT-ADDED sources (no base sibling with a grok- prefix): edits land in the root file; build copies gain the 3 appended global snippets (overlays.sh append), so root-vs-installed is NEVER byte-identical by design — deploy fidelity must be asserted build-copy-vs-installed (mdu-54's 8/8 check), with untouched root-only profiles as mismatch-controls.
- Base-sibling byte-identity greps for clause pins: use literal full-line `grep -F -x` against the base carrier file — the mdu-54 coverage-file pattern (`needs_base`-gated test verifying 5 clause instances) is the reusable shape.
- Design docs for definition batches should carry an explicit "which sibling carries the clause today" reconciliation; MDU-47/49 clause texts were reconciled by grepping base bodies at HEAD rather than trusting the older batch docs' wording.

## 2026-11-10 (mdu-55)
- Run-ledger phase values are a fixed enum (commit, deploy, design, implement, review, test, validate) — an introspection row is recorded as a second `validate` row with agent: introspector, never phase 'introspect' (validator exit 1 caught it live).
- QA children can be denied common file-utils (`cp`, redirects, heredocs) by the sandbox; script-file probes + `install`/`sed -i` workarounds ran but produced 14 repeated_tool_error shell events — the next QA brief must pre-state probe commands and the file-tool fallback (new suggestion 20261110-1).
- Post-MDU fresh-session start is a measured cost lever after a cache-miss session: orchestrator + architect cache misses re-bill >=80k input each (new suggestion 20261110-2).

## 2026-11-10 (mdu-57)
- QA probe pre-stating (the shipped clause C) live-exercised: pre-named plain-form probes ran with two form denials retried once then re-routed — zero improvised rewrites, PASS round 1. Keep pre-stating probes + file-tool fallback in every QA brief.
- git add pathspec failure class (OBS-2 + this session twice): one bad or gitignored path in a multi-path `git add` fails the ENTIRE add (silently under 2> /dev/null), leaving zero or partial staging — stage only verified paths, never append a guessed extension, and check `git status` output before running gates.
- Review-loop discipline that worked: round 1 caught a design-survey miss (2 live overlay-root grok carriers); survey counts must be grep-censused, not hand-counted (new 20261110-3).
- Backlog Status convention: non-queue-head rows need Done or Superseded at write time; an honest in-progress row phrases it as "Done — <date> (... QA pending at row-write time)".

- 2026-11-11 (mdu-58): the overlay repo has NO scripts/lib/probe_models.py — its probe gate runs the base script from the overlay dir (`python3 ../open-agent-definitions/scripts/lib/probe_models.py --refresh --gate --config build/opencode.json --report config/model-probe-report.json`), per design doc step 8; filed 20261111-1 (low) to add a wrapper/prompt coverage.
- 2026-11-11 (mdu-58): secret_scan.py high-entropy rule flags long dot/slash path tokens (e.g. ~/.config/opencode/...) in prose notes — rephrase path tokens in memory/introspection text before re-adding, then re-run --staged.

## 2026-11-12 (mdu-60)
- Queue promotion convention exercised: on MDU completion the backlog queue head moves down — MDU-60 row flipped to Done, MDU-61 heading gained `(queue head)` + Status "Open — queue head", MDU-59 re-anchored "behind MDU-61" (mdu-58 audit pin stays green at 3 open rows).
- The mdu-56 memory line `tools = read/bash/powershell/...` tripped secret_scan on first staging (slash-joined tool enumeration, 34+ char run) — spaced-slash fix applied BEFORE first commit, keeping the append-only memory discipline intact; same class as the mdu-56 note at the bottom of this file.

## 2026-11-12 (mdu-56)
- pi harness port shipped: pi = `@earendil-works/pi-coding-agent` 1.5.2 (repo `earendil-works/pi`; `badlogic/pi-mono` / `@mariozechner/pi-coding-agent` are LEGACY names — do not research/quote them). pi has NO sub-agents and NO permission system; tools = read / bash / powershell / edit / write / grep / find / ls with `defaultTools` allowlists; xai default model `grok-4.7`; `pi install ./local` REFERENCES the path (re-run install after every `./build.sh`); `pi --list-models xai` = grok-4.3/4.5/4.6/4.7 (grok-build-0.1 ABSENT).
- MDU-56 conventions: pi artifacts are GENERATED (scripts/lib/gen_pi_templates.py, run by ./build.sh into gitignored `build/pi/`) — never hand-edit build/pi or tests/fixtures/pi_golden; regenerate both together. Template shape = frontmatter (description = source + " (pi port)", argument-hint) + adapter preamble (pi/adapter-preamble.md, wins conflicts) + byte-verbatim body + `## Task`/`$ARGUMENTS`. Any grok/agents/ or pi/ source edit requires a deliberate golden refresh + lexicon/parity extension (Gate C/D go red otherwise).

## 2026-11-12 (mdu-61)
- `claude mcp add --scope user` does NOT overwrite an existing registration — a --force deploy can exit 0 with a stale unpinned entry still live (the [warn] line is the only in-band signal). deploy.sh now removes before add, retries once on warn, and post-verifies via `claude mcp get` with log_error + return 1 (fail-closed). Any future MCP registration edit must include per-CLI live post-state verification.
- Machine facts (probed 2026-11-12): Blender binary lives at ~/dihhuit-blender-5.2.2 path (NOT the linuxbrew bin); addon key is `blender_mcp` (mcp_for_blender / blender-mcp false-negative as addon names); playwright cache needed chromium build 1254 (installed one-time); 5 stale mcp-for-blender launcher processes observed = leak signal per docs/mcp.md.
- Playwright MCP is now pinned `--browser chromium` in overlay opencode-mcp.json + deploy.sh (array + hardcoded Claude fallback + check_playwright_chromium warn check). QA proved it live through the MCP layer (real render, 0 console errors).
- Mutation-matrix test-writing rule (20261112-5): re-root mutants on repo-relative labels with is_relative_to guards before ANY write; prove `git status --porcelain` clean before + after in both repos. Absolute-path re-rooting stripped the real carriers once this MDU (restored byte-exact).
- pi smoke runs must go through the orchestrator session (children cannot access external ~/.pi; phase-routing pre-check). Isolated variant: copy agent dir minus sessions into /tmp (auth.json travels locally, never printed).
- Scanner traps hit again in committed prose: a 40-char commit SHA (shorten to short sha) and a slash-joined camelCase run (registerCommand/registerFlag/... — insert spaces at the slashes).

## 2026-11-13 (mdu-59)
- Test suite: `timeout 300 python3 -m pytest tests/ -q` (968 tests as of 2026-11-13: 967 passed + 1 expected skip in tests/test_mdu_59_dispatch_truth.py dormant clause pin; flips to 968 passed / 0 skipped on apply).
- The user's OpenCode session store is a single SQLite db (`~/.local/share/opencode/opencode.db`, ~2.7 GB): v2 sessions in `session`/`message`/`part` tables; LEGACY V1 sessions (imported, no `session` row) live only in `session_message`/`session_part`. Always open with `file:...?mode=ro`.
- Direct push to `main` is the sanctioned default for dihhuit/ repos; two-tier PR policy codified in `skills/git-autonomy/SKILL.md` by MDU-62 (2026-11-13) — owned repos: no PR; any other remote: explicit per-action approval before PR or branch push.
- MEMORY-HYGIENE GOTCHA (mdu-62 discovery): the mdu-59 session tail re-"initialized" `.agents/memory/` post-commit and destroyed 150+ lines of decision log; restored from HEAD byte-exact in mdu-62. Memory is append-only — never rewrite frontmatter-created dates or bulk-replace bodies on a fresh session start.

## 2026-11-14 (mdu-63)
- Three clause families shipped and deployed: architect survey discipline (5 carriers, after the token-efficiency bullet), rebuild freshness (7 just-code carriers), fresh-session cache gate (3 orchestrator mirrors, inside CACHE MISS GATE). Pins: tests/test_mdu_63_guards.py (60) + overlay tests/test_mdu_63_overlay.py (33); suite 1039 base / 319 overlay.
- Base suite skip count is build-conditional: before a build some build-output-conditional tests skip (2 skipped observed); after ./build.sh they resolve (0 skipped, 1039 passed). Do not read a nonzero skip count as a lost check mid-run.
- MDU-63 mutations: two fresh mutation checks beyond the M1-M7 matrix (fix-cycle span move; test-battery overlay clause delete) — mutation matrix drivers cover base carriers only; overlay-side mutation evidence lives in the fix/test reports, not in a persisted log (introspector info note).
- QA verdict protocol carry (20261111-3, third consecutive unprobed-QA-shell-error run): next QA briefs must ask the QA child to LIST the denied command strings in its verdict.

## 2026-11-14 (mdu-65)
- Grok CLI catalog 1.0.77: grok-4.7 `context_window` default is 256000, and `context_windows` also lists 500000. The meter denominator is the selected window. Auto-compact uses that same number. It is not a display cap.
- User Grok config names the active agent grokestrator and has no model `context_window` override. Installed and source frontmatter for the orchestrator profile and grokestrator are `model: grok-4.7`. grok-build-0.1 is not in that CLI catalog.
- OpenCode stock orchestrator stays on opencode-go/glm-5.3-flash. OpenCode grokestrator stays on xai/grok-4.7. Grok session logs for this workspace live under the workspace directory, not under the child repo directory.

## 2026-11-14 (mdu-66)
- Grok CLI 1.0.77 ignores an agent-file context_window key. Two probe sessions stayed at contextWindowTokens 256000 with primaryModelId grok-4.7. Unknown frontmatter keys load and are ignored. A model id cannot carry a window suffix. The honored persistent knob is the model-wide user-config table, which moves every agent on that model id.
- Backlog audit accepts only Done or Superseded on a resolved row (or an admitted Open). The word Stopped fails test_backlog_no_entry_remains_unresolved. A deliberate stop is still Done.

## 2026-11-14 (mdu-67)
- Just-code hard constraints name the backlog status words: Done or Superseded only. Stopped, Stop, and Closed fail the audit. The bullet sits immediately after the rebuild-freshness line in prompts/just-code.md, the three base grok just-code mirrors, and the three overlay grok-just-code profiles. mdu-code and grok-mdu-code do not carry it.

## 2026-11-14 (mdu-68 start)
- Installed CLI is grok 1.0.77. Remote settings cache fetched 2026-11-14 (payload labeled grok_version 1.0.62) has subagent_model_inheritance_enabled true. User config has no [subagents.models] and no inheritance key. spawn_subagent in that mode has no model argument. A grok-just-code child (frontmatter grok-build-0.1) recorded effective_model_id grok-4.7. [subagents.models] pins still apply while inheritance is on. An explicit inheritance false in user config overrides the remote true on the next session start.
- Correction (mdu-68, same day): `[subagents.models]` now pins the fourteen `grok-build-0.1` names. Inheritance stays on. The table is read at the next grok process, so this session's children still inherit `grok-4.7`.

## 2026-12-02 (mdu-73 start)
- Live census: grok CLI 1.0.77 `grok models` now lists grok-4.7 (default), grok-4.7-build-fast, grok-4.6, grok-4.5 — grok-build-0.1 is GONE (probe: Error: Model unavailable). OpenCode xai registry adds grok-4.20-0309 variants; pi xai catalog = grok-4.3 / 4.5 / 4.6 / 4.7.
- Pricing (web, Nov 2026): grok-4.3 = $1.25 / $2.50 per 1M (1M ctx, cheapest live); grok-4.5 / 4.6 / 4.7 = $2 / $6 (cached: 4.5 $0.30, 4.6 / 4.7 $0.50); grok-4.7-build-fast = $4 / $12 — 2x flagship, Grok-Build-only id, excluded from Grok Build free quota; dead grok-build-0.1 was $1 / $2.
- User rulings 2026-12-02: config.toml [subagents.models] 14 pins → grok-4.5 (per-action approval granted with the ruling); OpenCode xai entries → xai/grok-4.3 (probed exact-OK same day).

## 2026-12-02 (mdu-73 complete)
- Live pins now: Grok-side bare grok-4.5 (15 frontmatter files across both repos + 14 config.toml pins, live spawn proof effective_model_id grok-4.5 in runs/mdu-73-retarget-bulk-pin/spawn-evidence.json); OpenCode-side xai/grok-4.3 (9 model fields). Registry-listed glm-5.2 / kimi-k2.7-code died same-day → user-approved expansion retargeted 9 base pins to glm-5.3 (5) / mimo-v2.6-pro (4), both exact-OK.
- Three registry-listed ids proved dead within one session-day (glm-5.2, kimi-k2.7-code, xai/grok-build-0.1); the only liveness gate runs at DEPLOY — new high suggestion 20261202-1 wants a session-start probe of every phase model id before the first spawn (apply-now for the next loop; unapplied definition-change recorded).
- Rotation-list caveat: docs/fallback-ladder.md and the ladder block in the 3 orchestrator mirrors still list glm-5.2 / kimi-k2.7-code as rotation options — any rotation to them now hard-fails; follow-up MDU needed to refresh the ladder list (byte-identical 3-mirror block + docs + skill + driver).
- Live spawn proofs must run AFTER the final deploy (QA F1: the mdu-73 spawn passed against pre-retarget installed trees — no harm, pin-override proven, but ordering is now recorded as a standing rule).
- Stale ~/.config/opencode/opencode.json.bak + opencode.go.json (dead-id carriers, non-live) deleted 2026-12-02 with user approval; snapshots in /tmp/opencode/mdu-73/stale-backups/.


## 2026-12-03 (mdu-71 complete)
- MDU-71 folded the D5 display-integrity clause byte-identically into the 3 trio coder carriers (overlays/grok/agents/ mdu-code + grok-mdu-code, overlays/prompts/ mdu-code), user-ruled both-sides scope; both thought-leadership-coach carriers are DECIDED zero-clause (pins in overlay tests/test_mdu_71_trio_fold.py, 18 cases; MDU-54 EXCLUDED_FILES updated to a decided class).
- OpenCode store regression: message content migrated out of session_message.data.content into a new session_part table (earliest row 2026-12-01T12:51Z) — session_signals v2 text/tool extraction structurally dead 3rd consecutive run (warn 20261202-2); treat text/tool kinds as UNKNOWN on opencode and probe session_part directly when denial/tool-error evidence matters.
- Overlay trio full-file overrides live only in overlays/ (no root grok/agents copies for mdu-code/grok-mdu-code/thought-leadership-coach); build copies are byte-equal to sources (full-file override precedence).

## 2026-12-03 (mdu-72)
- Exit-code contract update for `scripts/lib/resume_block.py validate`: exit 2 is now operational OR argparse usage (missing/unreadable/non-utf-8 fixture, bad argv) and is no longer usage-only; exit 1 is shape/JSON violations (including inline JSON that is not a top-level object); exit 0 canonical. This supersedes the "2 usage" wording in the 2026-10-27 note above.

## 2026-12-04 (mdu-76)
- OpenCode store migration now handled: session_part table (message_id pk1 / session_id / ordinal pk2 / type / call_id / time_created / time_updated / data TEXT JSON; 13,328 rows) is read by _v2_parts_by_message when inline content is empty; sqlite_master existence probe guards old stores; inline content wins. Live proof 91 text / 229 tool events. QA-flagged doc mismatch: design D6 named live-verification.json, artifact is live-probe.json.
- session_signals.py CLI accepts --session-id + --manifest; devops-verified working form: timeout 120 python3 (script) --harness opencode --session-id <id> --manifest <path>.
- QA plain-form retry discipline held again: 4 denials (bare cat, bare ls, redirect+semicolon, semicolon suffix), all retried once plain-form, all succeeded, zero re-routes.

## 2026-12-10 (ad-hoc: Ergo 401 triage)
- "Authorization header is missing" on bedrock-runtime = the AWS_BEARER_TOKEN_BEDROCK var is absent from the opencode SERVER process env ({env:...} expands in the server; empty ref → header omitted → Bedrock 401 access_denied). Triage: check /proc/<opencode serve --service pid>/environ; never print the value.
- Env delivery gotchas confirmed live: a long-lived opencode client process tree (parent spawned before the bashrc token line) propagates its stale env to every later-spawned serve process; fresh `env -i bash -ic` DOES load the var (bashrc line works). Token file ~/.aws/ergo-bearer-token hardened to 600 this run.
- Ergo endpoint liveness probe (no config needed): curl POST bedrock-runtime.<region>.amazonaws.com/openai/v1/chat/completions with the bearer token from the file → HTTP 200 proves key+IAM+region independent of opencode. Ergo burns tokens on reasoning first; max_tokens below ~30 returns empty content with finish_reason=length.

## 2026-12-29 (mdu-79)
- OpenCode orchestrator primary is opencode-go/deepseek-v4.1-flash since MDU-79 (user ruling 2026-12-18). Overlay experiment clone mimorchestrator is OpenCode-only on opencode-go/mimo-v2.6-flash. glm-5.3-flash remains on the rotation list and is not the orchestrator.

## 2026-12-29 (mdu-80)
- Overlay-only horizon agents: grok-horizon (Grok profile model grok-4.7, no OpenCode row, census allowlist dated 2026-12-29), horizon (opencode-go/deepseek-v4.1-flash), ergo-horizon (bedrock-runtime/us.amazon.ergo-1.0, existing exemption row, no new row). Full-file bodies do not inherit snippets. Stall guard is two cycles with no durable artifact other than horizon-plan.md unless a checklist item closed. Tool-step fuse is 460/500. Children keep the 50-step cap. Go probe 2026-12-29: OK, self-reported checkpoint 1214.

## 2026-12-29 (mdu-78)
- Skill extraction was analyzed and rejected. Claude deploy copies agent markdown only; skills install for OpenCode and Grok. Overlay global snippets are the always-on share path, and full-file overrides do not get those snippets re-applied. Report: docs/design/mdu-78-skill-extraction-analysis.md.
