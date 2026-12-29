# MDU-78 skill-extraction analysis

Analysis only. Verdict: **no extraction warranted**. This report is the only new tracked artifact. No agent definition, skill, registry, or generated file changes.

Census-recorded HEADs (not re-checked here): base `b8ce3b4`, overlay `25feb88`. Full tables live in `open-agent-definitions/runs/mdu-78/census.md`. Counts below were read back from `open-agent-definitions/runs/mdu-78/census.json` (`counts`, `exact_groups`, `near_pairs`, `skills`, `load_refs`). The tree was not re-hashed.

**Base** means the public repo `open-agent-definitions`. **Overlay** means `opencode_agents`. A path written as `base prompts/foo.md` is that file inside the base repo. Same for overlay. This keeps each path repo-relative without gluing the repo directory onto a long slash-run.

## 1. Surveyed files and method

Opened or queried:

- `open-agent-definitions/runs/mdu-78/census.md` (full)
- `open-agent-definitions/runs/mdu-78/census.json` (summary query only)
- `open-agent-definitions/skills/README.md`
- `opencode_agents/overlays/manifest.json` (snippet keys)
- `opencode_agents/overlays/safety-guardrails.txt` (start)
- `opencode_agents/overlays/repo-ownership.txt` (start)
- `opencode_agents/overlays/token-frugal.txt` (start)
- `opencode_agents/scripts/deploy.sh` (skill copy and Claude copy)
- `open-agent-definitions/prompts/qa.md` (start through safety)
- `opencode_agents/overlays/prompts/qa.md` (lines 25–41)
- base `prompts/orchestrator.md` (resume, question/responsibilities, token-frugality ladder, memory)
- `open-agent-definitions/prompts/just-code.md` (gate and load lines, safety)
- `open-agent-definitions/prompts/test-agent.md` (load line and dirty-tree safety)
- base `prompts/introspector.md` (loop start and hard constraints)
- `opencode_agents/grok/agents/grok-just-code-mid.md` (hard constraints)
- `opencode_agents/overlays/prompts/mdu-code.md` (opening)

Method, as run by the census (sections 8–9) and confirmed in the JSON:

- Repeated blocks kept only at **≥400 characters or ≥8 non-empty lines**, after rstrip and collapsed blank runs. Single-member groups omitted. 39 exact groups.
- Near-duplicates: distinct normalized blocks, same size floor, `SequenceMatcher` ratio **≥0.85**. 37 pairs (the markdown says "top 40"; the JSON has 37).
- Dead and shadow copies excluded before hashing. Generated trees excluded.
- The census tag `cross-role` is not treated as team-wide sharing. Orchestrator stems are one parity set. A role plus its `-pro` / `-mid` and `grok-` twins is one parity set. Cross-harness mirrors are required parity.

Judgment applied here, not in the census: repetition is not enough. Always-on identity, permission, and safety text stays inline. Skills show only `name` and `description` until activation (`skills/README.md`). Claude does not install skills.

## 2. Inventory summary and exclusion list

Live agent-definition sources: **63**. Dead/shadow count: **0** at survey time. The census did not find an overlay-root basename that `sync_root_additions` would ignore. Full path table: `runs/mdu-78/census.md` section 3.

| bucket | count | what |
| --- | --- | --- |
| Base `prompts/*.md` | 13 | live OpenCode sources |
| Base `grok/agents/*.md` | 20 | live Grok sources, including `-pro` / `-mid` |
| Overlay root `prompts/` + `grok/agents/` | 19 | names absent from base and from full-file overrides, so the build copies them |
| Overlay `overlays/prompts/` + `overlays/grok/agents/` | 11 | full-file overrides; snippets are not re-applied |

Snippet keys in `opencode_agents/overlays/manifest.json` (not agent files):

- Global: `token-frugal.txt`, `safety-guardrails.txt`, `repo-ownership.txt`.
- Agent: `mdu-specific.txt` on `mdu-code` and `grok-mdu-code`; `sam-devops-overlay.txt` on `devops` and `grok-devops`.

`mdu-code` and `grok-mdu-code` are full-file overrides, so the build does **not** append `mdu-specific.txt`. The census records those bodies as partial key-line pastes instead. `sam-devops-overlay.txt` is appended; it is not pasted into an override.

