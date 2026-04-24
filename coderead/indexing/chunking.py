from __future__ import annotations

from coderead.models import Chunk, Message, Thread


def messages_to_chunks(thread: Thread, messages: list[Message]) -> list[Chunk]:
    chunks: list[Chunk] = []
    for message in messages:
        chunks.append(
            Chunk(
                id=None,
                thread_id=thread.id,
                start_ordinal=message.ordinal,
                end_ordinal=message.ordinal,
                created_at=thread.created_at,
                cwd=thread.cwd,
                roles=message.role,
                text=message.text,
            )
        )
    return chunks
