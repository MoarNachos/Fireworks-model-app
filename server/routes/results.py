"""Results: per-model aggregates, trend time series, CSV/JSONL export."""

from __future__ import annotations

import csv
import io
import json
import statistics
from typing import Optional

from fastapi import APIRouter, HTTPException, Response

from .. import database as db
from ..schemas_api import AggregateResults, ModelAggregate, TrendPoint

router = APIRouter(prefix="/api/results", tags=["results"])

TREND_METRICS = {
    "mean_latency_s": ("SELECT date(created_at) d, model_id, avg(latency_s) v "
                       "FROM responses WHERE error IS NULL AND latency_s IS NOT NULL"),
    "cost_usd": ("SELECT date(created_at) d, model_id, sum(estimated_cost_usd) v "
                 "FROM responses WHERE estimated_cost_usd IS NOT NULL"),
    "error_rate": ("SELECT date(created_at) d, model_id, avg(error IS NOT NULL) v "
                   "FROM responses WHERE 1=1"),
    "det_score": ("SELECT date(r.created_at) d, r.model_id AS model_id, avg(s.score) v "
                  "FROM scores s JOIN responses r ON r.id = s.response_id "
                  "WHERE s.evaluator LIKE 'deterministic.%'"),
    "judge_score": ("SELECT date(r.created_at) d, r.model_id AS model_id, avg(s.score) v "
                    "FROM scores s JOIN responses r ON r.id = s.response_id "
                    "WHERE s.evaluator = 'judge.overall_quality'"),
}


def _split(csv_param: Optional[str]) -> Optional[list[str]]:
    return [p for p in csv_param.split(",") if p] if csv_param else None


def aggregate_rows(rows: list[dict], scores: list[dict],
                   ratings: list[dict]) -> list[ModelAggregate]:
    det: dict[int, list[float]] = {}
    judge: dict[int, list[float]] = {}
    for s in scores:
        if s["evaluator"].startswith("deterministic."):
            det.setdefault(s["response_id"], []).append(s["score"])
        elif s["evaluator"] == "judge.overall_quality":
            judge.setdefault(s["response_id"], []).append(s["score"])

    winners = {r["response_id"] for r in ratings if r["kind"] == "winner"}
    decided_runs = {r["run_id"] for r in ratings if r["kind"] == "winner"}

    by_model: dict[str, dict] = {}
    for row in rows:
        m = by_model.setdefault(row["model_id"], {
            "n": 0, "errors": 0, "lat": [], "ttft": [], "pt": [], "ct": [],
            "cost": [], "det": [], "judge": [], "wins": 0, "decided": 0,
        })
        m["n"] += 1
        if row["error"]:
            m["errors"] += 1
            continue
        if row["latency_s"] is not None:
            m["lat"].append(row["latency_s"])
        if row["ttft_s"] is not None:
            m["ttft"].append(row["ttft_s"])
        if row["prompt_tokens"] is not None:
            m["pt"].append(row["prompt_tokens"])
        if row["completion_tokens"] is not None:
            m["ct"].append(row["completion_tokens"])
        if row["estimated_cost_usd"] is not None:
            m["cost"].append(row["estimated_cost_usd"])
        if row["id"] in det:
            m["det"].append(statistics.mean(det[row["id"]]))
        if row["id"] in judge:
            m["judge"].append(statistics.mean(judge[row["id"]]))
        if row["id"] in winners:
            m["wins"] += 1
        if row["run_id"] in decided_runs:
            m["decided"] += 1

    def avg(xs):
        return round(statistics.mean(xs), 3) if xs else None

    return [
        ModelAggregate(
            model_id=model_id,
            responses=m["n"],
            error_rate=round(m["errors"] / m["n"], 3) if m["n"] else None,
            mean_latency_s=avg(m["lat"]),
            median_latency_s=round(statistics.median(m["lat"]), 3) if m["lat"] else None,
            mean_ttft_s=avg(m["ttft"]),
            avg_prompt_tok=avg(m["pt"]),
            avg_completion_tok=avg(m["ct"]),
            total_cost_usd=round(sum(m["cost"]), 5) if m["cost"] else None,
            det_score_0_10=avg(m["det"]),
            judge_score_0_10=avg(m["judge"]),
            human_win_rate=round(m["wins"] / m["decided"], 3) if m["decided"] else None,
        )
        for model_id, m in sorted(by_model.items())
    ]


