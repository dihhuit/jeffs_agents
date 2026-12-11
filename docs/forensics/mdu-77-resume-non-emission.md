# MDU-77 forensics — why ergo-orchestrator sessions leave `resume.json` stale

Status: complete. All evidence gathered from `~/.local/share/opencode/opencode.db` (open mode default), tables `session_v2` / `session_message` / `session_part`, on 2026-12-11.

Two distinct incidents explain the stale-file reports. They are not the same failure:

| | Incident 1 — MDU-74 | Incident 2 — cs-33a / ergo |
|---|---|---|
| Session | `ses_da2107ff3ffesWje82HkCYAuA4` | `ses_d9dd2ff77ffeMBWseAC6R3o1Gp` |
| Title | "MDU-74 Ergo orchestrator split" | "Resume CS-33 MDU sequence" |
| Agent / model | `orchestrator` / `glm-5.3-flash` (variant high) | `ergo-orchestrator` / `bedrock-runtime/us.amazon.ergo-1.0` |
| Cwd | `~/projects/agents` | `~/projects/character_generator` |
| Failure mode | **(b) wrong directory** — the block WAS emitted and written; the write landed in the `open-agent-definitions/` repo, not the workspace-root copy the operator reads | **refined (a)** — never emitted at all: the turn-ending reply is prose-only, no fenced block, no `resume.json` write, no attempted write tool call |

Backlog vocabulary for reference: (a) emitted chat block but skipped file write; (b) wrong directory; (c) exited before the write; (d) parked/HITL path missing the clause.

## Incident 1 — MDU-74 session (`ses_da2107ff3ffesWje82HkCYAuA4`, failure mode (b))

`session_v2`: title "MDU-74 Ergo orchestrator split", directory `~/projects/agents`, agent `orchestrator`, model `{"id":"glm-5.3-flash","providerID":"opencode-go","variant":"high"}`. This is the session the queued backlog entry was written about.

`session_part` evidence:

1. `seq 1131` (2026-12-10T05:25:32Z), message `msg_25e69f5d5001qepMLUdOoT16rY`, single part of type `tool`: name `write`, `state.status = completed`, `state.input.path = ~/projects/agents/open-agent-definitions/resume.json`, content = the MDU-74 resume JSON (`mdu_id` `mdu-74-ergo-split`, branch `main`, commit `49e2c33…`). **The write executed and completed.**
2. `seq 1152` (2026-12-10T05:25:46Z), message `msg_25e6a2f2e001Clwhe1Pq1e2Nft`, final assistant text part contains a fenced ```` ```json ```` block with `mdu_id` `mdu-74-ergo-split`, `branch` `main`, `commit_sha` `49e2c33ce962…`. **The block was emitted.**

So the emission clause fired end to end — the chat block was produced and the file was written before the turn ended. The defect is the **target**: the write went to the agent-definitions repo (`open-agent-definitions/resume.json`; its mtime matches the `seq 1131` write second exactly), while `~/projects/agents/resume.json` — the copy the operator reads — was not that session's target. Its later update (2026-12-10 19:32 local, i.e. 2026-12-11T02:32Z) carries an unrelated `adhoc-ergo-model-hardening` block from a subsequent session. Candidates (a) skip-write and (c) exit-before-write are both ruled out by the completed tool call.

## Incident 2 — cs-33a / ergo session (`ses_d9dd2ff77ffeMBWseAC6R3o1Gp`, refined (a))

This second incident surfaced because the user resumed work by pasting the ergo session's own resume block; it is a different session, harness, and project from Incident 1.

### Session evidence

Agent `ergo-orchestrator`, model `bedrock-runtime/us.amazon.ergo-1.0`, cwd `~/projects/character_generator`, title "Resume CS-33 MDU sequence", window 2026-12-10 22:57Z → 2026-12-11 00:07:55Z, 192 messages / 355 tool parts.

Timeline (message `seq` from `session_message`):

1. `seq 460` — checkpoint park after design review REJECT. The session **did write** `concept-sheet/resume.json` (write tool call with the full `parked_review_reject` @ `00851ec` block) and appended the `checkpoint (cs-33a)` entry to `.agents/memory/session-ses_d9dd2ff77ffeMBWseAC6R3o1Gp.md`. So the emission clause works on the **checkpoint-park path**.
2. `seq 523–2180` — user continuation: design corrections, review PASS, QA PASS, commit `8d25bf7`, ff-merge to `main`, push (commits `13f961e` 2026-12-10 23:18Z, `8d25bf7` 00:14Z; `git push origin main && git push origin mdu-cs-33a-live-contract-design` at `seq 2230`).
3. `seq 2218` — the session even ran `find` for `scripts/lib/run_ledger.py` / `resume_block.py` immediately before stopping (not found in the project repo; no validator scaffold available).
4. `seq 2256` and `seq 2266` — the two final assistant replies. Both are prose status summaries ending "I'm stopping here per/as required by the one-MDU-per-session boundary." **Neither contains a fenced resume block (no ```json object with `mdu_id`/`branch`/`commit_sha` keys), and neither is accompanied by any tool call** — `session_message.content` is `[]` with only text parts in `session_part`. Output tokens (585/816) and reasoning (176/247) confirm full generation; the model chose prose over the canonical block.
5. Because the rule keys the `resume.json` write to "at every resume-block emission", no emission → no write. The only write ever made (`seq 460`) is why the working-tree copy is frozen at `parked_review_reject`.