Five generated trees. Do not edit them. They are not inventory rows.

1. Base `build/`
2. Base `build/claude/agents/`
3. Base `build/pi/`
4. Overlay `build/`
5. Overlay `build/claude/agents/`

## 3. Skills and load references

Eleven skills. Descriptions are the census first sentence; bodies were not re-read except where a load line pointed at them.

| skill name | path | "load it" in a live prompt? |
| --- | --- | --- |
| `code-review-checklist` | `open-agent-definitions/skills/code-review-checklist/SKILL.md` | yes, one line |
| `git-autonomy` | `open-agent-definitions/skills/git-autonomy/SKILL.md` | yes, one line |
| `mdu-lifecycle` | `open-agent-definitions/skills/mdu-lifecycle/SKILL.md` | yes, two lines |
| `secret-scrub` | `open-agent-definitions/skills/secret-scrub/SKILL.md` | yes, one activate line; other hits are the gate |
| `session-introspect` | `open-agent-definitions/skills/session-introspect/SKILL.md` | no "load it"; script paths only |
| `test-patterns` | `open-agent-definitions/skills/test-patterns/SKILL.md` | yes, one line |
| `webapp-verification` | `open-agent-definitions/skills/webapp-verification/SKILL.md` | yes, one line (base QA only) |
| `courier-notification-skills` | `opencode_agents/skills/courier/SKILL.md` | no load line |
| `frontend-design` | `opencode_agents/skills/frontend-design/SKILL.md` | no load line |
| `resume-json-emit` | `opencode_agents/skills/resume-json-emit/SKILL.md` | no "load it"; one script invocation |
| `webapp-testing` | `opencode_agents/skills/webapp-testing/SKILL.md` | no load line |

Zero "load it" hits, as required: **courier**, **frontend-design**, **webapp-testing**, plus **session-introspect** and **resume-json-emit**. The first three are personal extras with no loop prompt pointing at them. `session-introspect` is invoked by path. `resume-json-emit` is invoked by path from the Ergo orchestrator. None of that is an unextracted checklist.

Explicit activate lines (phrase `load it`), all on base OpenCode prompts:

- `open-agent-definitions/prompts/code-reviewer.md:16` — `code-review-checklist`
- `open-agent-definitions/prompts/just-code.md:30` — `mdu-lifecycle`
- `open-agent-definitions/prompts/just-code.md:31` — `secret-scrub`
- `open-agent-definitions/prompts/just-code.md:32` — `git-autonomy`
- `open-agent-definitions/prompts/qa.md:34` — `webapp-verification`
- `open-agent-definitions/prompts/qa.md:35` — `mdu-lifecycle`
- `open-agent-definitions/prompts/test-agent.md:26` — `test-patterns`

A grep of `open-agent-definitions/grok/agents`, `opencode_agents/grok/agents`, and `opencode_agents/overlays/prompts` found **no** `load it` sentence. Grok twins that mention `secret-scrub` say "apply the checklist" inside the commit gate. They do not say to activate the skill. That is mirror drift, recorded under rejected clusters. It is not a new skill.

Every load-reference file (14 files, 27 lines in census section 5):

- base `prompts/code-reviewer.md`
- base `prompts/introspector.md`
- base `prompts/just-code.md`
- base `prompts/orchestrator.md`
- base `prompts/qa.md`
- base `prompts/test-agent.md`
- base `grok/agents/introspector.md`
- base `grok/agents/just-code.md`
- base `grok/agents/just-code-mid.md`
- base `grok/agents/just-code-pro.md`
- base `grok/agents/orchestrator.md`
- overlay `overlays/prompts/ergo-orchestrator.md`
- overlay full-file prompt `mimorchestrator.md` (in overlays/prompts)
- overlay `grok/agents/grokestrator.md`

`opencode_agents/overlays/prompts/qa.md` is a live full-file override and is **not** in that list. Checked at lines 28–41: the Playwright/Blender prose and the denied-shell gate remain; the base lines that load `webapp-verification` and `mdu-lifecycle` are absent. The user's OpenCode QA is this override. The always-on gate is still inline. The missing activate lines are parity drift, not evidence for a skill.

## 4. Harness availability

From `skills/README.md` and `opencode_agents/scripts/deploy.sh`, matching census section 7:

