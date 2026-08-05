"""Fit recommendation — which model suited this comparison, and why.

A transparent heuristic, not an oracle: per-archetype weights (from
server/archetypes.py) combine quality, speed, cost, and consistency
subscores computed from the run's real data. It names tradeoffs and
alternatives rather than declaring a universal winner, and always carries
a disclaimer. Pure functions — unit-tested with synthetic data.
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field

from .archetypes import BY_ID, ArchetypeWeights

DEFAULT_WEIGHTS = ArchetypeWeights(quality=0.40, speed=0.20, cost=0.20, consistency=0.20)

DISCLAIMER = (
    "This recommendation comes from a single comparison with heuristic scoring. "
    "It is a starting point, not a verdict — real-world performance depends on "
    "your prompts, your data, and your traffic. Validate with your own workload "
    "before committing to a model."
)

NEUTRAL = 5.0  # subscore when a dimension can't be measured


class ModelFit(BaseModel):
    model_id: str
    label: str
    fit_score: float                          # 0–10 weighted
    reasons: list[str] = Field(default_factory=list)
    caveats: list[str] = Field(default_factory=list)
    prefer_when: Optional[str] = None         # alternatives only


class RecommendationResult(BaseModel):
    archetype_id: Optional[str] = None
    archetype_name: Optional[str] = None
    best_fit: Optional[ModelFit] = None
    alternatives: list[ModelFit] = Field(default_factory=list)
    tradeoffs: list[str] = Field(default_factory=list)
    testing_checklist: list[str] = Field(default_factory=list)
    human_winner_model_id: Optional[str] = None
    insufficient_data: bool = False
    disclaimer: str = DISCLAIMER


def _norm_extremes(values: dict[int, float], resp_id: int, pick_min: bool) -> float:
    """0–10 where the best value scores 10 and the worst 0; NEUTRAL when
    there's nothing meaningful to compare."""
    if len(values) < 2 or resp_id not in values:
        return NEUTRAL
    lo, hi = min(values.values()), max(values.values())
    if hi == lo:
        return 8.0  # all identical: everyone is "fine"
    v = values[resp_id]
    frac = (v - lo) / (hi - lo)
    return (1 - frac) * 10 if pick_min else frac * 10


def _subscores(r: dict, scores: list[dict],
               latencies: dict[int, float], costs: dict[int, float],
               ttfts: dict[int, float]) -> tuple[dict[str, float], list[str], list[str]]:
    """(quality/speed/cost/consistency subscores, reasons, caveats) for one response."""
    rid = r["id"]
    reasons: list[str] = []
    caveats: list[str] = []

    judge = [s["score"] for s in scores
             if s["response_id"] == rid and s["evaluator"] == "judge.overall_quality"]
    det = [s["score"] for s in scores
           if s["response_id"] == rid and s["evaluator"].startswith("deterministic.")]
    if judge:
        quality = float(judge[0])
        reasons.append(f"the judge scored it {quality:.0f}/10 overall")
    elif det:
        quality = sum(det) / len(det)
        reasons.append(f"it averaged {quality:.1f}/10 on the deterministic checks")
    else:
        quality = NEUTRAL
        caveats.append("no judge or deterministic scores yet — quality is unmeasured")

    if rid in latencies and len(latencies) > 1 and latencies[rid] == min(latencies.values()):
        reasons.append(f"fastest here at {latencies[rid]:.2f}s")
    speed_parts = [_norm_extremes(latencies, rid, pick_min=True)]
    if rid in ttfts:
        speed_parts.append(_norm_extremes(ttfts, rid, pick_min=True))
    speed = sum(speed_parts) / len(speed_parts)

    if rid in costs:
        cost = _norm_extremes(costs, rid, pick_min=True)
        if len(costs) > 1 and costs[rid] == min(costs.values()):
            reasons.append(f"cheapest at ~${costs[rid]:.4f}")
    else:
        cost = NEUTRAL
        caveats.append("cost couldn't be estimated (pricing not configured)")

    fr = r["finish_reason"]
    if fr == "stop":
        consistency = 10.0
    elif fr == "length":
        consistency = 4.0
        caveats.append("hit the max-token limit — its answer was cut off")
    else:
        consistency = 7.0

    return ({"quality": quality, "speed": speed, "cost": cost,
             "consistency": consistency}, reasons, caveats)


