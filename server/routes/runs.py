"""Run lifecycle: create (202 + background execution), poll status,
inspect detail, browse history."""

from __future__ import annotations

import json
from typing import Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from .. import database as db
from ..profiles import compute_badges
from ..schemas import AutomaticScore, EvaluationRun, HumanRating, ModelResponse
from ..schemas_api import (CreateRunRequest, ResponseDetail, RunDetail,
                           RunStatus)

router = APIRouter(prefix="/api/runs", tags=["runs"])


def _run_status(row: dict, winner_model_id: Optional[str] = None) -> RunStatus:
    try:
        config = json.loads(row["config"])
    except (json.JSONDecodeError, TypeError):
        config = {}
    return RunStatus(
        id=row["id"], status=row["status"], kind=row["kind"],
        created_at=row["created_at"], completed_at=row["completed_at"],
        model_ids=config.get("models", []),
        prompt=row["prompt"] or "", system_prompt=row["system_prompt"],
        archetype_id=row["archetype_id"], label=row["label"],
        parent_run_id=row["parent_run_id"], config=config,
        winner_model_id=winner_model_id,
        responses_completed=row["responses_completed"],
        responses_total=row["responses_total"], error=row["error"],
    )


def _response_from_row(row: dict) -> ModelResponse:
    row = dict(row)
    row["fireworks_headers"] = json.loads(row["fireworks_headers"] or "{}")
    return ModelResponse.model_validate(row)


@router.post("", status_code=202)
async def create_run(req: CreateRunRequest, request: Request) -> RunStatus:
    total = len(req.model_ids) * (len(req.test_case_ids) if req.kind == "evalset" else 1)
    if req.kind == "evalset":
        missing = [i for i in req.test_case_ids if db.get_test_case(i) is None]
        if missing:
            raise HTTPException(404, f"test cases not found: {missing}")
    run = EvaluationRun(kind=req.kind, config={
        "models": req.model_ids,
        "test_case_ids": req.test_case_ids,
        "judge_model_id": req.judge_model_id,
        "temperature": req.temperature,
        "top_p": req.top_p,
        "max_tokens": req.max_tokens,
    })
    run_id = db.create_run(run, prompt=req.prompt,
                           system_prompt=req.system_prompt,
                           archetype_id=req.archetype_id,
                           label=req.label,
                           parent_run_id=req.parent_run_id,
                           responses_total=total)
    request.app.state.runner.start_run(run_id, req)
    return _run_status(db.get_run(run_id))


@router.get("")
def list_runs(limit: int = 50, offset: int = 0) -> list[RunStatus]:
    rows = db.list_runs(limit, offset)
    winners = db.winners_for_runs([r["id"] for r in rows])
    return [_run_status(r, winners.get(r["id"])) for r in rows]


class RerunRequest(BaseModel):
    """What-changed: rerun one model from a run with overridden settings.
    Fields left None fall back to the parent run's original configuration."""
    model_id: str
    temperature: Optional[float] = Field(default=None, ge=0.0, le=2.0)
    top_p: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    max_tokens: Optional[int] = Field(default=None, ge=1)
    system_prompt: Optional[str] = None


@router.post("/{run_id}/rerun", status_code=202)
async def rerun_model(run_id: int, req: RerunRequest, request: Request) -> RunStatus:
    parent = db.get_run(run_id)
    if parent is None:
        raise HTTPException(404, "run not found")
    try:
        parent_config = json.loads(parent["config"])
    except (json.JSONDecodeError, TypeError):
        parent_config = {}
    if req.model_id not in parent_config.get("models", []):
        raise HTTPException(400, "model was not part of this run")

    run_req = CreateRunRequest(
        kind="compare",
        prompt=parent["prompt"] or "",
        system_prompt=(req.system_prompt
                       if req.system_prompt is not None
                       else parent["system_prompt"]),
        model_ids=[req.model_id],
        temperature=req.temperature
                    if req.temperature is not None
                    else parent_config.get("temperature", 0.6),
        top_p=req.top_p if req.top_p is not None else parent_config.get("top_p"),
        max_tokens=req.max_tokens
                   if req.max_tokens is not None
                   else parent_config.get("max_tokens", 8192),
        archetype_id=parent["archetype_id"],
        label=f"What changed · {(parent['label'] or f'run {run_id}')}",
        parent_run_id=run_id,
    )
    run = EvaluationRun(kind="compare", config={
        "models": [req.model_id],
        "temperature": run_req.temperature,
        "top_p": run_req.top_p,
        "max_tokens": run_req.max_tokens,
        "parent_run_id": run_id,
    })
    new_id = db.create_run(run, prompt=run_req.prompt,
                           system_prompt=run_req.system_prompt,
                           archetype_id=run_req.archetype_id,
                           label=run_req.label,
                           parent_run_id=run_id,
                           responses_total=1)
    request.app.state.runner.start_run(new_id, run_req)
    return _run_status(db.get_run(new_id))


@router.get("/{run_id}/reruns")
def list_reruns(run_id: int) -> list[RunStatus]:
    if db.get_run(run_id) is None:
        raise HTTPException(404, "run not found")
    return [_run_status(r) for r in db.list_child_runs(run_id)]


@router.get("/{run_id}")
def get_run(run_id: int) -> RunStatus:
    row = db.get_run(run_id)
    if row is None:
        raise HTTPException(404, "run not found")
    return _run_status(row)


@router.get("/{run_id}/detail")
def run_detail(run_id: int) -> RunDetail:
    row = db.get_run(run_id)
    if row is None:
        raise HTTPException(404, "run not found")
    scores = db.scores_for_run(run_id)
    ratings = db.ratings_for_run(run_id)
    scores_by_resp: dict[int, list[AutomaticScore]] = {}
    for s in scores:
        scores_by_resp.setdefault(s["response_id"], []).append(
            AutomaticScore.model_validate(s))
    ratings_by_resp: dict[int, list[HumanRating]] = {}
    for r in ratings:
        ratings_by_resp.setdefault(r["response_id"], []).append(
            HumanRating.model_validate(r))
    details = [
        ResponseDetail(
            response=_response_from_row(resp),
            scores=scores_by_resp.get(resp["id"], []),
            ratings=ratings_by_resp.get(resp["id"], []),
        )
        for resp in db.responses_for_run(run_id)
    ]
    badges = compute_badges(db.responses_for_run(run_id), scores)
    return RunDetail(run=_run_status(row), responses=details,
                     badges={str(k): v for k, v in badges.items()})
