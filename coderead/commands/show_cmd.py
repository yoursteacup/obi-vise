from __future__ import annotations

import sqlite3
from argparse import Namespace

from coderead.render import render_chunk


def run(args: Namespace) -> int:
    conn = sqlite3.connect(args.index_db)
    conn.row_factory = sqlite3.Row
    chunk = conn.execute(
        """
        select chunks.id, chunks.thread_id, chunks.start_ordinal, chunks.end_ordinal, chunks.cwd, threads.title
        from chunks
        join threads on threads.id = chunks.thread_id
        where chunks.id = ?
        """,
        (args.chunk_id,),
    ).fetchone()
    if not chunk:
        print(f"Chunk {args.chunk_id} not found.")
        conn.close()
        return 1

    start = max(0, chunk["start_ordinal"] - args.context)
    end = chunk["end_ordinal"] + args.context
    items = conn.execute(
        """
        select ordinal, role, text
        from messages
        where thread_id = ?
          and ordinal between ? and ?
        order by ordinal
        """,
        (chunk["thread_id"], start, end),
    ).fetchall()
    conn.close()
    print(
        render_chunk(
            chunk_id=chunk["id"],
            title=chunk["title"],
            thread_id=chunk["thread_id"],
            cwd=chunk["cwd"],
            items=[(row["ordinal"], row["role"], row["text"]) for row in items],
        )
    )
    return 0
