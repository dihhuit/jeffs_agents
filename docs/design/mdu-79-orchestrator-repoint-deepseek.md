# MDU-79 — Repoint OpenCode orchestrator primary to DeepSeek V4.1 Flash 1017; add overlay-only `mimorchestrator` on MiMo-V2.6-Flash

**Status:** Designed — 2026-12-18 (design in-conversation this session; recorded deviation, see §9)
**User ruling (2026-12-18):** orchestrator primary repointed to `opencode-go/deepseek-v4.1-flash` (1017 checkpoint). A clone named `mimorchestrator` (exactly one 'o') is added **overlay-only** on `opencode-go/mimo-v2.6-flash` as an experiment surface. Overlay-only is confirmed feasible without re-architecting (§4), so the fallback "two agents in base" is not used.

## 1. Why (research grounding, this session 2026-12-17/18)

- BenchLM 2026-12-16: DeepSeek V4.1 Flash 1017 = 70.6 overall, #23, Supported-ranked (34 source families) vs GLM-5.3-Flash 57.8, #74 (33 families). Coding/agentic category gaps are corroborated by independent runs, not vendor claims alone.
- OpenCode Go Plus economics: DeepSeek = 86,700 est. req/5h, $200/mo allowance (highest raw limits on the plan); GLM-5.3-Flash = 18,900 / $180. Per-token cost ~2–2.5× higher on DeepSeek — the user confirmed usage has never approached caps, so the higher draw rate does not bind.
- MiMo-V2.6-Flash: 62.4 overall at $0.14/$0.28 per 1M on Go — best quality-per-token-dollar in the lineup; already the rotation's mid-tier workhorse (known behavior). Chosen for the experiment clone over MiMo-V2.6-Pro (Pro's premium is mostly eaten by token price; its independent agentic evidence is weaker).
- Cited evidence artifacts: `benchlm.ai/models/deepseek-v4-1-flash`, `benchlm.ai/models/mimo-v2-6-pro` (fetched 2026-12-17), opencode.ai console Go pricing page (fetched 2026-12-18).

## 2. Scope

- **Base repo:** orchestrator model repoint + bookkeeping (docs, registry, pin tests). No `prompts/` or `grok/agents/` content changes expected (the base `prompts/orchestrator.md` does not pin its own model — grep-verified 2026-12-18, only hit is the rotation list at line 213, which stays).
- **Overlay repo:** new `mimorchestrator` agent (OpenCode only). No change to grokestrator, ergo-orchestrator, or any Grok mirror. No overlay change needed for the repoint itself — the overlay build inherits the base orchestrator (orchestrator has no full-file override in `overlays/prompts/`).
- **Out of scope:** MDU-78 (skill-extraction analysis, stays queued behind this MDU), Claude-specific edits (regenerated at build), grokestrator/ergo models.

## 3. Base-repo touch-points (exact)

1. `opencode.json` `agents.orchestrator`: `"model": "opencode-go/glm-5.3-flash"` → `"opencode-go/deepseek-v4.1-flash"`; description tail `(Go mid, glm-5.3-flash)` → `(Go budget, deepseek-v4.1-flash)`. Temperature 0.2 and everything else unchanged.
2. `tests/test_mdu_47_definition_batch.py:240-241`: the pin asserts `orch["model"] == "opencode-go/glm-5.3-flash"` and the description tail — **retarget the pin to the new values** (keep the pin; do not delete it). Sweep tests/ for any other pin tying the orchestrator row to glm-5.3-flash before implementing (grep `orchestrator` + `glm-5.3-flash` in tests/).
3. `docs/fallback-ladder.md` (~line 60): row `glm-5.3-flash | live by construction — this repo's orchestrator runs on it (MDU-75)` → move "live by construction" to `deepseek-v4.1-flash (MDU-79)`; glm-5.3-flash row becomes rotation-list-only. Rotation list text itself unchanged (prompt parity).
4. `docs/model-registry.md`: update the `opencode-go/glm-5.3-flash` row ("not used" now genuinely true — it remains in the rotation list only) and the deepseek-v4.1-flash row (gains "orchestrator primary, MDU-79"); refresh last-verified dates.
5. `config/model-registry.txt`: `opencode-go/deepseek-v4.1-flash` already present (line 4) — no change expected; verify at build.
6. `FEATURE_BACKLOG.md`: mark this MDU Done at commit with the two commit SHAs (base + overlay), MDU-47-precedent style.

Precedent: MDU-47 (2026-11-01) did the inverse repoint (mimo→glm-5.3-flash) with the same touch-point shape.

## 4. Overlay-repo touch-points (exact)

Feasibility of overlay-only: build step 4 adds root `prompts/*.md` and `opencode.json` agents **only if the name is not already present** in the base — `mimorchestrator` is a new name, so no collision and no re-architecting. Confirmed against the workspace AGENTS.md build-precedence rules.

