# MDU-74 — Ergo orchestrator split on the user's personal AWS Bedrock

Date: 2026-12-10 · Status: design · Backlog row: `FEATURE_BACKLOG.md` MDU-74 (queue head)
Scope: design only — no code, config, or AWS change is made here. Paths below are
repo-relative under `$WORKSPACE/` (base = `open-agent-definitions/`, overlay = `opencode_agents/`).

Files surveyed: base — `FEATURE_BACKLOG.md` L685-706 · `runs/mdu-74-ergo-split/probe-evidence.md` ·
`prompts/orchestrator.md` · `opencode.json` L1-40, L85-144 + model-ref grep · `scripts/lib/validate.py`
L240-419, L556-625, L640-729 · `scripts/lib/model_registry.py` L36-115 · `scripts/lib/probe_models.py` ·
`scripts/build.sh` (grep) · `schemas/opencode.schema.json` (grep) · `docs/design/mdu-73-*.md` L1-30.
overlay — `scripts/build.sh` · `scripts/deploy.sh` · `scripts/lib/merge_opencode.py` ·
`scripts/lib/overlays.sh` L60-77 · `scripts/lib/validate.py` (wrapper) · `scripts/lib/check_grok_xai.py`
(grep) · `overlays/manifest.json` · `overlays/opencode-mcp.json` · `opencode.json` L1-15 ·
`overlays/prompts/` + `tests/` listings.

Locked rulings (user 2026-12-03 + 2026-12-10, probe-evidence.md — do not re-litigate): region
us-east-1 · profile id `us.amazon.ergo-1.0` · output limit 32768 · key in `AWS_BEARER_TOKEN_BEDROCK`
(shell rc) · dedicated IAM user, minimal policy · overlay-only agent · subagent spawns stay on
`opencode-go`/`xai` · AWS mutating steps pre-approved (account 273605041241, confirm-before-every-call).
Ergo's base id `amazon.ergo-1.0` is uncallable (cross-region profiles only); it always reasons
(`reasoningEffort: none` → HTTP 400); Bedrock API keys are bearer tokens, Region-bound at creation.

## D1 — IAM identity + policy

**Decision (2026-12-10):** one IAM user `ergo-orchestrator`, one inline policy
`ergo-orchestrator-invoke`. No groups, roles, or IAM access keys (auth is a Bedrock API key, not SigV4).

```json
{ "Version": "2012-10-17", "Statement": [
  { "Sid": "ErgoInvokeProfiles", "Effect": "Allow",
    "Action": ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
    "Resource": [
      "arn:aws:bedrock:*:273605041241:inference-profile/us.amazon.ergo-1.0",
      "arn:aws:bedrock:*:273605041241:inference-profile/global.amazon.ergo-1.0"] },
  { "Sid": "ErgoBearerToken", "Effect": "Allow",
    "Action": ["bedrock:CallWithBearerToken"], "Resource": "*" } ] }
```

CLI (devops, `--profile safekids`, account id re-confirmed before every call, abort on mismatch):
`aws iam create-user --user-name ergo-orchestrator` → `aws iam put-user-policy --user-name
ergo-orchestrator --policy-name ergo-orchestrator-invoke --policy-doc <file>`.

**Rationale:** least privilege covering both researched failure modes — the official-policy gotcha
(InvokeModel alone 403s every bearer-token call without `bedrock:CallWithBearerToken`) and
profile-ARN scoping. Region `*` inside the two ARNs matches AWS's cross-region-profile convention;
devops must paste the exact ARN strings from `aws bedrock list-inference-profiles` (both already
ACTIVE in us-east-1 per probe evidence) rather than trust this doc's casing, and verify the
`CallWithBearerToken` resource shape against the AWS Bedrock coding-tools guide. Both profiles are
granted: the locked pick is `us.*`; `global.*` is the fallback if US capacity 429s.

## D2 — Provider block + deploy safety

**Decision (2026-12-10):** the provider block rides the overlay build via a NEW
`overlays/opencode-provider.json`, merged by a new `--overlay-provider` argument in overlay
`scripts/lib/merge_opencode.py` (same deep-merge shape as `--overlay-mcp`), wired in
`build_opencode_json()` in overlay `scripts/build.sh`. No secret material — env reference only:

```json
"provider": { "bedrock-runtime": {
  "npm": "@ai-sdk/openai-compatible",
  "name": "AWS Bedrock Ergo (personal)",
  "options": { "baseURL": "https://bedrock-runtime.us-east-1.amazonaws.com/openai/v1" },
  "apiKey": "{env:AWS_BEARER_TOKEN_BEDROCK}",
  "limit": { "output": 32768 },
  "models": { "us.amazon.ergo-1.0": { "name": "Amazon Ergo 1.0 (US profile)" } } } }
```

