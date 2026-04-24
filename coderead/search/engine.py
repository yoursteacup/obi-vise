from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path

from coderead.models import SearchResult
from coderead.search.query_parser import normalize_query
from coderead.search.ranking import score_result


@dataclass(slots=True)
class SearchFilters:
    cwd: str | None = None
    role: str | None = None
    thread_id: str | None = None
    since_days: int | None = None
    limit: int = 10


def _connect(index_db: Path | str) -> sqlite3.Connection:
    conn = sqlite3.connect(Path(index_db).expanduser())
    conn.row_factory = sqlite3.Row
    return conn


def _parse_since_days(raw: str | None) -> int | None:
    if not raw:
        return None
    match = re.fullmatch(r"(\d+)d", raw.strip())
    if not match:
        raise ValueError("Expected --since like 7d")
    return int(match.group(1))


def search_index(index_db: Path | str, query: str, filters: SearchFilters) -> list[SearchResult]:
    normalized = normalize_query(query)
    conn = _connect(index_db)
    where = []
    params: list[object] = [normalized]

    if filters.cwd:
        where.append("chunks.cwd = ?")
        params.append(filters.cwd)
    if filters.role:
        where.append("chunks.roles = ?")
        params.append(filters.role)
    if filters.thread_id:
        where.append("chunks.thread_id = ?")
        params.append(filters.thread_id)
    if filters.since_days is not None:
        where.append("threads.created_at >= strftime('%s','now') - (? * 86400)")
        params.append(filters.since_days)

    sql = """
        select
            chunks.id as chunk_id,
            chunks.thread_id,
            chunks.text,
            chunks.cwd,
            chunks.roles,
            chunks.created_at,
            chunks.start_ordinal,
            chunks.end_ordinal,
            threads.title,
            snippet(chunks_fts, 0, '[', ']', ' ... ', 24) as snippet,
            bm25(chunks_fts, 10.0, 2.0, 1.0, 1.0) as raw_rank
        from chunks_fts
        join chunks on chunks.id = chunks_fts.rowid
        join threads on threads.id = chunks.thread_id
        where chunks_fts match ?
    """
    if where:
        sql += " and " + " and ".join(where)
    sql += " order by raw_rank limit ?"
    params.append(filters.limit * 5)

    try:
        rows = conn.execute(sql, params).fetchall()
    except sqlite3.OperationalError:
        like_where = ["lower(chunks.text) like '%' || lower(?) || '%'"]
        like_params: list[object] = [normalized]
        if filters.cwd:
            like_where.append("chunks.cwd = ?")
            like_params.append(filters.cwd)
        if filters.role:
            like_where.append("chunks.roles = ?")
            like_params.append(filters.role)
        if filters.thread_id:
            like_where.append("chunks.thread_id = ?")
            like_params.append(filters.thread_id)
        if filters.since_days is not None:
            like_where.append("threads.created_at >= strftime('%s','now') - (? * 86400)")
            like_params.append(filters.since_days)
        like_params.append(filters.limit * 5)
        rows = conn.execute(
            f"""
            select
                chunks.id as chunk_id,
                chunks.thread_id,
                chunks.text,
                chunks.cwd,
                chunks.roles,
                chunks.created_at,
                chunks.start_ordinal,
                chunks.end_ordinal,
                threads.title,
                substr(chunks.text, 1, 220) as snippet,
                0.0 as raw_rank
            from chunks
            join threads on threads.id = chunks.thread_id
            where {' and '.join(like_where)}
            order by chunks.created_at desc
            limit ?
            """,
            like_params,
        ).fetchall()

    results: list[SearchResult] = []
    for row in rows:
        score, reason = score_result(
            query=normalized,
            text=row["text"],
            raw_rank=row["raw_rank"],
            result_cwd=row["cwd"],
            filter_cwd=filters.cwd,
            roles=row["roles"],
            filter_role=filters.role,
            created_at=row["created_at"],
        )
        results.append(
            SearchResult(
                chunk_id=row["chunk_id"],
                thread_id=row["thread_id"],
                score=score,
                reason=reason,
                snippet=row["snippet"],
                cwd=row["cwd"],
                timestamp=row["created_at"],
                title=row["title"],
                start_ordinal=row["start_ordinal"],
                end_ordinal=row["end_ordinal"],
            )
        )

    conn.close()
    return sorted(results, key=lambda item: item.score, reverse=True)[: filters.limit]


def parse_since(value: str | None) -> int | None:
    return _parse_since_days(value)