1. `mimorchestrator.md` under `overlays/prompts/`: copy of base `prompts/orchestrator.md` (post-MDU-79 state), byte-identical unless a model-specific line exists (none expected per §2); add nothing personal to it. No `overlays/grok/agents/` mirror (OpenCode-only experiment).
2. Overlay root `opencode.json`: new agent entry, mirroring the base orchestrator entry shape:
   `"mimorchestrator": { "mode": "primary", "model": "opencode-go/mimo-v2.6-flash", "description": "Experiment orchestrator clone — primary coordinator on MiMo-V2.6-Flash (Go mid)", "color": "#22d3ee", "system": "{file:./prompts/mimorchestrator.md}", ...same request body as base orchestrator }`.
3. Overlay test: pin that the overlay build output contains the `mimorchestrator` agent on `opencode-go/mimo-v2.6-flash` with its prompt file present, and that the base build output does **not** contain it (proves overlay-only placement).

## 5. Probes and gates (order matters)

1. Design-time liveness probes BEFORE any config change (20261030-1 discipline): one-shot exact-OK probe of `opencode-go/deepseek-v4.1-flash` and `opencode-go/mimo-v2.6-flash`; capture outputs in the run manifest notes.
2. Implement → review (code-reviewer, mid) → test-agent (both suites green; retargeted pin verified by mutation or negative test) → deploy (devops, mid): base build → overlay build → validator exit 0 both repos → `probe_models.py --refresh --gate` exit 0 → `deploy.sh` dry-run then `--force` → installed==build byte-identity including `mimorchestrator`.
3. Secret gate: base repo has **no** `scripts/lib/secret_scan.py` — apply the secret-scrub checklist manually to each staged diff (base and overlay commits); never report a scanner exit code for a repo that has none.
4. Prompt regression gate: triggers only if `prompts/` or `grok/agents/` files change. `overlays/prompts/` (new file, full-copy) is not a root `prompts/` change; if the implementer ends up touching any root prompt file, run `python3 scripts/lib/prompt_regression.py gate` before that commit.
5. Introspection at loop end; manifest per the inline contract; `run_ledger.py validate` exit 0; manifest records top-level `model: opencode-go/deepseek-v4.1-flash` matching the new `opencode.json` (20261026-2 audit line).

## 6. Acceptance criteria (QA grades against these)

1. **AC-1** Base `opencode.json` orchestrator row: model `opencode-go/deepseek-v4.1-flash`, updated description; retargeted pin test green; no other agent row changed.
2. **AC-2** Bookkeeping consistency: `docs/fallback-ladder.md`, `docs/model-registry.md` reflect the repoint with fresh dates; `config/model-registry.txt` covers both live models; grep sweep shows no live doc or test still claiming glm-5.3-flash is the orchestrator's model (historical/introspection records excluded as dated history).
3. **AC-3** `mimorchestrator` exists ONLY in the overlay: present in overlay `opencode.json` + the `mimorchestrator.md` prompt under `overlays/prompts/`, absent from base sources and base build output; overlay pin test green; both build validators exit 0.
4. **AC-4** Deploy: probe gate exit 0 (both Go models live); `deploy.sh` dry-run and `--force` exit 0; installed==build byte-identity includes `mimorchestrator`; deployed orchestrator model confirmed `opencode-go/deepseek-v4.1-flash`.
5. **AC-5** Full suites green in both repos; run manifest complete per the inline contract with `qa_grade` PASS and matching top-level `model` field; secret-scrub checklist applied to both commits.
6. **AC-6** Memory books: `decisions.md` ADR-lite entry (user ruling), `project.md` fact line (orchestrator primary = deepseek-v4.1-flash since MDU-79), workspace `AGENTS.md` backlog line updated (MDU-79 done, MDU-80 becomes queue head, MDU-78 stays behind MDU-80).

## 7. Risks / notes

- DeepSeek on Go requires workspace privacy setting = Global regions (documented 2026-12-18); if the picker hides the model, check that first — not a code defect.
- After deploy, the OpenCode input box will show DeepSeek V4.1 Flash for orchestrator sessions and the subagent display behavior is unchanged (subagent models are per-agent config, never shown there).
- The two-repo commit rule applies: base first, overlay second, one push each.
- MDU-78 remains queued; this MDU does not touch its subject matter.

## 8. Suggested agents

just-code (base edits + overlay clone, budget), code-reviewer (mid), test-agent (pins, budget), devops (build/deploy, mid), qa (validation, mid). orchestrator primary for THIS MDU's execution session may remain whatever the next session starts on — the repoint lands via config, not via a live session switch mid-run.

## 9. Design-phase deviation record

Design conducted in-conversation by the orchestrator instead of dispatching the architect, justified under the 2026-10-31 allowance criterion: (a) all design inputs were gathered live in this session (BenchLM pages, Go pricing page, opencode.json, tests, backlog, fallback ladder, model registry), (b) the MDU is a config-repoint + full-file copy, diagnosis/recommendation-shaped rather than new-code-shaping, and (c) this §9 records the deviation. No architect spawn.
