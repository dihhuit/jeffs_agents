# MDU-73 — Retarget the dead `grok-build-0.1` bulk pins to live ids

Date: 2026-12-02 · Status: design · Backlog row: `FEATURE_BACKLOG.md` MDU-73 (queue head)
Files surveyed: repo greps over both repos for `grok-build-0\.1` (full hit list below, self-verified),
targeted reads of `scripts/lib/validate.py` (L26, L218-235), `scripts/lib/probe_models.py` (grep),
`pi/port-config.json` (L38-51), `config/model-registry.txt` (L52-57), `README.md` (L140-159),
`skills/session-introspect/scripts/session_signals.py` (L723-730), overlay `opencode.json` windows
around all 8 hits, base tests `test_mdu_68_bulk_model_pin.py` (L36-169, L273-283),
`test_grok_model_allowlist.py`, `test_mdu_45_grok_review_registry.py`, `test_mdu_40_paid_default.py`
(hash fixtures — hermetic, no id pins), `test_mdu_56_pi_port.py` (Gate C), overlay tests
`test_mdu_68_overlay.py`, `test_mdu_40_overlay_paid_default.py`, `test_mdu_42_grok_xai.py`,
`evals/README.md` (snapshot protocol). `prompts/orchestrator.md` grep-verified free of the dead id.

## §1 Census (20261030-3 rule — grep-derived, self-verified)

### 1a. Live retarget — base repo ($WORKSPACE/open-agent-definitions)

| Surface | Hits | Disposition |
| --- | --- | --- |
| `grok/agents/` frontmatter L3 | `just-code`, `grok-review`, `devops`, `code-reviewer`, `qa`, `ui-ux-designer`, `test-agent`, `research` (8 files) | `model: grok-build-0.1` → `model: grok-4.5` |
| `grok/agents/orchestrator.md` | L159,163,168,172,180,184,188 role lists; L192 bulk-vs-flagship sentence; L193 pin clause | rewrite to grok-4.5 (§4a) |
| `opencode.json` | L1151 (`grok-review` model) | → `xai/grok-4.3` |
| `config/model-registry.txt` | L55 row `xai/grok-build-0.1` | replace row with `xai/grok-4.3` (snapshot = ids in use) |
| `README.md` | L143 (grok-review row), L158 (two-rung wording) | reword (§4g) |
| `docs/model-registry.md` | L254, L293 | reword + dated evidence |
| `scripts/lib/validate.py` | L26 `GROK_MODEL_ALLOWLIST` | drop `grok-build-0.1` (§4e) |
| `scripts/lib/probe_models.py` | none (generic) | no code change; probes whatever `xai/*` ids the config carries (L348-364, L551-567) — new ids auto-probed |
| `pi/port-config.json` | L43-44 (`model_notes` key + text), L120 (terms) | rekey + reword (§4d) |
| `tests/fixtures/pi_golden/` | `orchestrator.md` L189-223; 8 role goldens L34; `roster.md` L42-58 | regenerate via `./build.sh`, never hand-edit |
| `tests/test_mdu_68_bulk_model_pin.py` | L36, L50, L55, L59, L134, L147-153, L273-283 | update constants + census semantics (§5) |
| `tests/test_grok_model_allowlist.py` | L24 `EXPECTED_ALLOWLIST`, L40 `BULK_MODEL`, L41 `RETIRED_MODELS`, L86-87, L111 comments | update (§4f) |
| `tests/test_mdu_45_grok_review_registry.py` | L34, L64, L113, L127, L132, L234, L255 | fixture/assert swap → grok-4.5 / xai/grok-4.3 |
| `skills/session-introspect/scripts/session_signals.py` | L727-729 suggestion string | reword to grok-4.5 (user-facing, live) |

### 1b. Live retarget — overlay repo ($WORKSPACE/opencode_agents)