- **OpenCode installs skills.** `deploy_skills` starts at `opencode_agents/scripts/deploy.sh:256` and copies each `skills/*/` that contains `SKILL.md` into the OpenCode skills directory (lines 265–268).
- **Grok installs skills.** Same function, lines 274–277, into the Grok skills directory.
- **Claude does not install skills.** `deploy_claude_agents` at lines 322–340 copies generated `*.md` only. There is no skills path and no `cp` of `skills/`. Claude agents keep a behavior only when the text stays in the prompt that `gen_claude_agents.py` copies.

Any move of always-on text into a skill would drop that text on Claude, and on any OpenCode or Grok agent that does not activate the skill. That is why the matrix does not extract.

## 5. Candidate matrix

Sharing counts are distinct files in the exact group, not distinct roles. "Homes today" names the census anchors; the other members are the same block in the parity copies listed in census section 8. Proposed skill home is `none` on every row. Expected simplification is none that preserves behavior. Test/build impact of this MDU is none. A later edit to these prompts would be a different MDU and would need prompt-regression, the secret scan, and both repos wherever a mirror exists.

| id | what it is | sharing count | homes today | proposed skill home | expected simplification | load/behavior risk | harness availability | test/build impact | verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| orch-family | Memory (group 2, 2982), resume.json emission (group 3, 1084), question-tool rules (group 4, 952), responsibilities (group 20, 4812). Same set also holds groups 7–13, 16, 17, 21, 24, 26, 27, and the orchestrator ladder group 33 (1828). | 5 files on groups 2–4 (all five orchestrator stems). Group 13 is 4 (no grokestrator). Groups 20–21 are 3 (base orchestrator, ergo, mim; grok mirrors differ). Group 33 is 2 (base orchestrator and mim, the byte copy). | base `prompts/orchestrator.md:257`, `:55`, `:127`, `:138`; twins in base `grok/agents/orchestrator.md`, overlay `overlays/prompts/ergo-orchestrator.md`, overlay full-file `mimorchestrator.md`, overlay `grok/agents/grokestrator.md` where the group lists them | none | none | Always-on contract. A skill that is not loaded drops memory, resume emission, and question gates. | Inline text is what Claude receives. Skills would not. | none this MDU | keep inline |
| safety-paste | Group 5 (792). Step-limit and timeout body, snippet vs full-file paste. | 5: snippet plus four overrides. Other overrides have only some key lines (census section 6), not this hash. | `overlays/safety-guardrails.txt:1`; pastes at ergo-orchestrator, `mdu-code`, `grok-mdu-code`, grok `mdu-code` | none — already `safety-guardrails.txt` | none; deleting the paste without a build change drops the rule on overrides | Safety rule, every turn. On-demand load is worse than snippet injection. | Appended or pasted into the prompt, so Claude still sees it. A skill would not be installed for Claude. | none this MDU | keep inline |
| ownership-paste | Group 6 (688). Repo-ownership hard rule, snippet vs paste. Group 30 (498) is a shorter different wording on the mdu-code family, not this hash. | 5: snippet plus ergo-horizon, ergo-orchestrator, horizon, grok-horizon | `overlays/repo-ownership.txt:1` and those four prompts | none — already `repo-ownership.txt` | none | Permission rule, every turn. | Same as safety-paste. | none this MDU | keep inline |
| qa-gates | Group 1 (806) Blender app-vs-launcher gate, plus Playwright BLOCKED prose (groups 29 and 36, wording split) and QA shell/probe gates (groups 18–19). | Group 1: 6 files, one QA family (base qa, qa-pro, grok qa, overlay qa, grok-qa, grok-qa-pro). | `prompts/qa.md:16`; overlay `overlays/prompts/qa.md:16` | none. `webapp-verification` already exists for the recipe. | none | Gate must fire even when the agent does not load a skill. False PASS if it moves. | Inline, including Claude QA generated from the prompt. Overlay QA is the OpenCode body and has no `load it` line. | none this MDU | keep inline |
| secret-gate | Existing `secret-scrub` skill plus the inline scan command and fail-closed commit rule. | 9 of section 3's 14 load-reference files name `secret-scrub` (one activate line; other hits are the gate). Not one repeated block; the gate is short and reworded per mirror. | `prompts/just-code.md:20` and `:31`; orchestrator `:152`; base `grok/agents/orchestrator.md`; grok just-code twins; ergo, mim, grokestrator | already `skills/secret-scrub/`. Do not move the gate. | already extracted as a checklist | The command and "do not commit" rule are the always-on minimum. | Checklist can load on OpenCode and Grok. The gate text is what Claude keeps. | none this MDU | keep inline |
| token-frugal | Global snippet. Negative result: no byte-identical group across live prompts. | Group 37 only (488): the snippet file and one override paste. | `overlays/token-frugal.txt:1` and `overlays/prompts/ergo-orchestrator.md:301` | none — already the snippet | none | Always-on brevity rule. Injected at build for non-override stems. | Same as other snippets. | none this MDU | keep inline |
| role-mirrors | Just-code, devops, and test-agent cross-harness near-duplicates (section 9) and the exact safety/identity blocks in that family: group 14 (1533), group 22 (1245), group 23 (1164), group 25 (753). | Group 14: 4 base just-code files. Group 22: 3 base test-agent files. Group 23: 3 overlay grok-just-code files. Group 25: 3 base devops files. Near-pairs are inside the same role family. | `prompts/just-code.md:34`, `prompts/test-agent.md:28`, `opencode_agents/grok/agents/grok-just-code-mid.md:15`, `prompts/devops.md:35` | none | none; the diffs are mirror drift, not a shared procedure | Safety and permission text (context cap, dirty tree, never edit tests, step limit). | Must stay in each mirror so Claude, Grok, and OpenCode keep it. | none this MDU | keep inline |
| intro-loop | Group 31 (3779). Introspector loop-mode procedure. Group 15 (747) is the hard-constraint block on the same pair. Group 38 (437) is the review-mode pair. | 2 files. Census lists group 15 twice per file; the block is once (see spot-check). | `prompts/introspector.md:7` and `:60`; `grok/agents/introspector.md` | none. `session-introspect` already holds the script. | none | Role procedure and a permission rule (do not edit definitions). Required on every introspector turn. | Cross-harness mirror. Claude gets the generated prompt, not the skill. | none this MDU | keep inline |
| mdu-identity | Group 32 (2165). Personal coder identity and stack rules. | 2 files. The third mdu-code twin is a near-dup (ratio 0.9661): it drops the opening sentence. | `overlays/prompts/mdu-code.md:1`, `overlays/grok/agents/grok-mdu-code.md:7` | none | none | Role identity plus always-on personal constraints. | Overlay pair. Not shared with unrelated roles. | none this MDU | keep inline |
| inception | Group 34 (1502) responsibilities and group 39 (413) interview constraints. | 2 files, one role, two prompt paths. | `prompts/inception.md:3` and `:16`, `prompts/grok-inception.md:3` and `:16` | none | none | Role identity. Short hard rules must stay on every turn. | Cross-path mirror inside the base. | none this MDU | keep inline |

