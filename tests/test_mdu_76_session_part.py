"""MDU-76: OpenCode reads post-2026-12-01 content from ``session_part``.

Every fixture is a throwaway SQLite database built here under ``tmp_path``.
The developer's real session store is never opened.  The mdu-51 builders are
imported rather than copied; this file only adds the upstream ``session_part``
DDL and row helper.

Covers:
* parts-only rows (content absent or ``[]``) with reasoning excluded,
* inline content winning over parts in the same store,
* ``ordinal`` ordering and cross-session scoping,
* the missing-table guard for pre-migration stores,
* malformed part rows, and the both-sources-empty disclosure note.
"""

from __future__ import annotations

import json

import pytest

from test_mdu_51_v2_text_extraction import (
    CWD,
    NOTE_P,
    V2_NEWEST_ISO,
    V2_NEWEST_MS,
    _add_session,
    _add_v2_message,
    _collect,
    _message_events,
    _new_db,
    _reasoning,
    _run_cli,
    _text,
    _tool,
    _tool_events,
)

PARTS_SCHEMA = """
CREATE TABLE session_part (
    id TEXT PRIMARY KEY,
    session_id TEXT,
    message_id TEXT,
    ordinal INTEGER,
    type TEXT,
    data TEXT
);
"""


def _db_with_parts(tmp_path):
    """A v2 root at ``CWD`` plus the upstream ``session_part`` table."""
    db = tmp_path / "opencode.db"
    conn = _new_db(db)
    conn.executescript(PARTS_SCHEMA)
    _add_session(conn, "session_v2", "v2-root", CWD, V2_NEWEST_ISO)
    return db, conn


def _add_part(
    conn,
    sid: str,
    mid: str,
    ordinal: int,
    part: dict | None = None,
    *,
    part_id: str | None = None,
    raw_data: str | None = None,
) -> None:
    payload = raw_data if raw_data is not None else json.dumps(part)
    ptype = part.get("type") if isinstance(part, dict) else None
    conn.execute(
        "INSERT INTO session_part (id, session_id, message_id, ordinal, type, data) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (part_id or f"{mid}-p{ordinal}", sid, mid, ordinal, ptype, payload),
    )


# ---------------------------------------------------------------------------
# Case 1: parts-only row, both content-absent and content==[] shapes
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("content_mode", ["absent", "empty_list"])
def test_parts_only_row_extracts_text_and_tools(tmp_path, content_mode) -> None:
    db, conn = _db_with_parts(tmp_path)
    mid = "v2-m1"
    if content_mode == "absent":
        _add_v2_message(conn, mid, "v2-root", content=None)
    else:
        _add_v2_message(conn, mid, "v2-root", content=[])
    _add_part(conn, "v2-root", mid, 0, _text("REAL TEXT from parts"))
    _add_part(conn, "v2-root", mid, 1, _reasoning("COT-MARKER never a verdict"))
    _add_part(
        conn, "v2-root", mid, 2, _tool("read", tool_input={"path": "a.py"})
    )
    conn.commit()
    conn.close()

    events, info, notes = _collect(db)

    msgs = _message_events(events)
    assert len(msgs) == 1
    assert "REAL TEXT from parts" in msgs[0]["text"]
    assert "COT-MARKER" not in msgs[0]["text"]
    assert info["v2_extraction"]["messages"] == 1
    assert info["v2_extraction"]["text_events"] == 1
    assert info["v2_extraction"]["tool_events"] == 1
    assert not any("v2 text extraction" in note for note in notes)


# ---------------------------------------------------------------------------
# Case 2: legacy inline row + parts-only row revive in one store
# ---------------------------------------------------------------------------