| Surface | Hits | Disposition |
| --- | --- | --- |
| `opencode.json` | L8 `grok-just-code`, L38 `grok-test-agent`, L58 `grok-code-reviewer`, L222 `grok-devops`, L242 `grok-qa`, L384 `grok-research`, L416 `grok-ui-ux-designer`, L499 `grok-mdu-code` | all → `xai/grok-4.3` |
| `grok/agents/` frontmatter L3 | `grok-just-code`, `grok-test-agent`, `grok-devops`, `grok-qa`, `grok-research`, `grok-ui-ux-designer` (6) | → `model: grok-4.5` |
| `overlays/grok/agents/grok-mdu-code.md` | L3 | full-file override → `model: grok-4.5`. Stays UNPINNED in config.toml (MDU-68 decision; not among the 14 user-ruled keys) |
| `grok/agents/grokestrator.md` | L138-145 role lists, L146 bulk sentence, L147 pin clause | rewrite, byte-identical shared clause with base (§4a) |
| `tests/test_mdu_68_overlay.py` | L25 clause constant, L136, L145-151 census, L254+L258-262 non-pin-key asserts | update constants; non-pin-key asserts for grok-mdu-code stay (§5) |
| `tests/test_mdu_40_overlay_paid_default.py` | L51-61 `LIVE_OK_MODELS` | swap `xai/grok-build-0.1` → `xai/grok-4.3` |
| `tests/test_mdu_42_grok_xai.py` | L104 fixture | fixture model → `xai/grok-4.3` |
| `build/` copies | many | GENERATED — never edit; regenerate via `./build.sh` |

### 1c. Excluded as frozen/historical (name + reason)

- `docs/design/` mdu-25, mdu-39 (L170), mdu-41 (L56), mdu-45, mdu-56 (L86,195,224), mdu-58, mdu-65 (L34), mdu-68 (incl. its toml/clause fences — the tests stop reading values/clauses from it, see §5), mdu-69 (L21); overlay `docs/design/mdu-44` (L70) — historical design records; evidence of record, never edited.
- `FEATURE_BACKLOG.md` L350, 362, 521, 524, 655 — historical rows; only the MDU-73 row (L671-683) gets a Status/Done line at commit.
- `.agents/memory/*` (decisions, project, session files) — append-only; retarget facts go in NEW entries, never edits to L46/75/149-154/208-215 etc.
- `agent-improvements.md` historical notes L696, 703, 749, 1029-1032, 1080, 1198, 1266, 1282 — evidence of record. EXCEPTION (live): the 20261114-3 suggestion (§5).
- `docs/pi-parity.md` L48 — "grok-build-0.1 is never a hard dependency" remains true post-retarget; no edit.

### 1d. Outside git — user machine (approval granted 2026-12-02)

`~/.grok/config.toml` `[subagents.models]` L48-62: 14 keys (`code-reviewer`, `devops`, `grok-devops`, `grok-just-code`, `grok-qa`, `grok-research`, `grok-review`, `grok-test-agent`, `grok-ui-ux-designer`, `just-code`, `qa`, `research`, `test-agent`, `ui-ux-designer`), all values `grok-build-0.1` → all `grok-4.5`. Values only; keys and `[subagents.toggle]` untouched. Bare values match the bare frontmatter ids.

## §2 Probe + pricing evidence (2026-12-02, orchestrator session — verbatim, do NOT re-run)

- Grok CLI 1.0.77 `grok models`: grok-4.7 (default), grok-4.7-build-fast, grok-4.6, grok-4.5. `grok-build-0.1` ABSENT.
- OpenCode xai registry: `xai/grok-4.20-0309-non-reasoning`, `xai/grok-4.20-0309-reasoning`, `xai/grok-4.20-multi-agent-0309`, `xai/grok-4.3`, `xai/grok-4.5`, `xai/grok-4.6`, `xai/grok-4.7`.
- `pi --list-models xai`: grok-4.3 (1M ctx), grok-4.5, grok-4.6, grok-4.7 (500K).
- Probes: `timeout 90 opencode run -m xai/grok-build-0.1 ...` → `Error: Model unavailable: xai/grok-build-0.1` (DEAD). Exact-OK (`OK`): `xai/grok-4.3`, `xai/grok-4.5`, `xai/grok-4.20-0309-reasoning`. `xai/grok-4.7-build-fast` → Model unavailable in OpenCode (Grok-Build-only id).
- Pricing (web, Nov 2026): grok-4.3 $1.25/$2.50 per 1M (1M ctx, cheapest live); grok-4.5/4.6/4.7 $2/$6 (cached: 4.5 $0.30, 4.6/4.7 $0.50); grok-4.7-build-fast $4/$12 (2× flagship, excluded from Grok Build free quota); dead grok-build-0.1 was $1/$2.

## §3 User rulings (both 2026-12-02)