Ten rows. Every required cluster is in the table. Every exact group of at least 1000 characters is either in `orch-family` or in `role-mirrors`, `intro-loop`, `mdu-identity`, or `inception`.

## 6. Rejected clusters

Largest groups, and why they are not skills. Previews are one line, under 120 characters. File:line is the census anchor that was either spot-checked or left as census evidence after the anchors passed.

**Orchestrator parity set (not team-wide sharing).** Groups 2, 3, 4, 7–13, 16, 17, 20, 21, 24, 26, 27, 33. Members are only `orchestrator`, grok `orchestrator`, `grokestrator`, `ergo-orchestrator`, and `mimorchestrator`, and several groups are a subset because the grok mirrors have drifted. `mimorchestrator` shares line numbers with base `prompts/orchestrator.md` on these anchors, which matches the byte-copy build rule. Group 20 preview at `prompts/orchestrator.md:138`: "Your responsibilities: break work into MDUs before farming out." Group 2 preview at `:257`: "Maintain persistent memory in `.agents/memory/` at the project being worked on." Group 33 at `:207` is a different block from the overlay snippet: "TOKEN FRUGALITY RULES: rotate model variants for budget." It is an orchestrator ladder, present as an exact pair only on the base prompt and the mim byte copy. Moving any of these into a skill would desynchronize the five stems and would drop the contract on Claude.

