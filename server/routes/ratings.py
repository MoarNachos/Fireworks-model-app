"""Human feedback: thumbs, notes, winner selection."""

from fastapi import APIRouter, HTTPException

from .. import database as db
from ..schemas_api import RatingRequest

router = APIRouter(prefix="/api/responses", tags=["ratings"])


@router.post("/{response_id}/rating")
def rate_response(response_id: int, req: RatingRequest) -> dict:
    row = db.get_response(response_id)
    if row is None:
        raise HTTPException(404, "response not found")
    run_id = row["run_id"]
    if req.kind == "winner":
        db.save_winner(run_id, response_id)
    elif req.kind == "note":
        db.save_note(response_id, run_id, req.notes)
    else:
        db.save_thumb(response_id, run_id, req.kind)
    return {"ok": True}