def test_inline_and_parts_rows_both_extract(tmp_path) -> None:
    db, conn = _db_with_parts(tmp_path)
    _add_v2_message(
        conn,
        "v2-inline",
        "v2-root",
        content=[_text("inline text")],
        time_created=V2_NEWEST_MS,
    )
    _add_v2_message(
        conn,
        "v2-parts",
        "v2-root",
        content=None,
        time_created=V2_NEWEST_MS + 1_000,
    )
    # A part row on the inline message must not override its inline content.
    _add_part(conn, "v2-root", "v2-inline", 0, _text("SHOULD NOT WIN"))
    _add_part(conn, "v2-root", "v2-parts", 0, _text("parts text"))
    _add_part(
        conn, "v2-root", "v2-parts", 1, _tool("read", tool_input={"path": "b.py"})
    )
    conn.commit()
    conn.close()

    events, info, _notes = _collect(db)

    joined = " ".join(e["text"] for e in _message_events(events))
    assert "inline text" in joined
    assert "parts text" in joined
    assert "SHOULD NOT WIN" not in joined
    assert info["v2_extraction"]["text_events"] == 2
    assert info["v2_extraction"]["tool_events"] == 1


# ---------------------------------------------------------------------------
# Case 3: ordering follows ``ordinal``, not insertion rowid
# ---------------------------------------------------------------------------


def test_parts_follow_ordinal_not_insertion_order(tmp_path) -> None:
    db, conn = _db_with_parts(tmp_path)
    mid = "v2-m1"
    _add_v2_message(conn, mid, "v2-root", content=None)
    # Insert out of ordinal order on purpose.
    _add_part(conn, "v2-root", mid, 3, _text("last"))
    _add_part(
        conn, "v2-root", mid, 1, _tool("read", tool_input={"path": "a.py"})
    )
    _add_part(conn, "v2-root", mid, 0, _text("first"))
    _add_part(
        conn, "v2-root", mid, 2, _tool("grep", tool_input={"path": "b.py"})
    )
    conn.commit()
    conn.close()

    events, _info, _notes = _collect(db)

    msgs = _message_events(events)
    assert msgs[0]["text"].strip() == "first last"
    assert [e["tool"] for e in _tool_events(events)] == ["read", "grep"]


# ---------------------------------------------------------------------------
# Case 4: in-flight and nameless tool parts never count
# ---------------------------------------------------------------------------


def test_running_streaming_and_nameless_parts_emit_no_tools(tmp_path) -> None:
    db, conn = _db_with_parts(tmp_path)
    mid = "v2-m1"
    _add_v2_message(conn, mid, "v2-root", content=None)
    _add_part(conn, "v2-root", mid, 0, _text("text only"))
    _add_part(conn, "v2-root", mid, 1, _tool("read", status="running"))
    _add_part(conn, "v2-root", mid, 2, _tool("grep", status="streaming"))
    _add_part(
        conn,
        "v2-root",
        mid,
        3,
        {"type": "tool", "state": {"status": "completed", "input": {}}},
    )
    conn.commit()
    conn.close()

    events, info, _notes = _collect(db)

    assert info["v2_extraction"]["tool_events"] == 0
    assert _tool_events(events) == []


# ---------------------------------------------------------------------------
# Case 5: table present but no rows -> both sources empty -> note_t fires
# ---------------------------------------------------------------------------


def test_empty_parts_table_fires_note_t(tmp_path) -> None:
    db, conn = _db_with_parts(tmp_path)
    _add_v2_message(conn, "v2-m1", "v2-root", content=None)
    conn.commit()
    conn.close()

    events, info, notes = _collect(db)

    assert len(_message_events(events)) == 1
    assert info["v2_extraction"]["messages"] == 1
    assert info["v2_extraction"]["text_events"] == 0
    assert NOTE_P in notes
    assert any(
        note.startswith(
            "v2 text extraction: none of 1 assistant message(s) carried "
            "extractable text"
        )
        for note in notes
    )


# ---------------------------------------------------------------------------
# Case 6: a part keyed to the wrong session is not attached
# ---------------------------------------------------------------------------


