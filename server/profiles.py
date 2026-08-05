"""Response-profile badges — plain-English labels derived from real data.

Every badge is a comparative, explainable heuristic over the responses of a
single run (never an absolute claim about a model). Badge keys are returned
per response id; the frontend maps keys to display text and explanations.
Pure functions — unit-tested without a DB.
"""

from __future__ import annotations

from typing import Iterable, Optional


def _extreme(candidates: Iterable[tuple[int, float]], pick_min: bool) -> Optional[int]:
    """Response id with the min/max value; None if fewer than 2 candidates
    or all values are identical (no meaningful distinction to award)."""
    items = list(candidates)
    if len(items) < 2:
        return None
    values = [v for _, v in items]
    if max(values) == min(values):
        return None
    return (min if pick_min else max)(items, key=lambda kv: kv[1])[0]


def compute_badges(responses: list[dict], scores: list[dict]) -> dict[int, list[str]]:
    """Map response_id -> badge keys for one run.

    responses: rows from db.responses_for_run (dicts).
    scores: rows from db.scores_for_run (dicts) — judge/deterministic only.
    """
    ok = [r for r in responses if not r["error"] and r["content"]]
    badges: dict[int, list[str]] = {r["id"]: [] for r in responses}

    def award(key: str, resp_id: Optional[int]) -> None:
        if resp_id is not None:
            badges.setdefault(resp_id, []).append(key)

    award("fastest", _extreme(
        ((r["id"], r["latency_s"]) for r in ok if r["latency_s"] is not None),
        pick_min=True))
    award("quickest_start", _extreme(
        ((r["id"], r["ttft_s"]) for r in ok if r["ttft_s"] is not None),
        pick_min=True))
    award("most_concise", _extreme(
        ((r["id"], r["completion_tokens"]) for r in ok
         if r["completion_tokens"] is not None),
        pick_min=True))
    award("most_detailed", _extreme(
        ((r["id"], r["completion_tokens"]) for r in ok
         if r["completion_tokens"] is not None),
        pick_min=False))
    award("lowest_cost", _extreme(
        ((r["id"], r["estimated_cost_usd"]) for r in ok
         if r["estimated_cost_usd"] is not None),
        pick_min=True))

    # judge quality: highest judge.overall_quality score
    judge = [(s["response_id"], s["score"]) for s in scores
             if s["evaluator"] == "judge.overall_quality"]
    award("best_quality", _extreme(judge, pick_min=False))

    # deterministic checks: highest mean deterministic score per response
    det: dict[int, list[float]] = {}
    for s in scores:
        if s["evaluator"].startswith("deterministic."):
            det.setdefault(s["response_id"], []).append(s["score"])
    award("best_checked", _extreme(
        ((rid, sum(v) / len(v)) for rid, v in det.items()), pick_min=False))

    # clean finish is non-comparative: every ok response that ended naturally
    for r in ok:
        if r["finish_reason"] == "stop":
            badges[r["id"]].append("clean_finish")

    return {rid: b for rid, b in badges.items() if b}
