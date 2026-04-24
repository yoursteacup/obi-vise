from __future__ import annotations

import sqlite3


SCHEMA_SQL = """
create table if not exists threads (
    id text primary key,
    session_path text not null,
    created_at integer not null,
    updated_at integer,
    cwd text,
    title text,
    git_branch text,
    git_sha text,
    first_user_message text
);

create table if not exists messages (
    id integer primary key autoincrement,
    thread_id text not null,
    ordinal integer not null,
    timestamp text,
    role text not null,
    text text not null
);

create table if not exists chunks (
    id integer primary key autoincrement,
    thread_id text not null,
    start_ordinal integer not null,
    end_ordinal integer not null,
    created_at integer,
    cwd text,
    roles text,
    text text not null,
    summary_hint text
);

create virtual table if not exists chunks_fts using fts5(
    text,
    cwd,
    thread_id,
    roles
);

create table if not exists index_meta (
    key text primary key,
    value text not null
);

create index if not exists idx_messages_thread_ordinal on messages(thread_id, ordinal);
create index if not exists idx_chunks_thread_ordinal on chunks(thread_id, start_ordinal, end_ordinal);
create index if not exists idx_threads_created_at on threads(created_at desc);
"""


def ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA_SQL)


def clear_index(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        delete from threads;
        delete from messages;
        delete from chunks;
        delete from chunks_fts;
        delete from index_meta;
        """
    )
