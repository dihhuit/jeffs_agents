# adhoc-20261110-2 — settle cache-miss severity warn to high

Parent: `adhoc-ergo-dual-emission-r3` base-log pass, chosen by the user on 2026-12-13.

## Decision

In-conversation design. The orchestrator read `agent-improvements.md` lines 973–995 in this session. This is a log settlement, not a prompt or code change.

The mdu-73 note on `20261110-2` sets the bar: escalate from warn to high if a no-pause fresh run still misses. The 2026-12-11 `adhoc-ergo-dual-emission` note on the same entry records that bar as met: cache_miss ×2, session created for the work (13:56:40Z equals the first event), max inter-event gap 323s, store-probed rows at 14:11:38Z (input 83,173, cache_read 0) and 14:18:14Z (input 91,818, cache_read 0). The caveat in that note stays: the start was the sanctioned MDU-72 resume block and carried no prior store transcript. The user chose this pass, so the caveat does not keep the severity at warn.

## Scope

1. On the open header for `20261110-2`, change `severity: warn` to `severity: high`. Leave the checkbox open. Leave the `REOPENED 2026-12-02 (mdu-73)` suffix.
2. Append one note dated 2026-12-13 under that entry. The note states the bar, cites the 2026-12-11 evidence already on the entry, records the user's choice, and states that the definition-change sentence is unchanged.

## Out of scope

- No edit under `prompts/` or `grok/agents/`.
- Do not apply `20261211-5`, `20261212-1`, or `20261212-2`. The user did not type `apply the definition diffs`.
- Do not resolve the checkbox. The gate still misses on fresh runs; only the severity changes.
- Tests `tests/test_mdu_63_guards.py` and `tests/test_mdu_64_manifest_qa_row.py` pin the prompt clause, not this severity word. They must stay green without edits.

## Deploy

Nothing to build or install. A diff that touches only `agent-improvements.md` and this design note is the deploy check.
