from __future__ import annotations

import sqlite3
from pathlib import Path

from coderead.models import Thread


def connect_readonly(path: Path | str) -> sqlite3.Connection:
    resolved = Path(path).expanduser()
    uri = f"file:{resolved}?mode=ro&immutable=1"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def read_threads(state_db: Path | str, limit: int | None = None) -> list[Thread]:
    conn = connect_readonly(state_db)
    sql = """
        select
            id,
            rollout_path,
            created_at,
            updated_at,
            cwd,
            title,
            git_branch,
            git_sha,
            first_user_message
        from threads
        where archived = 0
        order by created_at desc
    """
    if limit:
        sql += f" limit {int(limit)}"
    rows = conn.execute(sql).fetchall()
    conn.close()
    return [
        Thread(
            id=row["id"],
            session_path=row["rollout_path"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            cwd=row["cwd"],
            title=row["title"],
            git_branch=row["git_branch"],
            git_sha=row["git_sha"],
            first_user_message=row["first_user_message"],
        )
        for row in rows
    ]