No `contextWindowTokens` in v1: research gives no confirmed figure and OpenCode reads provider
metadata; add one only if the exit proof shows truncation. Implementer verifies exact field names
against opencode v2.4.3 provider docs (`npm`, `options.baseURL`, `apiKey` env form, `limit.output`
are the researched essentials).

**Deploy-safety rationale:** overlay `deploy.sh` L232 copies `build/opencode.json` wholesale over
`~/.config/opencode/opencode.json` — any manual edit there is wiped on the next `--force`. The block
must therefore be generated into the build output, which `merge_opencode.py` already does for the
MCP overlay; `--overlay-provider` reuses that proven, deploy-safe path. Rejected: (a) piggybacking
the `provider` key on `overlays/opencode-mcp.json` — zero code, but the flag/filename would lie
about carrying non-MCP data; (b) documenting a manual re-add after each deploy — fragile (backlog
row says so) and the first forgotten re-add silently kills every Ergo session.

**CORRECTED 2026-12-10 (fix cycle 2, live-proven):** the researched `npm`/`options`/top-level
`apiKey` shape is dead on opencode v2.4.3 — every call failed "Authorization header is missing".
The live-proven shape is the current V2 docs form: `providers` (plural) + `package`
(`@opencode/ai/providers/openai-compatible`) + `settings.baseURL` + `settings.apiKey` env-ref, with
`limit.output` moved into the MODEL entry (`models.us.amazon.ergo-1.0.limit.output`, since `limit`
is a model-level field in V2). Isolated HOME test: temp config with the V2 shape → Ergo replied OK.
No `contextWindowTokens` in v1 stands (revisit only if the exit proof shows truncation).

## D3 — Overlay-only agent entry + prompt derivation

**Decision (2026-12-10):** two overlay files, zero base-repo prompt edits.
1. Prompt body `overlays/prompts/ergo-orchestrator.md` — full file;
   `install_overlay_full_files` copies every `overlays/prompts/*.md` into `build/prompts/`,
   new names included (overlays.sh L66-76).
2. Agent row in the overlay root `opencode.json` `agents` (the `--merge-agents` path; base names
   win, new names install — merge_opencode.py L32-64). `merge_agents` reads only `agents`, so the
   build keeps `default_agent: "orchestrator"` (never `ergo-orchestrator`):

```json
"ergo-orchestrator": {
  "mode": "primary",
  "description": "Personal experiment: orchestrator on Amazon Ergo via Bedrock (overlay-only)",
  "model": "bedrock-runtime/us.amazon.ergo-1.0",
  "color": "#f59e0b",
  "system": "{file:./prompts/ergo-orchestrator.md}",
  "request": { "body": { "temperature": 0.2 } },
  "permissions": [ mirror the base orchestrator row verbatim ] }
```

**Prompt derivation rule** — copy base `prompts/orchestrator.md` in full, then exactly these deltas:
- Provenance header: derived-from path + base commit sha; the base prompt-regression gate does NOT
  catch overlay drift, so re-derive on any base orchestrator.md change (manual discipline, pinned in D7).
- Identity line: "You are the Ergo Orchestrator — running on
  `bedrock-runtime/us.amazon.ergo-1.0` (personal AWS Bedrock experiment, overlay-only)."
- Model-selection table UNCHANGED (locked ruling), plus one pointer clause: "This agent runs on
  Ergo; every delegation below stays on the paid `opencode-go`/`xai` set. Never spawn a subagent
  on `bedrock-runtime`."
- Dispatch-truth sentence (base L261) extended: "`ergo-orchestrator` itself is
  `bedrock-runtime/us.amazon.ergo-1.0` in the OpenCode harness."
- Paid-spawn ladder unchanged, plus: "bedrock-runtime spawns are forbidden, so the ladder never
  applies to them."
- Inline the overlay global-snippet bodies (token-frugal, safety-guardrails, repo-ownership) —
  full overlay files get no snippet pass (overlays.sh L63-65).

**No-leak rules:** never edit base `prompts/orchestrator.md` for this MDU — the ergo prompt is a
derived copy, not a base variant. No grok mirror (Bedrock unreachable from the grok CLI; parity
skips stems absent from `GROK_MIRRORS`, and the grok registry census is one-directional). The
generated `claude/agents/ergo-orchestrator.md` is accepted as inert (`gen_claude_agents.py` omits
`model`); excluding it would add a special case for one experiment.

## D4 — Gate compatibility

