"""GET /api/models — model list + price table from models.json."""

from fastapi import APIRouter

from ..fireworks_client import load_model_specs
from ..schemas import ModelSpec

router = APIRouter(prefix="/api/models", tags=["models"])


@router.get("")
def list_models() -> list[ModelSpec]:
    return load_model_specs()
