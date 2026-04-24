from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


def _expand(path: str) -> Path:
    return Path(path).expanduser()


@dataclass(slots=True)
class AppConfig:
    state_db: Path = _expand("~/.codex/state_5.sqlite")
    index_db: Path = _expand("~/.codex/memories/obi-vise/index.sqlite")


DEFAULT_CONFIG = AppConfig()