1. **Paid census** (base `scripts/lib/validate.py` L574-617): any agent model not starting
   `opencode-go/`/`xai/` errors (L598). **Decision:** a dated exemption mechanism — validate.py
   loads `<build_dir>/model-exemptions.json` when present; each entry needs `{model, date, reason}`
   matching the agent's model EXACTLY, else validation fails (malformed/stale entries fail closed).
   Overlay build.sh copies `overlays/model-exemptions.json` (the dated ergo entry) into
   `build/model-exemptions.json`. No file → base behavior byte-identical: the public repo carries
   the mechanism, zero personal entries. Rejected: extending `PAID_PROVIDER_PREFIXES` (globally
   weakens fail-closed); a hardcoded dated map in base validate.py (leaks a personal row into the
   public base); forking the validator (forbidden — the thin overlay wrapper stays authoritative).
2. **Model-registry refs** (validate.py L554-563 → model_registry.py L106-111): the same exemption
   file covers the "references unknown model" error — one mechanism, no `--snapshot` duplication.
3. **Probe gate** (base `scripts/lib/probe_models.py`): `collect_models` groups `bedrock-runtime`
   (L103-119); rule 6 grades it warn-only (L574-581) — no code change. `config_sha256` (L122-134)
   covers agent adds, so the overlay report re-reds until a same-cycle `--refresh --gate`. Warn-only
   is the right trade: the deploy gate must not hinge on a personal experiment's bearer-token
   availability; Ergo's proof of life is the D5 live evidence instead.
4. **Grok-xAI hard rule** (overlay `scripts/lib/check_grok_xai.py` L33-35): `ergo-orchestrator` is
   not grok-named → unaffected; the xai rule stays fail-closed for grok-* and is pinned untouched (D7).

Also verified: root schema `additionalProperties: true` (provider key passes); `FREE_MODEL_TOKENS`
cannot match `us.amazon.ergo-1.0`; pi generates from `grok/agents` (unaffected); `validate_opencode`
resolves the new prompt ref (overlays.sh installs it); `opencode debug agents` (deploy validation)
fails loudly on a malformed provider block — the real-CLI safety net.

## D5 — Smoke + exit proof

**Pre-OpenCode curl** (user shell, after D6 step 2; secret expands at runtime, never inline;
`/tmp/opencode` is the sanctioned tmp dir):

```bash
curl -sS -o /tmp/opencode/ergo-smoke.json -w '%{http_code}\n' \
  -X POST "https://bedrock-runtime.us-east-1.amazonaws.com/openai/v1/chat/completions" \
  -H "Authorization: Bearer ${AWS_BEARER_TOKEN_BEDROCK}" \
  -H "Content-Type: application/json" \
  -d '{"model":"us.amazon.ergo-1.0","max_tokens":8192,
       "messages":[{"role":"user","content":"Reply with exactly: OK"}]}'
```

Pass: HTTP 200 + `choices[0].message.content` contains `OK`. Error map: 403 AccessDenied →
`CallWithBearerToken` missing; 404/ValidationException → profile/region mismatch (base id never
works); 429 → quota (drop `limit.output` below 32768); 200 with empty content → reasoning consumed
the budget, re-run with a higher `max_tokens` (≥8192 per research).

**Exit proof** (headless, in one of the user's real projects; `< /dev/null` per the SSH gotcha;
region is embedded in baseURL — if a region-shaped 403 appears anyway, first remediation is
`AWS_REGION=us-east-1` on the run):

```bash
cd <user's project dir>
timeout 300 opencode run --agent ergo-orchestrator \
  "Read the project README and reply with a 3-line summary plus one improvement suggestion." \
  < /dev/null
```

Pass: exit 0 + coherent reply. Record both results in `runs/mdu-74-ergo-split/smoke.md` and
`runs/mdu-74-ergo-split/exit-proof.md` (runs/ is gitignored — evidence stays local, like
probe-evidence.md).

**Model-id probe mandate:** the `opencode-go` phase ids are exact-OK probed 2026-12-10
(probe-evidence.md). `bedrock-runtime/us.amazon.ergo-1.0` cannot be probed before the HITL key
exists. The MDU is therefore not DONE — and must not be committed as complete — until the first
live `OK` above; the exit proof substitutes for the probe gate on this one id, and QA grades that
evidence explicitly.

**CORRECTED 2026-12-10 (live evidence, fix cycle 2):** the curl smoke passed first try (HTTP 200,
content `OK`, reasoning_tokens 24) and the exit proof passed via `opencode --standalone run
--agent ergo-orchestrator` in a real project. Shared-service caveat (operational, not a config
defect): `{env:...}` expands in the SERVER process, so the long-lived `opencode serve --service`
must be restarted FROM a shell that has `AWS_BEARER_TOKEN_BEDROCK` loaded (or opencode launched
from a fresh login shell) after the key is stored on a machine; otherwise the shared-service path
fails "Authorization header is missing" while standalone and curl paths work. Add this line to the
D6 user instructions at deploy time.

## D6 — HITL instructions (hand to the user verbatim at the stop)

**Step 1 — create the Bedrock API key (console-only, shown ONCE):**
1. Sign in to the AWS console in a browser — account 273605041241.
2. Set the region selector to US East (N. Virginia) / us-east-1 — keys work only in the region
   where created.
