# MDU-76 design · session_signals reads the session_part store migration

Fixes suggestion 20261202-2 (warn, 5 consecutive recurrences): OpenCode moved message content out of `session_message.data.content` (now `[]`/null on recent rows) into `session_part` (earliest row 2026-12-01T12:51:36Z; parts carry the mdu-51 typed-part shape), so `_collect_opencode_v2` reads zeros. Base repo only; tooling fix, no definition files, no HITL.

## Files surveyed (read surface)

- `skills/session-introspect/scripts/session_signals.py` — L150-174 (note constants, wording-trap comment); L1185-1364 (`_v2_extract_message`, `_v2_tool_event`, `_collect_opencode_v2`); grep hits L9/1053/1155/1304.
- `tests/test_mdu_51_v2_text_extraction.py` — L60-129 (SCHEMA, `_new_db`, row builders); L128-237 (`_add_v2_message`, part builders, `_seed_v2`, `_collect`); L700-749 + L780-807 (Note P / substring / note_t pins); L918-994 (AC-12 tripwire, HOME-override CLI e2e).
- `skills/session-introspect/SKILL.md` — L20-33 (log-locations table row).
- `FEATURE_BACKLOG.md` — MDU-76 row, L722-733.
- `agent-improvements.md` — 20261202-2 entry, L1106-1112, read in full.
- Grep-only (no full read): `.agents/memory/project.md` L126/L167, `docs/design/mdu-59-forensics.md` L8, `tests/test_mdu_75_dead_model_sweep.py` L118-149, `tests/test_mdu_55_introspector_discipline.py` L158-179, `tests/README.md`, `tests/` note-text scan.

## D1 · Join semantics and the extraction change

Scope: the assistant-row loop of `_collect_opencode_v2` only; v1 collector, dispatch, CLI untouched.

1. **Message SELECT gains the id column** — `SELECT id, session_id, data, time_created FROM session_message …` (only `id,` is new; needed to key parts to messages). No LEFT JOIN in this query: it row-multiplies assistant rows and forces dedupe; a second scoped query keeps the row loop and the pinned `type = 'assistant'` / `ORDER BY time_created` clauses intact.
2. **New helper `_v2_parts_by_message(conn, session_ids) -> dict[str, list[dict]]`**, called at most once per collection, lazily on the first empty-content message (memoized; pure-legacy sessions never touch the table). Internals, in order: one-shot existence probe `SELECT 1 FROM sqlite_master WHERE type='table' AND name='session_part'` → absent ⇒ return `{}` silently — **hard compatibility invariant**: pre-migration stores and the mdu-51 fixtures (L780) lack the table and must pass unmodified. Else one scoped read `SELECT message_id, data FROM session_part WHERE session_id IN (…same session id list…) ORDER BY message_id, ordinal`, grouped into the dict keyed by message_id; any other `sqlite3.Error` ⇒ `{}` (degrades to the D2 note, no false clean). session_id scope + message_id dict lookup implements the required join on message_id + session_id; `ordinal` gives part order within a message.
3. **Source selection:** hoist the part walk out of `_v2_extract_message` into `_v2_extract_parts(parts)` (identical rules; `_v2_extract_message` delegates to it). If `msg["content"]` is a non-empty list, inline content wins (legacy and any transitional row never double-count). If content is missing/`[]`/non-list ⇒ `text, tools = _v2_extract_parts(map.get(row_id) or [])`.
4. **Part mapping (unchanged mdu-51 semantics on the new source):** `text` parts join with single spaces into the assistant message event; `reasoning` parts always skipped; `tool` parts → one synthetic `role="tool"` event via the unchanged `_v2_tool_event` — name required, `state.status` in (`running`, `streaming`) skipped, `tool_error` iff status in (`error`, `failed`), tokens stay on the message event, `permission_requested` always False, `executed`/`metadata` never consulted (state.status authoritative). Malformed part rows (bad JSON, non-dict) are skipped per-row without crashing.
5. **Counts and info shape frozen:** `messages`/`text_events`/`tool_events` count exactly as today; the `v2_extraction` dict gains NO key (two dict-equality pins, mdu-51 L752/L984); no new notes.

## D2 · Fallback note (both sources empty)

`V2_TEXT_MISSING_NOTE` wording is **unchanged** — "carried extractable text" is source-agnostic and stays true with either source; it contains neither `v1` nor `store selected` (wording trap verified against the substring pin mdu-51 L720-728 and the prefix pin L795-801). The fire condition `messages > 0 and text_events == 0` already means "inline AND session_part both empty", so no logic change either. `V2_PERMISSION_NOTE` unchanged.

## D3 · Hermetic fixtures — new file `tests/test_mdu_76_session_part.py`

New file, NOT an extension of `test_mdu_51_v2_text_extraction.py`: (a) adding `session_part` to the mdu-51 SCHEMA would destroy its accidental missing-table-guard coverage (the L780 fixture), which must keep passing byte-unmodified; (b) the only permitted mdu-51 touch is the D4 tripwire edit, keeping that diff auditable. Conventions per mdu-50/51: throwaway `tmp_path` SQLite, `db_path=` injection for collector tests, HOME-override subprocess for CLI subtests; import the mdu-51 builders (`_new_db`, `_add_session`, `_add_v2_message`, `_text`, `_reasoning`, `_tool`, CWD, timestamps) instead of copying them, then append a local DDL `CREATE TABLE session_part (id, session_id, message_id, ordinal, type, data)`. Required cases:

