from __future__ import annotations

import json
from argparse import Namespace
from dataclasses import asdict

from coderead.render import render_results
from coderead.search.engine import SearchFilters, parse_since, search_index


def run(args: Namespace) -> int:
    filters = SearchFilters(
        cwd=args.cwd,
        role=args.role,
        thread_id=args.thread,
        since_days=parse_since(args.since),
        limit=args.limit,
    )
    results = search_index(args.index_db, args.query, filters)
    if args.json:
        print(json.dumps([asdict(item) for item in results], ensure_ascii=False, indent=2))
    else:
        print(render_results(results))
    return 0