1. **Grok CLI config.toml pins** (14 names) → **grok-4.5**. Per-action approval for the config.toml edit granted with this ruling.
2. **OpenCode xai entries** (base grok-review + overlay grok-* agents) → **xai/grok-4.3**.

Rationale on record: grok-4.5 is the live Grok CLI bulk rung the 14 pins serve (bare ids match the config fence); grok-4.3 is the cheapest live OpenCode xai id, exact-OK probed, and 1M ctx suits long review/code bodies.

## §4 Retarget plan per surface

### a. Grok mirror wording (base `grok/agents/orchestrator.md`, overlay `grok/agents/grokestrator.md`)

- Role lists L159-188 / L138-145: `(grok-build-0.1)` → `(grok-4.5)`.
- Bulk-vs-flagship sentence (L192 / L146): "Grok Build currently exposes `grok-4.7` (flagship), `grok-4.6`, and `grok-4.5` (cheaper bulk rung). Bulk profiles use `grok-4.5`; flagship `grok-4.7` is for the orchestrator, architecture, and mid/pro roles." Overlay variant keeps its TOKEN FRUGALITY prefix and trailing clauses verbatim.
- Pin clause (L193 / L147): byte-identical in both files before and after; only the two id literals change: "A bulk profile (frontmatter `grok-4.5`) whose `effective_model_id` is `grok-4.7` is a tier miss." All other words unchanged (semantics preserved: grok-4.7 is still the flagship id a tier miss would surface as). Verify parity with a diff of the extracted line across the two files.
- `prompts/orchestrator.md` (OpenCode side): untouched — grep-verified it carries no dead id.

### b. Registry / config JSON

- Base `opencode.json` L1151 and overlay 8 hits → `xai/grok-4.3`. `xai/grok-4.7` flagship entries untouched.
- `config/model-registry.txt` L55: replace `xai/grok-build-0.1` with `xai/grok-4.3` (keeps the model-refs validator green; the snapshot lists in-use ids).

### c. Validator (`scripts/lib/validate.py` L26)

`GROK_MODEL_ALLOWLIST = {"grok-4.7", "grok-4.6", "grok-4.5"}` — drop `grok-build-0.1` only (dead id must fail the allowlist after the change). Keep `grok-4.6` (MDU-16 allowlist parity). Add nothing: the check (L218-235) validates bare frontmatter ids only; `xai/grok-4.3` is not a bare frontmatter id anywhere. A grok-4.5 profile now passes (already a member).

### d. pi port (base only)