**Safety and ownership pastes are the snippet mechanism.** Group 5 preview at `overlays/safety-guardrails.txt:1`: "Safety constraints: step limit 50, wrap up at step 45." Group 6 preview at `overlays/repo-ownership.txt:1`: "Repository ownership (hard rule, all agents)." Full-file overrides paste these because `install_overlay_full_files` does not re-append snippets (`census.md` section 2, overlays.sh note in section 6). Group 28 (655) is the timeout slice on the horizon trio, not a new procedure. Group 30 (498) is a shorter ownership wording on the three mdu-code files. On-demand loading is worse than always-on injection.

**Token-frugal negative.** Census section 6 injects `token-frugal.txt` onto non-override stems. The only byte-identical source pair is group 37 (`token-frugal.txt:1` and `ergo-orchestrator.md:301`, 488 chars). No other live prompt matched that body. Preview: "Token Frugality Rules: be concise, prefer targeted edits." That negative is why this is not a skill candidate.

**QA family, including near-duplicates.** Group 1 preview at `prompts/qa.md:16`: "App-backed MCP gating (Blender): probe the app before any blender step." What differs in section 9, not inside the exact group: Playwright setup wording ("on the harness" vs an `npx` launcher vs "on this harness") at ratios 0.9526, 0.9292, and 0.8762. Overlay `qa.md` also inserts a screenshot/console sentence and drops the two `load it` lines (checked, lines 28–36). `webapp-verification` is already the on-demand recipe. The BLOCKED and Blender gates are the always-on minimum. Groups 18 and 19 are QA-only shell and prompt-tracing rules.

**Secret gate, already extracted.** The skill holds the checklist. Live prompts keep the command, the masked-output rule, and fail-closed commit behavior. See the load-reference list. Do not fold the gate into the skill.

**Just-code / devops / test-agent.** Section 9 ratios above 0.85 are sentence-level drift inside one role: token-efficiency wording, how long the "never edit test files" line is, and devops "document decisions" vs "use infrastructure-as-code." Group 14 preview at `prompts/just-code.md:34`: "Safety constraints: context cap at step 40." Group 22 preview at `prompts/test-agent.md:28`: "Safety constraints: dirty tree, never discard uncommitted work." Group 23 preview at `grok/agents/grok-just-code-mid.md:15`: "Hard constraints: never edit test files." These are not safe to load on demand, and they are not shared with roles outside the family.

**False friends in the near-dup table.** Pairs at about 0.94–0.85 between `grok-qa.md:28` and the devops prompts are a `SequenceMatcher` hit on a shared "Hard constraints" opening plus inserted devops lines ("Prefer immutable infrastructure"). That is not a shared procedure. Do not mine section 9 for a cross-role skill.

**Other long exact groups outside the orchestrator set.** Group 31 (introspector, 3779) is one role, two harnesses; the skill already wraps `session_signals.py`. Group 32 (mdu-code, 2165) is role identity; preview at `overlays/prompts/mdu-code.md:1`: "You are an expert agentic software developer…" (source spelling is `exepert`). Group 34 (inception, 1502) is the interview role. None is a checklist duplicated across unrelated roles.

No exact group met the bar for a new skill: same procedural checklist, roles that do not share identity, text not required every turn, and a story for how Claude keeps the behavior.

## 7. Verdict

**No extraction warranted.**

Every repeated block long enough to look like a skill is either the orchestrator parity set, a same-role cross-harness mirror, an always-on safety or permission or identity rule, or a paste of a snippet the overlay already injects. Skills stay unloaded until activation, and Claude's deploy copies generated agent markdown with no skills directory, so moving any of those blocks would delete the rule for Claude and for any agent that did not load the skill. The checklists that are safe to load on demand already have skills (`secret-scrub`, `webapp-verification`, `mdu-lifecycle`, `test-patterns`, `code-review-checklist`, `git-autonomy`, `session-introspect`), and the inline text left beside them is the always-on minimum or a script path. Courier, frontend-design, and webapp-testing have no prompt load line because no agent body is waiting to be extracted into them. The suspicion that repeated prompt text should become a skill is not backed by a cross-role, on-demand procedure in this census.

