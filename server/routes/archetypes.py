"""Application archetypes for the guided discovery flow (static data)."""

from fastapi import APIRouter

from ..archetypes import ARCHETYPES, Archetype

router = APIRouter(prefix="/api/archetypes", tags=["archetypes"])


@router.get("")
def list_archetypes() -> list[Archetype]:
    return ARCHETYPES
