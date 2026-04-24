from __future__ import annotations

import sqlite3
import time
from pathlib import Path

from coderead.indexing.chunking import messages_to_chunks
from coderead.indexing.schema import clear_index, ensure_schema
from coderead.sources.codex_state import read_threads
from coderead.sources.session_log import read_messages


def _connect(path: Path | str) -> sqlite3.Connection:
    path = Path(path).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def build_index(
    state_db: Path | str,
    index_db: Path | str,
    rebuild: bool = False,
    limit: int | None = None,
) -> dict[str, int]:
    state_db = Path(state_db).expanduser()
    index_db = Path(index_db).expanduser()
    threads = read_threads(state_db, limit=limit)
    conn = _connect(index_db)
    ensure_schema(conn)
    clear_index(conn)

    thread_count = 0
    message_count = 0
    chunk_count = 0

    for thread in threads:
        session_path = Path(thread.session_path).expanduser()
        if not session_path.exists():
            continue

        messages = read_messages(session_path=session_path, thread_id=thread.id)
        chunks = messages_to_chunks(thread, messages)
        if not messages:
            continue

        conn.execute(
            """
            insert into threads (
                id, session_path, created_at, updated_at, cwd, title, git_branch, git_sha, first_user_message
            ) values (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                thread.id,
                thread.session_path,
                thread.created_at,
                thread.updated_at,
                thread.cwd,
                thread.title,
                thread.git_branch,
                thread.git_sha,
                thread.first_user_message,
            ),
        )

        conn.executemany(
            """
            insert into messages (thread_id, ordinal, timestamp, role, text)
            values (?, ?, ?, ?, ?)
            """,
            [(m.thread_id, m.ordinal, m.timestamp, m.role, m.text) for m in messages],
        )

        for chunk in chunks:
            cursor = conn.execute(
                """
                insert into chunks (
                    thread_id, start_ordinal, end_ordinal, created_at, cwd, roles, text, summary_hint
                ) values (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    chunk.thread_id,
                    chunk.start_ordinal,
                    chunk.end_ordinal,
                    chunk.created_at,
                    chunk.cwd,
                    chunk.roles,
                    chunk.text,
                    chunk.summary_hint,
                ),
            )
            conn.execute(
                """
                insert into chunks_fts(rowid, text, cwd, thread_id, roles)
                values (?, ?, ?, ?, ?)
                """,
                (cursor.lastrowid, chunk.text, chunk.cwd, chunk.thread_id, chunk.roles),
            )

        thread_count += 1
        message_count += len(messages)
        chunk_count += len(chunks)

    conn.executemany(
        "insert into index_meta(key, value) values (?, ?)",
        [
            ("version", "1"),
            ("rebuilt_at", str(int(time.time()))),
            ("source_state_db", str(state_db)),
            ("rebuild_requested", "1" if rebuild else "0"),
        ],
    )
    conn.commit()
    conn.close()
    return {"threads": thread_count, "messages": message_count, "chunks": chunk_count}