1. Parts-only row (content absent; a second fixture with `content: []`) holding text + reasoning + finalized tool parts ⇒ 1 message event (reasoning excluded), tool_events > 0, note_t absent.
2. One legacy inline row + one parts-only row in the same db ⇒ both extract (precedence + revival in one store).
3. Parts inserted out of ordinal order ⇒ text-join order and tool-event order follow `ordinal`, not rowid.
4. running/streaming/nameless parts in session_part ⇒ no tool events.
5. Table present, no rows for the message (both sources empty, table existing) ⇒ note_t fires (AC-4; distinct from case 7).
6. Cross-session part row (right `message_id`, wrong `session_id`) ⇒ not attached (pins the two-column scope).
7. Plain `_seed_v2` db (no session_part DDL) + a no-content row ⇒ no crash, message events still emitted, note_t fires (the missing-table guard; mirrors mdu-51 L780 unmodified).
8. Malformed part `data` rows ⇒ skipped, good parts still counted.
9. CLI e2e with HOME override ⇒ `v2_extraction` reports nonzero text/tool events, NOTE_P present, note_t absent.

## D4 · Pins and tripwires (deliberate, same cycle)

Exactly one mdu-51 edit — `test_v2_collector_sql_is_unchanged` (L922-930), with a dated comment (2026-12-04, MDU-76; 20261201-1 rule: pin changes carry a dated note, not silent count drift). The pinned excerpt today:

```python
assert source.count("FROM session_v2") == 4
assert "SELECT session_id, data, time_created FROM session_message" in source
assert source.count("FROM session_message") == 1
```

becomes: keep the counts (`FROM session_v2` == 4, `FROM session_message` == 1); change the substring to `"SELECT id, session_id, data, time_created FROM session_message"` (the added `id` keys part correlation); ADD `assert source.count("FROM session_part") == 1` (the single lazy scoped read); keep `AND type = 'assistant'` and `ORDER BY time_created`; docstring gains the dated note; test name kept. Every other pin verified UNTOUCHED: note prefix (L795), note substrings (L720), dict-equality `v2_extraction` (L752/L984), the no-table fixture (L780), SKILL.md structure pins (mdu-55 L163-179 — our edit adds no heading), dead-model sweep exclusion (mdu-75 L125 — no model ids added).

## D5 · SKILL.md update (short, additive)

One edit inside the OpenCode row of the log-locations table (L27), appended after the existing v2 shapes: since 2026-12-01 message content lives in `session_part` (`data` JSON = one typed part per row, keyed by `session_id` + `message_id`, ordered by `ordinal`); `session_message.data.content` is `[]`/null on recent rows; the collector reads inline content first, `session_part` second. No heading changes, no permission-paragraph edits (mdu-55/mdu-51 SKILL pins stay green).

## D6 · Live verification (AC-1)

Run by **devops** (unrestricted shell; QA children have restricted shells; orchestrator is the fallback owner), one-shot after implement and before commit: `timeout 120 python3 skills/session-introspect/scripts/session_signals.py --harness opencode --session-id <this MDU's root session id>` — the MDU-76 session is post-2026-12-01 by construction, and the script already opens the store read-only (`file:…?mode=ro`). PASS = `v2_extraction.text_events > 0` and `tool_events > 0`, note_t absent. Save stdout JSON to `runs/mdu-76-session-part-extraction/live-verification.json` (`runs/` is gitignored — the counts are quoted in the commit message and the introspection note instead of committing the artifact). The post-QA loop-mode introspection independently re-observes nonzero counts, closing AC-1's "verified live in this MDU's introspection".

## D7 · Exclusions

- Permission extraction stays out (Note P: UNKNOWN on v2, project-scoped table); `permission_requested` stays False on v2 events.
- No v1-collector, dispatch, CLI-flag, or other-detector semantics changes (AC-3); no new signal kinds; `v2_extraction` shape frozen.
- No overlay-repo changes, no agent prompts/definitions, no HITL; the introspector's own shell allowlist unchanged.
- The store schema is upstream and read-only: no migration, no writes, ever.
- Suggestion-status flips (20261202-2; stale 20261101-3 RESOLVED) happen in the loop-mode introspection pass per 20261201-1, not in this MDU's code.

## Acceptance criteria → backlog row mapping

- AC-1 live nonzero on a real post-2026-12-01 store ⇒ D6 one-shot + this MDU's own introspection.
- AC-2 hermetic coverage of both row shapes, reasoning excluded, finalized-tool semantics ⇒ D3 cases 1-9.
- AC-3 suite green, tripwire updated deliberately with a dated note, no other detector semantics change ⇒ D4 + D1.5; suite 1123 → ~1132 (test-agent owns the exact count).
- AC-4 disclosure note fires when both sources are empty ⇒ D2; D3 cases 5 and 7.

## Risks (unresolved from the surveyed files)

1. `session_part` column names (`message_id`, `ordinal`, `data`) come from the mdu-71 root-cause probe notes, not from a live read this pass (the design session had no shell). Implementer step 0: read-only `PRAGMA table_info(session_part)` on the real store (open `file:…?mode=ro`) and adapt names if they differ — the design intent (message_id + session_id scope, ordinal order, one typed part per `data` JSON row) is fixed. If the probe contradicts "data JSON = mdu-51 part shape", only the row→dict assembly in D1.2 changes.
2. One scoped parts query per collection on a ~2.7 GB store — accepted (the script runs once per introspection; the read is skipped entirely for pure-legacy sessions). If D6 shows it slow, an upstream index request is out of scope here.