3. If this account has never used Ergo: Bedrock → model access → Amazon Ergo 1.0 → enable access.
   Skip if already Active.
4. Bedrock → API keys → create a long-term key.
5. In the create dialog, check which IAM principal the key binds to. **If it binds to the
   signed-in admin principal, STOP — say "branch B" instead of creating the key**: an admin-bound
   key defeats the minimal D1 policy.
6. Copy the key into your clipboard only — paste it nowhere except step 2 below.

**Branch A** (dialog binds to / lets you choose the `ergo-orchestrator` user): create the key, say
"key created". **Branch B** (binds to the signed-in principal): tell the orchestrator; devops runs
`aws iam create-login-profile --user-name ergo-orchestrator` (you choose the password interactively),
then you repeat steps 1-6 signed in as that user.

**Step 2 — store the key (dedicated secret file; user ruling 2026-12-10 — .bashrc must stay
backup-safe, so the value never lives in the rc):**
1. Create the secret file outside your backup scope: `install -m 600 /dev/null ~/.aws/ergo-bearer-token`, then put ONLY the key string in it (no `export`, no quotes).
2. Add as the last line of `~/.bashrc` (safe to back up — it carries no secret): `test -f ~/.aws/ergo-bearer-token && export AWS_BEARER_TOKEN_BEDROCK=$(cat ~/.aws/ergo-bearer-token)`.
3. Run `exec $SHELL`, then verify: `test -n "$AWS_BEARER_TOKEN_BEDROCK" && echo key-set`.
4. That env var is a live credential — its value must never be copied into any repo, backup, or chat message (the secret gate scans every staged diff; the value must never appear in any tracked file). `~/.aws/` stays excluded from your dotfile backup.
5. One-time shared-service rule (after the key exists on a machine): run `opencode service restart` from a shell where the env var is already loaded (a normal login shell qualifies), or just launch opencode from a fresh login shell so a newly spawned service inherits it — `{env:...}` expands in the SERVER process, so the long-lived service needs the var in its own environment.

## D7 — Test pins + probe-gate rule

**Base repo** (`tests/`, new module `test_mdu_74_census_exemptions.py`; extend the existing
paid-census module if grep finds one instead): absent exemptions file + a `bedrock-runtime/*`
agent model → still errors (fail-closed unchanged); valid dated entry → passes; wrong-model entry →
errors; missing date/reason → errors; malformed JSON → errors; grok-named agent on non-xai STILL
errors with an exemptions file present (xai hard rule immune); exempted agent skips the
unknown-model error while a non-exempted unknown model still errors.

**Overlay repo** (`tests/test_mdu_74_overlay.py`): agent-entry pin — `build/opencode.json` has
`ergo-orchestrator` on exactly `bedrock-runtime/us.amazon.ergo-1.0`, system ref resolves,
`default_agent` stays `orchestrator`; deploy-safety pin — the build output carries the
`provider.bedrock-runtime` block with `limit.output: 32768` and
`apiKey` equals the env-ref form (fails if a literal ever replaces the env ref);
exemptions-file pin — `build/model-exemptions.json` holds the dated entry matching the agent row;
absence-in-base pin — grep the base source tree (this design doc and `FEATURE_BACKLOG.md` excluded)
for `ergo-orchestrator|bedrock-runtime` → zero hits, failing on any leak, not a file count
(20261030-3 rule).

**Probe-gate rule (both repos):** any agent-entry add/remove/remodel in EITHER repo → same-cycle
`probe_models.py --refresh --gate`, exit 0 in BOTH repos before deploy or commit (MDU-73/75 cycle
rule). For MDU-74 the overlay refresh is load-bearing (its config changed); the base run is cheap
insurance. Secret gates: base commits run `scripts/lib/secret_scan.py --staged`; overlay commits
use the `secret-scrub` skill checklist (no scanner in that repo).

## Sequencing + acceptance mapping

Order: commit this design (base) → implement D1-D4 artifacts + D7 pins → build + validator green
(the exemption mechanism proves itself) → HITL stop (D6) → devops AWS sequence (D1 CLI + D5 curl
smoke) → probe refresh + `deploy.sh --force` → exit proof (D5) → QA grades the live evidence →
introspect → commit base first, then overlay (cross-repo rule, two commits).

Acceptance mapping (backlog row): (1) account confirm per AWS call — D1; (2) IAM identity invokes
both profiles incl. bearer-token auth — D1 + D5 curl; (3) provider block present and deploy-safe —
D2 + D7 pin; (4) agent exists, selectable, live session completes a real task — D3 + D5 exit proof;
(5) no secret committed — D2 env-ref form + D7 secret gates; (6) detailed human-step instructions
at every stop — D6 verbatim blocks.