def recommend(run: dict, responses: list[dict], scores: list[dict],
              ratings: list[dict],
              specs: dict[str, object]) -> RecommendationResult:
    """Build the recommendation for one run.

    run: db.get_run row. responses: db.responses_for_run rows.
    scores: db.scores_for_run rows. ratings: db.ratings_for_run rows.
    specs: model_id -> ModelSpec (labels for display).
    """
    archetype_id = run["archetype_id"]
    archetype = BY_ID.get(archetype_id) if archetype_id else None
    weights = archetype.weights if archetype else DEFAULT_WEIGHTS

    ok = [r for r in responses if not r["error"] and r["content"]]
    winner_resp = next((r["response_id"] for r in ratings if r["kind"] == "winner"), None)
    winner_model = next((r["model_id"] for r in responses if r["id"] == winner_resp), None)

    def label_of(mid: str) -> str:
        spec = specs.get(mid)
        return getattr(spec, "label", None) or mid.split("/")[-1]

    result = RecommendationResult(
        archetype_id=archetype_id,
        archetype_name=archetype.name if archetype else None,
        human_winner_model_id=winner_model,
    )
    if not ok:
        result.insufficient_data = True
        return result

    latencies = {r["id"]: r["latency_s"] for r in ok if r["latency_s"] is not None}
    costs = {r["id"]: r["estimated_cost_usd"] for r in ok
             if r["estimated_cost_usd"] is not None}
    ttfts = {r["id"]: r["ttft_s"] for r in ok if r["ttft_s"] is not None}

    fits: list[tuple[float, ModelFit]] = []
    subscore_map: dict[int, dict[str, float]] = {}
    for r in ok:
        subs, reasons, caveats = _subscores(r, scores, latencies, costs, ttfts)
        subscore_map[r["id"]] = subs
        fit = (weights.quality * subs["quality"] + weights.speed * subs["speed"]
               + weights.cost * subs["cost"] + weights.consistency * subs["consistency"])
        fits.append((fit, ModelFit(
            model_id=r["model_id"], label=label_of(r["model_id"]),
            fit_score=round(fit, 2), reasons=reasons, caveats=caveats,
        )))
    fits.sort(key=lambda kv: kv[0], reverse=True)

    result.best_fit = fits[0][1]
    if len(ok) < 2:
        result.best_fit.caveats.append("only one model answered — nothing to compare against")

    # alternatives, each with a plain-English "prefer when"
    for _, alt in fits[1:]:
        rid = next(r["id"] for r in ok if r["model_id"] == alt.model_id)
        subs = subscore_map[rid]
        if rid in latencies and latencies[rid] == min(latencies.values()):
            alt.prefer_when = "when speed matters most"
        if rid in costs and len(costs) > 1 and costs[rid] == min(costs.values()):
            alt.prefer_when = "when cost matters most"
        if alt.prefer_when is None and subs["quality"] >= 8:
            alt.prefer_when = "when quality matters most"
        result.alternatives.append(alt)

    # tradeoff statements grounded in measured extremes
    best_subs = subscore_map[[r["id"] for r in ok
                              if r["model_id"] == result.best_fit.model_id][0]]
    for alt in result.alternatives:
        rid = next(r["id"] for r in ok if r["model_id"] == alt.model_id)
        subs = subscore_map[rid]
        if subs["speed"] > best_subs["speed"] + 2 and rid in latencies:
            result.tradeoffs.append(
                f"{alt.label} answered faster ({latencies[rid]:.2f}s) — "
                f"you'd give up some fit for speed.")
        if rid in costs and subs["cost"] > best_subs["cost"] + 2:
            result.tradeoffs.append(
                f"{alt.label} was cheaper (~${costs[rid]:.4f}) — "
                f"the budget-conscious pick.")
        if subs["quality"] > best_subs["quality"] + 2:
            result.tradeoffs.append(
                f"{alt.label} measured higher on quality — "
                f"consider it if accuracy outweighs everything else.")

    result.testing_checklist = [
        "Rerun with several real prompts from your app — one sample proves little",
        "Test at your expected traffic size; latency and error rates shift under load",
        "If output feeds code, validate schema/format compliance on your own data",
        "Check the pricing page for current rates before budgeting",
        "Rerun close to launch — model catalogs and versions move fast",
    ]
    return result
