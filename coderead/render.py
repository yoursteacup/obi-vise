from __future__ import annotations

from datetime import datetime, timezone

from coderead.models import SearchResult


def _fmt_ts(timestamp: int | None) -> str:
    if not timestamp:
        return "-"
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).strftime("%Y-%m-%d")


def render_index_summary(stats: dict[str, int], index_db: str) -> str:
    return (
        f"Indexed {stats['threads']} threads, {stats['messages']} messages, "
        f"{stats['chunks']} chunks into {index_db}"
    )


def render_results(results: list[SearchResult]) -> str:
    if not results:
        return "No results."
    lines: list[str] = []
    for result in results:
        lines.append(
            f"[{result.chunk_id}] score={result.score:.2f} {result.title}"
        )
        lines.append(
            f"  thread={result.thread_id} date={_fmt_ts(result.timestamp)} cwd={result.cwd}"
        )
        lines.append(f"  reason={result.reason}")
        lines.append(f"  {result.snippet}")
        lines.append("")
    return "\n".join(lines).rstrip()


def render_chunk(
    *,
    chunk_id: int,
    title: str,
    thread_id: str,
    cwd: str,
    items: list[tuple[int, str, str]],
) -> str:
    lines = [f"Chunk {chunk_id} in {title}", f"thread={thread_id} cwd={cwd}", ""]
    for ordinal, role, text in items:
        lines.append(f"{ordinal:>4} {role}: {text}")
        lines.append("")
    return "\n".join(lines).rstrip()
