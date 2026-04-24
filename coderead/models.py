from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class Thread:
    id: str
    session_path: str
    created_at: int
    updated_at: int
    cwd: str
    title: str
    git_branch: str | None
    git_sha: str | None
    first_user_message: str


@dataclass(slots=True)
class Message:
    thread_id: str
    ordinal: int
    timestamp: str | None
    role: str
    text: str


@dataclass(slots=True)
class Chunk:
    id: int | None
    thread_id: str
    start_ordinal: int
    end_ordinal: int
    created_at: int | None
    cwd: str
    roles: str
    text: str
    summary_hint: str | None = None


@dataclass(slots=True)
class SearchResult:
    chunk_id: int
    thread_id: str
    score: float
    reason: str
    snippet: str
    cwd: str
    timestamp: int | None
    title: str
    start_ordinal: int
    end_ordinal: int
