from __future__ import annotations

import math
import time


def score_result(
    *,
    query: str,
    text: str,
    raw_rank: float,
    result_cwd: str,
    filter_cwd: str | None,
    roles: str,
    filter_role: str | None,
    created_at: int | None,
) -> tuple[float, str]:
    score = -raw_rank
    reasons: list[str] = ["fts"]

    lower_query = query.casefold()
    lower_text = text.casefold()

    if lower_query in lower_text:
        score += 2.5
        reasons.append("exact substring")

    if filter_cwd and result_cwd == filter_cwd:
        score += 1.0
        reasons.append("cwd boost")

    if filter_role and filter_role in roles:
        score += 0.5
        reasons.append("role match")

    if created_at:
        age_days = max((time.time() - created_at) / 86400.0, 0.0)
        freshness = max(0.0, 1.2 - math.log10(age_days + 1))
        if freshness > 0:
            score += freshness
            reasons.append("recent")

    return score, " + ".join(reasons)