- `pi/port-config.json` L43-44: rekey `grok-build-0.1` → `grok-4.5`, new text: "Intended rung grok-4.5 (bulk). Verify with `--list-models`; pi's xai catalog also lists the cheaper grok-4.3 (1M ctx) — note the cost delta if pi runs a different rung. Never block on model choice." Keeps the verify-with-list-models discipline (grok-4.5 IS in pi's catalog, so the old "lacks it" fallback no longer applies).
- L120 terms: `grok-build-0.1` → `grok-4.5` in the terms list.
- Regenerate `tests/fixtures/pi_golden/` + `build/pi` via `./build.sh` (`gen_pi_templates.py`); Gate C (23 pins, `test_mdu_56_pi_port.py` L266+) stays green because goldens are generator output.

### e/f. Tests — see §5. g. Docs

- `README.md` L143: "(xai/grok-4.3)". L158: "Flagship roles run grok-4.7; bulk roles (…8 names…) run grok-4.5 (MDU-25 split; retargeted from the dead grok-build-0.1 by MDU-73). grok-4.6 remains allowlisted."
- `docs/model-registry.md` L254: `xai/grok-4.3` for build roles. L293 row: ids → `xai/grok-4.7`, `xai/grok-4.3`; probe-evidence cell dated 2026-12-02.
- `session_signals.py` L727-729: "Use grok-4.5 or the Go default for bulk coding, test, review, QA, devops, research, and UI. Keep grok-4.7 for the orchestrator, architecture, and mid/pro roles." (Build copy regenerates.)

## §5 Suggestion 20261114-3 closure + same-cycle pin updates (20261201-1)

End-state after QA PASS: the `20261114-3` id line in `agent-improvements.md` flips `- [ ]` → `- [x]` with `**RESOLVED 2026-12-02 (mdu-73)**` (retarget executed: 14 config pins + both mirrors' frontmatter to grok-4.5; registry twins to xai/grok-4.3); the L1034 note gains one dated sentence recording the MDU-73 retarget as the closing step. Same-cycle test updates (do not land wording without them):

- `tests/test_mdu_68_bulk_model_pin.py` L50/L55 (checked/unchecked id-line literals) → the resolved literal; L273-283 assertions flip: the unchecked form must be ABSENT, the checked RESOLVED line PRESENT. L36 clause literal → new wording; L59 note literal → updated L1034 note text.
- Census semantics (both repos' mdu-68 tests): the tests currently read the pin fence VALUES and the clause from the frozen `docs/design/mdu-68-bulk-model-pin.md`. The frozen doc is NOT edited. Change the tests to use the frozen fence as a KEY list only (values ignored, documented as historical) and carry the new clause/note literals in the test files; add a parity assert that base `grok/agents/orchestrator.md` and overlay `grok/agents/grokestrator.md` contain the identical new clause line. L134/L147-151: `grok-build-0.1` → `BULK_MODEL = "grok-4.5"`; `assert bulk` now asserts the retargeted frontmatter set is non-empty and every grok-4.5 frontmatter name is a fence KEY (base: 8 names; overlay: the 6 pinned grok-* names). `grok-mdu-code` stays exempt (L254, L258-262 non-pin-key asserts unchanged; the exempt profile carries grok-4.5 frontmatter but no pin — document in the test docstring).
- `tests/test_grok_model_allowlist.py`: `EXPECTED_ALLOWLIST` = {"grok-4.7","grok-4.6","grok-4.5"}; `BULK_MODEL = "grok-4.5"`; `RETIRED_MODELS = {"grok-4.6"}` (grok-4.5 leaves retirement by user ruling — it is a paid xai id); L86-87 comment rewrite.
- `tests/test_mdu_45_grok_review_registry.py`: fixture default `grok-4.5`, asserts `xai/grok-4.3`; L234/L255 literals updated.
- Overlay: `test_mdu_68_overlay.py` L25/L136/L145-151 constants; `test_mdu_40_overlay_paid_default.py` L51-61; `test_mdu_42_grok_xai.py` L104.

## §6 Runbook (ordered; D11)

1. Snapshot prompt-regression traces BEFORE any mirror edit: `timeout 120 python3 scripts/lib/prompt_regression.py snapshot --out /tmp/opencode/mdu-73/before.json` (base repo).
2. Base edits (§1a): frontmatter ×8, orchestrator.md, opencode.json, model-registry.txt, validate.py, port-config.json, README, docs/model-registry.md, session_signals.py, base tests (§5). No golden hand-edits.
3. Base: `python3 -m pytest tests/ -q` then `./build.sh` (regenerates goldens, build/pi, build/agents). Re-run suite; Gate C green.
4. Overlay edits (§1b): opencode.json ×8, grok/agents ×6, `overlays/grok/agents/grok-mdu-code.md`, grokestrator.md, overlay tests (§5). Overlay: `./build.sh` (runs base build + merge) then overlay suite.
5. Probe gates (any model-id change invalidates `config_sha256`):
   - base: `timeout 300 python3 scripts/lib/probe_models.py --refresh --gate --config build/opencode.json`
   - overlay: `timeout 300 python3 ../open-agent-definitions/scripts/lib/probe_models.py --refresh --gate --config build/opencode.json --report config/model-probe-report.json`
   Expect `xai/grok-4.3` exact-OK in both; `xai/grok-build-0.1` must no longer appear as a target.
6. Validator (base script, both repos) + prompt-regression diff: `timeout 120 python3 scripts/lib/prompt_regression.py diff /tmp/opencode/mdu-73/before.json` — post-edit snapshot first (`after.json`); the only acceptable diffs are the retargeted role-list/sentence/clause hunks; anything else is a regression → revert hunk.
7. Secret gates: base `scripts/lib/secret_scan.py` (if wired into build) + manual scrub of the diff; overlay has NO secret-scan script — manual checklist (§8).
8. Commits: base first, then overlay, separately (conventional subjects tagged mdu-73). Push both.
9. Deploy: `./deploy.sh --force` (overlay). Installed-tree verification: diff installed `~/.grok/agents/` + `~/.config/opencode/` against `build/`.
10. User config edit (orchestrator/devops session — NOT a child; children cannot reach external `~/.grok`): apply the 14-value retarget, verify with tomllib: keys == the 14, all values == `grok-4.5`, `[subagents.toggle].grokestrator` true, no `default_model` key.
11. Live bulk spawn proof (AC-5): same session, one-shot `timeout 120 grok -p` run where the active agent spawns exactly one bulk child (grok-just-code) with a minimal task ("Reply with exactly: OK"-class). A growing reasoning trace is progress — do not cancel (MDU-69 rule). Evidence: child subagent meta `effective_model_id == "grok-4.5"`, `effective_context_source` recorded. Artifacts: `runs/mdu-73/spawn-proof.md` (child meta JSON inlined) + manifest phase note. Config pins are read by the NEXT grok process, so this spawn must start after step 10.
12. Record new `.agents/memory/` entries (append-only) + flip 20261114-3 per §5 + backlog row Status/Done line.

## §7 Acceptance criteria (map to backlog row MDU-73)

1. **AC-1 Census** — §1 lists every live dead-id reference in both repos + config.toml with disposition (retarget / excluded-frozen + reason); counts self-verified by grep.
2. **AC-2 Probe evidence** — §2 recorded verbatim and dated; chosen ids live-probed before implementation (20261030-1 rule satisfied by the attached orchestrator probes; no re-probe needed except the deploy-time gate).
3. **AC-3 No live dead-id pins** — grep of live surfaces (sources, configs, validator, registry snapshot, session_signals, user config) returns zero `grok-build-0.1` outside frozen/excluded paths; build + deploy evidence shows installed trees byte-match `build/` in both repos.
4. **AC-4 20261114-3 closed** — suggestion updated and every test pinning its state updated in the same cycle (20261201-1); pin-clause wording rewritten in both mirrors, byte-identical parity asserted.
5. **AC-5 Gates + live proof** — base + overlay suites green; probe gates exit 0 in both repos with the new ids exact-OK; prompt-regression gate green (retarget-only diffs); live bulk spawn shows `effective_model_id == "grok-4.5"` (not grok-4.7), artifact under `runs/mdu-73/`.

## §8 Risks / gotchas

- **Secret-scan path lexemes**: in this doc and in commit messages, keep paths inside backticks/tables and repo-relative; never bare `$WORKSPACE/open-agent-definitions/grok/agents`-style long compounds in prose — split multi-segment compounds or backtick them. Overlay diffs must be manually scrubbed (no `scripts/lib/secret_scan.py` there): check for token-shaped strings introduced by the JSON edits and config.toml excerpts pasted into evidence files.
- **Prompt-regression gate fires** on the grok mirror edits (role lists, sentence, clause are gated trace content). Full snapshot→edit→snapshot→diff protocol (§6 step 1/6); a wording tweak beyond the retargeted ids is a regression.
- **Probe-hash invalidation**: both `opencode.json` changes invalidate `config_sha256`; the `--refresh --gate` runs are mandatory, not optional, and the overlay report path is machine-local/gitignored (`config/model-probe-report.json`).
- **Free-quota class risk**: grok-4.5 (unlike grok-4.7-build-fast) may draw on the Grok Build free quota — the MDU-40 cap-fail class. Accepted by user ruling; watch for tier/cap errors in the live spawn proof and record any occurrence in memory, not as a retarget failure.
- **grok-mdu-code asymmetry**: its OpenCode twin becomes xai/grok-4.3, its Grok frontmatter becomes grok-4.5, and it gains NO config.toml pin — intentional (MDU-68 decision + 14-key ruling). The rewritten census tests must keep the exemption or they will fail.
- **Frozen-doc coupling**: mdu-68 tests read the frozen design doc's fences; stop reading values/clauses from it (§5) rather than editing a frozen record.
- **Memory is append-only**: retarget facts are new `.agents/memory/` entries; never rewrite existing lines. `agent-improvements.md` historical notes stay byte-untouched.
- **Ordering**: config.toml edit AFTER the code deploy (pins reference ids the installed trees must already carry), and the live spawn in the NEXT grok process (§6 steps 10-11).
- **Cost delta**: grok-4.5 is 2× the dead id ($2/$6 vs $1/$2) and grok-4.3 is 1.25× — accepted; still far below flagship grok-4.7 fallback drift that motivated the MDU.
