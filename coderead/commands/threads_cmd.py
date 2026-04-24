from __future__ import annotations

import sqlite3
from argparse import Namespace
from datetime import datetime, timezone

from coderead.search.engine import parse_since


def _fmt(timestamp: int) -> str:
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).strftime("%Y-%m-%d")


def run(args: Namespace) -> int:
    conn = sqlite3.connect(args.index_db)
    conn.row_factory = sqlite3.Row
    sql = """
        select id, created_at, cwd, title
        from threads
        where 1=1
    """
    params: list[object] = []
    if args.cwd:
        sql += " and cwd = ?"
        params.append(args.cwd)
    since_days = parse_since(args.since)
    if since_days is not None:
        sql += " and created_at >= strftime('%s','now') - (? * 86400)"
        params.append(since_days)
    sql += " order by created_at desc limit ?"
    params.append(args.limit)
    rows = conn.execute(sql, params).fetchall()
    conn.close()

    for row in rows:
        print(f"{row['id']} {_fmt(row['created_at'])} {row['cwd']}")
        print(f"  {row['title']}")
    return 0