def test_cross_session_part_is_not_attached(tmp_path) -> None:
    db, conn = _db_with_parts(tmp_path)
    mid = "v2-m1"
    _add_v2_message(conn, mid, "v2-root", content=None)
    # Right message_id, wrong session_id: must be excluded by the scope.
    _add_part(conn, "other-session", mid, 0, _text("foreign text"))
    conn.commit()
    conn.close()

    events, info, notes = _collect(db)

    msgs = _message_events(events)
    assert len(msgs) == 1
    assert "foreign text" not in msgs[0]["text"]
    assert info["v2_extraction"]["text_events"] == 0
    assert any("v2 text extraction" in note for note in notes)


# ---------------------------------------------------------------------------
# Case 7: pre-migration store without the table still works (missing guard)
# ---------------------------------------------------------------------------


def test_missing_parts_table_does_not_crash(tmp_path) -> None:
    db = tmp_path / "opencode.db"
    conn = _new_db(db)
    _add_session(conn, "session_v2", "v2-root", CWD, V2_NEWEST_ISO)
    _add_v2_message(conn, "v2-m1", "v2-root", content=None)
    conn.commit()
    conn.close()

    events, info, notes = _collect(db)

    assert len(_message_events(events)) == 1
    assert info["v2_extraction"]["messages"] == 1
    assert info["v2_extraction"]["text_events"] == 0
    assert any("v2 text extraction" in note for note in notes)


# ---------------------------------------------------------------------------
# Case 8: malformed part data is skipped, good parts still count
# ---------------------------------------------------------------------------


def test_malformed_part_rows_are_skipped(tmp_path) -> None:
    db, conn = _db_with_parts(tmp_path)
    mid = "v2-m1"
    _add_v2_message(conn, mid, "v2-root", content=None)
    _add_part(conn, "v2-root", mid, 0, raw_data="not-json{")
    _add_part(conn, "v2-root", mid, 1, raw_data=json.dumps(["not", "a", "dict"]))
    _add_part(conn, "v2-root", mid, 2, _text("good text"))
    _add_part(
        conn, "v2-root", mid, 3, _tool("read", tool_input={"path": "c.py"})
    )
    # A text part whose data column is SQL NULL: the ``prow["data"] or "{}"``
    # fallback plus the isinstance-dict filter must skip it without crashing.
    conn.execute(
        "INSERT INTO session_part (id, session_id, message_id, ordinal, type, data) "
        "VALUES (?, ?, ?, ?, ?, NULL)",
        ("null-p", "v2-root", mid, 4, "text"),
    )
    conn.commit()
    conn.close()

    events, info, notes = _collect(db)

    joined = " ".join(e["text"] for e in _message_events(events))
    assert joined.strip() == "good text"
    assert info["v2_extraction"]["text_events"] == 1
    assert info["v2_extraction"]["tool_events"] == 1
    assert not any("v2 text extraction" in note for note in notes)


# ---------------------------------------------------------------------------
# Case 9: CLI end to end with overridden HOME reads session_part
# ---------------------------------------------------------------------------


def test_cli_reads_session_part_with_home_override(tmp_path) -> None:
    home = tmp_path / "home"
    repo = tmp_path / "repo"
    repo.mkdir(parents=True, exist_ok=True)
    db = home / ".local" / "share" / "opencode" / "opencode.db"
    conn = _new_db(db)
    conn.executescript(PARTS_SCHEMA)
    _add_session(conn, "session_v2", "v2-root", str(repo), V2_NEWEST_ISO)
    _add_v2_message(conn, "v2-m1", "v2-root", agent="code-reviewer", content=None)
    _add_part(conn, "v2-root", "v2-m1", 0, _text("REQUEST CHANGES: parts text"))
    _add_part(
        conn, "v2-root", "v2-m1", 1, _tool("read", tool_input={"path": "src/a.py"})
    )
    conn.commit()
    conn.close()

    result = _run_cli(home, "--cwd", str(repo))

    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert data["info"]["store"] == "v2"
    extraction = data["info"]["v2_extraction"]
    assert extraction["text_events"] > 0
    assert extraction["tool_events"] > 0
    assert NOTE_P in data["notes"]
    assert not any("v2 text extraction" in note for note in data["notes"])
