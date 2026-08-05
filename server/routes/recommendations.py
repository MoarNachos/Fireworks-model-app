"""Fit recommendation for a completed run."""

from fastapi import APIRouter, HTTPException

from .. import database as db
from ..fireworks_client import load_model_specs
from ..recommender import RecommendationResult, recommend

router = APIRouter(prefix="/api/runs", tags=["recommendation"])


@router.get("/{run_id}/recommendation")
def run_recommendation(run_id: int) -> RecommendationResult:
    row = db.get_run(run_id)
    if row is None:
        raise HTTPException(404, "run not found")
    specs = {s.id: s for s in load_model_specs()}
    return recommend(
        row,
        db.responses_for_run(run_id),
        db.scores_for_run(run_id),
        db.ratings_for_run(run_id),
        specs,
    )
