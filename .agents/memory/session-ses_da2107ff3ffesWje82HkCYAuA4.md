---
type: session
created: 2026-12-10T05:23:47Z
updated: 2026-12-10T05:23:47Z
---

## 2026-12-10T05:23:47Z — session-start (mdu-74-ergo-split)
- session-start: resumed from the pasted mdu-76 resume block; mandate mdu-74 (Ergo orchestrator split, HITL); user present from the start; four rulings locked at the first question batch.

## 2026-12-10T05:23:47Z — mdu-complete (mdu-74-ergo-split)
- mdu_id: mdu-74-ergo-split
- branch: main (base + overlay)
- commit: recorded at commit time in the next checkpoint entry
- summary: Ergo orchestrator live on the user's AWS Bedrock — IAM user ergo-orchestrator with a minimal two-ARN + CallWithBearerToken policy, long-term Bedrock API key in a dedicated 600-perm secret file sourced by one backup-safe bashrc line, deploy-safe V2-shape bedrock-runtime provider block riding a new overlays/opencode-provider.json merge path, overlay-only ergo-orchestrator agent, validator exemption mechanism (dated model-exemptions.json, fail-closed), curl smoke HTTP 200 content OK first try, real-task exit proof via --standalone; QA PASS 6/6 round 1.
- key_decisions: provider block must use the V2 shape (providers plural + package + settings.apiKey) — the researched npm/options/top-level apiKey shape is dead on opencode v2.4.3 (fix cycle 2, live-proven); key storage in ~/.aws/ergo-bearer-token per user ruling (bashrc must stay backup-safe); shared-service {env:...} expansion caveat documented with a user-side restart rule; base validator gains a dated build-tree model-exemptions.json mechanism (absent file = byte-identical).
- manifest: runs/mdu-74-ergo-split/manifest.json (status completed, qa_grade PASS, ledger exit 0)

## 2026-12-10T05:35:00Z — checkpoint (mdu-74-ergo-split)
- completed: MDU-74 committed and pushed — base def6d3e (jeffs_agents), overlay 49e2c33 (opencode_agents); manifest completed/QA PASS; QA INFO carried: stale opencode.json backup deletion candidate still needs user approval; global.* profile never invoked live (documented fallback).
- next: new session for the next MDU (backlog empty — user picks; apply-nows carried: 20261209-1 config-load proof, 20261201-2, 20261203-1 date-stamps, 20261203-2 no-gitignored-asserts, fresh-session rule).
- blockers: none.
- artifacts: docs/design/mdu-74-ergo-split.md, runs/mdu-74-ergo-split/{manifest,probe-evidence,smoke,exit-proof,introspection}.md