def _filtered(categories, model_ids, date_from, date_to):
    rows = db.fetch_results(_split(categories), _split(model_ids), date_from, date_to)
    ids = [r["id"] for r in rows]
    scores = db.fetch_scores(ids)
    ratings = db.fetch_ratings(list({r["run_id"] for r in rows})) if rows else []
    return rows, scores, ratings


def _flat_rows(rows, scores, ratings) -> list[dict]:
    det_map: dict[int, list[float]] = {}
    judge_map: dict[int, float] = {}
    for s in scores:
        if s["evaluator"].startswith("deterministic."):
            det_map.setdefault(s["response_id"], []).append(s["score"])
        elif s["evaluator"] == "judge.overall_quality":
            judge_map[s["response_id"]] = s["score"]
    winners = {r["response_id"] for r in ratings if r["kind"] == "winner"}
    thumbs = {r["response_id"]: r["kind"] for r in ratings
              if r["kind"].startswith("thumbs")}
    return [{
        "id": r["id"], "run_id": r["run_id"], "test_case": r["test_case_name"],
        "category": r["category"], "model_id": r["model_id"],
        "ok": not bool(r["error"]), "error": r["error"],
        "latency_s": r["latency_s"], "ttft_s": r["ttft_s"],
        "prompt_tokens": r["prompt_tokens"], "completion_tokens": r["completion_tokens"],
        "total_tokens": r["total_tokens"], "finish_reason": r["finish_reason"],
        "retry_count": r["retry_count"], "estimated_cost_usd": r["estimated_cost_usd"],
        "det_score_0_10": round(statistics.mean(det_map[r["id"]]), 2) if r["id"] in det_map else None,
        "judge_overall_0_10": judge_map.get(r["id"]),
        "winner": r["id"] in winners, "thumb": thumbs.get(r["id"]),
        "content": r["content"], "created_at": r["created_at"],
    } for r in rows]


@router.get("/aggregate")
def aggregate(categories: Optional[str] = None, model_ids: Optional[str] = None,
              date_from: Optional[str] = None,
              date_to: Optional[str] = None) -> AggregateResults:
    rows, scores, ratings = _filtered(categories, model_ids, date_from, date_to)
    return AggregateResults(
        models=aggregate_rows(rows, scores, ratings),
        total_runs=len({r["run_id"] for r in rows}),
        total_responses=len(rows),
    )


@router.get("/trends")
def trends(metric: str = "mean_latency_s",
           model_ids: Optional[str] = None) -> list[TrendPoint]:
    if metric not in TREND_METRICS:
        raise HTTPException(400, f"metric must be one of {sorted(TREND_METRICS)}")
    sql = TREND_METRICS[metric]
    params: list = []
    models = _split(model_ids)
    if models:
        col = "r.model_id" if "JOIN responses r" in sql else "model_id"
        sql += f" AND {col} IN ({','.join('?' * len(models))})"
        params += models
    sql += " GROUP BY d, model_id ORDER BY d"
    rows = db.fetch_trend_rows(sql, params)
    return [TrendPoint(date=r["d"], model_id=r["model_id"],
                       value=round(r["v"], 4)) for r in rows]


@router.get("/export/csv")
def export_csv(categories: Optional[str] = None, model_ids: Optional[str] = None,
               date_from: Optional[str] = None, date_to: Optional[str] = None):
    rows, scores, ratings = _filtered(categories, model_ids, date_from, date_to)
    flat = _flat_rows(rows, scores, ratings)
    buf = io.StringIO()
    if flat:
        writer = csv.DictWriter(buf, fieldnames=list(flat[0].keys()))
        writer.writeheader()
        writer.writerows(flat)
    return Response(buf.getvalue(), media_type="text/csv", headers={
        "Content-Disposition": "attachment; filename=model_lab_results.csv"})


@router.get("/export/jsonl")
def export_jsonl(categories: Optional[str] = None, model_ids: Optional[str] = None,
                 date_from: Optional[str] = None, date_to: Optional[str] = None):
    rows, scores, ratings = _filtered(categories, model_ids, date_from, date_to)
    flat = _flat_rows(rows, scores, ratings)
    body = "\n".join(json.dumps(f, default=str) for f in flat)
    return Response(body, media_type="application/x-ndjson", headers={
        "Content-Disposition": "attachment; filename=model_lab_results.jsonl"})


@router.get("/categories")
def categories() -> list[str]:
    return db.distinct_categories()
