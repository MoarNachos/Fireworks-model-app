"""Trigger the LLM judge on a completed run (background task, 202)."""

from fastapi import APIRouter, HTTPException, Request

from .. import database as db
from ..schemas_api import JudgeTriggerRequest

router = APIRouter(prefix="/api/runs", tags=["judge"])


@router.post("/{run_id}/judge", status_code=202)
async def trigger_judge(run_id: int, req: JudgeTriggerRequest,
                        request: Request) -> dict:
    row = db.get_run(run_id)
    if row is None:
        raise HTTPException(404, "run not found")
    if row["status"] != "completed":
        raise HTTPException(409, f"run is {row['status']}, judge requires completed")
    request.app.state.runner.start_judge(run_id, req.judge_model_id)
    return {"ok": True, "judge_model_id": req.judge_model_id}