Evidence used to reject the largest groups: census groups 2 (`prompts/orchestrator.md:257`), 3 (`:55`), 4 (`:127`), 5 (`overlays/safety-guardrails.txt:1`), 6 (`overlays/repo-ownership.txt:1`), 14 (`prompts/just-code.md:34`), 20 (`prompts/orchestrator.md:138`), 21 (`:228`), 22 (`prompts/test-agent.md:28`), 23 (`grok/agents/grok-just-code-mid.md:15`), 31 (`prompts/introspector.md:7`), 32 (`overlays/prompts/mdu-code.md:1`), 33 (`prompts/orchestrator.md:207`), 34 (`prompts/inception.md:3`), 37 (`overlays/token-frugal.txt:1`), and section 9 near-pairs listed above. Group 1 anchor `prompts/qa.md:16`.

Optional and out of scope (these are not skill extractions, and they do not change the verdict):

- A build-order change that re-appends global snippets after full-file install, so overrides could drop pasted safety and ownership bodies. `mimorchestrator` must stay a byte copy with nothing personal added, so a blind append is wrong. Not this MDU.
- Prompt parity only: put the base QA `load it` lines back on the overlay QA override if that is still wanted; grok twins never say `load it`; groups 20 and 21 are missing from the grok orchestrator and grokestrator. Alignment work, not a skill.

## 8. Spot-check log

Read the cited line. Pass means the census preview is really that text. Group 15's doubled rows are the only mismatch, and that count was not used as evidence.

| census claim | result |
| --- | --- |
| `prompts/qa.md:16` group 1, Blender gating | pass. Line 16 is the app-backed MCP bullet; "tool" / "call" is the line break. |
| `prompts/orchestrator.md:257` group 2, memory block | pass. Persistent memory under `.agents/memory/`. |
| `prompts/orchestrator.md:55` group 3, resume.json | pass. "At every resume-block emission… write that same JSON… to `resume.json`." |
| `overlays/safety-guardrails.txt:1` group 5 | pass. "Safety constraints:" and the 50-step limit. |
| `overlays/repo-ownership.txt:1` group 6 | pass. "Repository ownership (hard rule, all agents):". |
| `prompts/just-code.md:30` load line | pass. Load `mdu-lifecycle` if available. Lines 31–32 load `secret-scrub` and `git-autonomy`. |
| `prompts/test-agent.md:28` group 22 | pass. "Safety constraints:" then the dirty-tree rule on the next line. |
| `opencode_agents/scripts/deploy.sh:256` | pass. `deploy_skills` starts there; OpenCode copy 265–268; Grok copy 274–277. Claude copy at 322 is markdown only. |
| Extra, group 20, `prompts/orchestrator.md:138` (4812 chars) | pass. "Your responsibilities:" and the MDU breakdown. |
| Extra, group 31, `prompts/introspector.md:7` (3779 chars) | pass. "Analyze the whole session tree…". |
| Extra, group 15, `prompts/introspector.md:60` | pass for the text ("Hard constraints:" / never edit definitions in loop mode). **Mismatch on membership:** the census lists this path twice at the same line, and the grok path twice. The 747-char block occurs once. A shorter related sentence is at line 27, and the grok bullet is at line 67, consistent with a block start at line 66. Do not read the doubled rows as four copies. |
| Extra, group 23, `grok/agents/grok-just-code-mid.md:15` | pass. "Hard constraints:" then never edit test files. |
| Extra, group 32, `overlays/prompts/mdu-code.md:1` | pass. Identity sentence (source spelling `exepert`). |
| Extra, group 33 vs group 37 | pass as a negative. `prompts/orchestrator.md:207` is the model-rotation ladder. `overlays/token-frugal.txt:1` is the short snippet. They are not the same block. |
| Extra, overlay QA load lines | pass as an absence. `overlays/prompts/qa.md` lines 28–36 have the browser and denied-shell gates and do not say `load it`. Matches the load-reference table, which omits this file. |

No failed content check was used as evidence.

## 9. Non-actions

MDU-78 changes no agent definition, no skill, no registry, no generated tree, no `FEATURE_BACKLOG.md`, and no `AGENTS.md`. It does not deploy. It does not commit. The only new tracked artifact is this report: `open-agent-definitions/docs/design/mdu-78-skill-extraction-analysis.md`.
