"""Curated application recipes — runnable demo scenarios (recipes.json).

Each recipe maps to a seeded test case so deterministic checks and the
judge work out of the box. Recipes are example content; the results they
produce are always real Fireworks responses.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field

from .schemas import TestCase

_RECIPES_JSON = Path(__file__).resolve().parent / "recipes.json"


class RecipeTestCase(BaseModel):
    name: str
    category: str = "general"
    min_response_chars: Optional[int] = None
    max_response_chars: Optional[int] = None
    required_phrases: list[str] = Field(default_factory=list)
    forbidden_phrases: list[str] = Field(default_factory=list)
    json_schema: Optional[dict] = None
    rubric: Optional[str] = None


class Recipe(BaseModel):
    id: str
    name: str
    icon: str
    archetype_id: str
    description: str
    example_prompt: str
    system_instruction: str
    recommended_params: dict = Field(default_factory=dict)
    qualities_evaluated: list[str] = Field(default_factory=list)
    suggested_model_categories: list[str] = Field(default_factory=list)
    why_useful: str
    test_case: RecipeTestCase

    def to_test_case(self) -> TestCase:
        tc = self.test_case
        return TestCase(
            name=tc.name,
            category=tc.category,
            user_prompt=self.example_prompt,
            system_prompt=self.system_instruction,
            required_phrases=tc.required_phrases,
            forbidden_phrases=tc.forbidden_phrases,
            json_schema=tc.json_schema,
            rubric=tc.rubric,
            min_response_chars=tc.min_response_chars,
            max_response_chars=tc.max_response_chars,
        )


def load_recipes(path: str | Path = _RECIPES_JSON) -> list[Recipe]:
    data = json.loads(Path(path).read_text())
    return [Recipe.model_validate(r) for r in data["recipes"]]


def recipe_by_id(recipe_id: str, path: str | Path = _RECIPES_JSON) -> Optional[Recipe]:
    return next((r for r in load_recipes(path) if r.id == recipe_id), None)
