from __future__ import annotations

import json
from pathlib import Path

from coderead.models import Message


def _extract_content(parts: list[dict]) -> str:
    texts: list[str] = []
    for part in parts:
        value = part.get("text")
        if isinstance(value, str) and value.strip():
            texts.append(value.strip())
    return "\n\n".join(texts).strip()


def read_messages(session_path: Path, thread_id: str) -> list[Message]:
    messages: list[Message] = []
    ordinal = 0
    with session_path.open(encoding="utf-8") as handle:
        for line in handle:
            record = json.loads(line)
            timestamp = record.get("timestamp")
            payload = record.get("payload") or {}
            record_type = record.get("type")

            if record_type == "event_msg" and payload.get("type") == "user_message":
                text = (payload.get("message") or "").strip()
                if text:
                    messages.append(
                        Message(
                            thread_id=thread_id,
                            ordinal=ordinal,
                            timestamp=timestamp,
                            role="user",
                            text=text,
                        )
                    )
                    ordinal += 1
                continue

            if record_type == "response_item" and payload.get("type") == "message":
                role = payload.get("role")
                if role != "assistant":
                    continue
                text = _extract_content(payload.get("content") or [])
                if text:
                    messages.append(
                        Message(
                            thread_id=thread_id,
                            ordinal=ordinal,
                            timestamp=timestamp,
                            role="assistant",
                            text=text,
                        )
                    )
                    ordinal += 1
    return messages
