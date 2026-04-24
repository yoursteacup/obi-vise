from __future__ import annotations

from argparse import Namespace

from coderead.indexing.builder import build_index
from coderead.render import render_index_summary


def run(args: Namespace) -> int:
    stats = build_index(
        state_db=args.state_db,
        index_db=args.index_db,
        rebuild=args.rebuild,
        limit=args.limit,
    )
    print(render_index_summary(stats, str(args.index_db)))
    return 0