### Contributing defects

- **D1 — boundary-stop reply shape is not hard-required.** The prompt says "tell the user to start a new session and paste the resume block you just wrote" but never states that the turn-ending reply is *incomplete without* the fenced block. A prose "next session" bullet list satisfies the model's reading of the instruction. (This is the primary defect.)
- **D2 — emit ordering.** The write is tied to the emission moment (turn end). If the user quits/interrupts the turn, the write can never happen. Emit-before-reply ordering (write `resume.json` first, then end the turn) closes the abrupt-exit window.
- **D3 — "project directory" ambiguity.** This session's cwd was `character_generator/` (not a git repo); the git repo is `concept-sheet/`. A *different* earlier session (cwd = root) wrote `character_generator/resume.json` (`cs-33-proposed`), which is how two divergent copies exist. The rule's "the session's cwd, not the agent-definitions repo" parenthetical resolves a different ambiguity than the one that bit here.
- **D4 — tracked `resume.json` is unhandled.** `resume.json` **is tracked** in concept-sheet (from the cs-21 era; HEAD copy is cs-17-era `c373c4f`). The rule assumes untracked and says "never git add", but a tracked file modified in the working tree shows as `M` in every `git status` — QA observed it mid-run ("Working tree now = M resume.json only") and the committers had to consciously exclude it (`git add` lists omit it, and `git diff --check -- . ':!resume.json'` appears at `seq 1330/1434/1886`). No rule text tells the orchestrator the HEAD copy is stale by design.
- **D5 — no validator scaffold in the target project.** `scripts/lib/resume_block.py` does not exist in character-generator projects; the rule's "validated by scripts/lib/resume_block.py validate" is aspirational there, giving the model no mechanical anchor at the boundary moment (it went looking for it at `seq 2218`).

Secondary stale copy: `character_generator/resume.json` = `cs-33-proposed` @ `00851ec` from an earlier ergo session (cwd = root) that proposed the next MDU and stopped — D3's artifact. The user resumed the primary session by manually pasting from `concept-sheet/resume.json`.

## Fix requirements derived (for the design doc)

- R1: boundary-stop reply MUST contain the fenced block; prose summary is not a substitute; reply is incomplete without it.
- R2: write `resume.json` BEFORE ending the turn on every emission path (boundary stop, cache-miss stop, checkpoint park).
- R3: define the target as the git repo root of the project the MDU ran in; cwd wins only when it is the repo root (or not a repo); never the agent-definitions repo.
- R4: tracked-`resume.json` case: leave the update unstaged, exclude from commits, treat HEAD copies as stale by design (no .gitignore edit).
- R5: pin clause phrases in all 4 carriers (base prompts/orchestrator.md, base grok/agents/orchestrator.md, overlay grok/agents/grokestrator.md, overlay prompts/ergo-orchestrator.md); re-derive ergo-orchestrator.md per its header re-derive note (base 69ed091 → new base HEAD), keeping the Ergo deltas.

## Resolution mapping (which fix closes which incident)

- **R1** fixes **Incident 2's** reply-shape gap (D1): the boundary-stop turn is incomplete without the fenced block, so the prose-only final replies at `seq 2256/2266` are no longer a conforming stop.
- **R2** closes the abrupt-exit window for **both** incidents. It is not the root cause in either — Incident 1's write completed at `seq 1131` before the `seq 1152` reply, and Incident 2 never attempted a write — but file-before-reply ordering removes the "(c) exited before the write" window for every future session.
- **R3** resolves **Incident 1's** target ambiguity by making the git repo root of the project the MDU ran in the target (repo holding the MDU's branch and commit, even when the session cwd is a workspace parent above it). Under R3, MDU-74's write location — `open-agent-definitions/resume.json`, since the MDU ran in that repo — is the **CORRECT** behavior, not a defect; a `resume.json` at the workspace root outside any repo is operator-managed, not harness-written. The user chose the repo-root rule on 2026-12-11.
- **R4** removes the tracked-copy hazard for both projects (D4); CS-33b independently deleted the tracked `concept-sheet/resume.json` copies in commit `c1a5b99`.
- **R5** pins the clause in all four carriers so the corrected wording cannot drift out of any surface.
