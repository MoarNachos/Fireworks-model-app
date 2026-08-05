"""Recipes: browse curated scenarios and run them against selected models."""

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from .. import database as db
from ..recipes import Recipe, load_recipes, recipe_by_id
from ..schemas import EvaluationRun
from ..schemas_api import CreateRunRequest, RunStatus
from .runs import _run_status

router = APIRouter(prefix="/api/recipes", tags=["recipes"])


class RecipeRunRequest(BaseModel):
    model_ids: list[str] = Field(min_length=1, max_length=4)
    judge_model_id: str | None = None


@router.get("")
def list_recipes() -> list[Recipe]:
    return load_recipes()


@router.post("/{recipe_id}/run", status_code=202)
async def run_recipe(recipe_id: str, req: RecipeRunRequest,
                     request: Request) -> RunStatus:
    recipe = recipe_by_id(recipe_id)
    if recipe is None:
        raise HTTPException(404, "recipe not found")

    # seed the recipe's test case (upsert by name keeps this idempotent)
    existing = next((t for t in db.list_test_cases()
                     if t.name == recipe.test_case.name), None)
    tc = recipe.to_test_case()
    if existing:
        tc.id = existing.id
    tc_id = db.upsert_test_case(tc)

    params = recipe.recommended_params
    run_req = CreateRunRequest(
        kind="evalset",
        model_ids=req.model_ids,
        test_case_ids=[tc_id],
        temperature=params.get("temperature", 0.6),
        top_p=params.get("top_p"),
        max_tokens=params.get("max_tokens", 8192),
        judge_model_id=req.judge_model_id,
        archetype_id=recipe.archetype_id,
        label=recipe.name,
    )
    run = EvaluationRun(kind="evalset", config={
        "models": run_req.model_ids,
        "test_case_ids": [tc_id],
        "judge_model_id": run_req.judge_model_id,
        "temperature": run_req.temperature,
        "top_p": run_req.top_p,
        "max_tokens": run_req.max_tokens,
        "recipe_id": recipe.id,
    })
    run_id = db.create_run(run, archetype_id=recipe.archetype_id,
                           label=recipe.name,
                           responses_total=len(req.model_ids))
    request.app.state.runner.start_run(run_id, run_req)
    return _run_status(db.get_run(run_id))
