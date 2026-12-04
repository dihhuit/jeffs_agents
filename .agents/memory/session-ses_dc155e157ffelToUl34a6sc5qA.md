---
type: session
created: 2026-12-04T03:20:00Z
updated: 2026-12-04T03:20:00Z
---

# Session log — ses_dc155e157ffelToUl34a6sc5qA

## 2026-12-04T03:20:00Z — session-start (resume block from MDU-72)
- Resumed from the MDU-72 resume block (base 0fc7f9d / overlay b9c183f). User picked the rotation-ladder refresh ahead of MDU-74; MDU-74 design rulings batched and recorded on its backlog row (us-east-1, shell-rc key storage, dedicated IAM user, overlay-only agent, children on existing providers).

## 2026-12-04T03:20:00Z — mdu-complete (mdu-75-rotation-ladder-refresh)
- mdu_id: mdu-75-rotation-ladder-refresh
- branch: main (both repos, direct push per MDU-62 policy)
- commit: base 61a4150, overlay 6f63c81
- summary: dead glm-5.2 / kimi-k2.7-code swept from every live prompt surface in both repos; rotation list = 5 probed-live ids byte-identical across the 3 mirrors; absence pins + config-parity pin shipped; suites 1123 base / 399 overlay green; QA PASS round 1; deploy 4/4 installed surfaces dead-id-free; 3 fix iterations (review rounds 1-2, test-phase M6 tautology).
- key_decisions: dispatch example updated live rather than frozen; frozen classes preserved (history docs, memory, commented registry rows, FLAGSHIP_MODELS); walk pins fail on any live hit with file:line, never a count.
- manifest: runs/mdu-75-rotation-ladder-refresh/manifest.json (validated exit 0, 10 phases, qa_grade PASS)
- key_apply_now: fresh session start + record fresh-start status (20261110-2, cache_miss x7 record this run); carry 20261203-2 no-gitignored-assert in next test brief; carry QA denied-verb list + plain-form wording (20261111-3); per-pin live-file + negative case in definition-carrier briefs (20261112-3).
- checkpoint: MDU-74 (Ergo orchestrator split, personal AWS Bedrock) is the queue head — start a NEW session with the user present; its design rulings are pre-recorded on the backlog row.
