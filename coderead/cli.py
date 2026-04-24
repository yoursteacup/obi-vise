from __future__ import annotations

import argparse
from pathlib import Path

from coderead.commands import index_cmd, search_cmd, show_cmd, threads_cmd
from coderead.config import DEFAULT_CONFIG


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="coderead")
    subparsers = parser.add_subparsers(dest="command", required=True)
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("--state-db", type=Path, default=DEFAULT_CONFIG.state_db)
    shared.add_argument("--index-db", type=Path, default=DEFAULT_CONFIG.index_db)

    index_parser = subparsers.add_parser(
        "index",
        help="Build the local search index",
        parents=[shared],
    )
    index_parser.add_argument("--rebuild", action="store_true")
    index_parser.add_argument("--limit", type=int, default=None)
    index_parser.set_defaults(func=index_cmd.run)

    search_parser = subparsers.add_parser(
        "search",
        help="Search indexed chunks",
        parents=[shared],
    )
    search_parser.add_argument("query")
    search_parser.add_argument("--cwd")
    search_parser.add_argument("--role", choices=["user", "assistant"])
    search_parser.add_argument("--since")
    search_parser.add_argument("--limit", type=int, default=10)
    search_parser.add_argument("--thread")
    search_parser.add_argument("--json", action="store_true")
    search_parser.set_defaults(func=search_cmd.run)

    show_parser = subparsers.add_parser(
        "show",
        help="Show chunk with nearby messages",
        parents=[shared],
    )
    show_parser.add_argument("chunk_id", type=int)
    show_parser.add_argument("--context", type=int, default=2)
    show_parser.set_defaults(func=show_cmd.run)

    threads_parser = subparsers.add_parser(
        "threads",
        help="List indexed threads",
        parents=[shared],
    )
    threads_parser.add_argument("--cwd")
    threads_parser.add_argument("--since")
    threads_parser.add_argument("--limit", type=int, default=20)
    threads_parser.set_defaults(func=threads_cmd.run)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)
