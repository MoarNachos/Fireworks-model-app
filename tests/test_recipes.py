"""Recipe catalog: structure, archetype links, and the run endpoint."""

import os

import httpx
import pytest

os.environ["MODEL_LAB_DB"] = "/tmp/model_lab_test_recipes.db"

from server.archetypes import BY_ID                     # noqa: E402
from server.main import create_app                      # noqa: E402
from server.recipes import load_recipes                 # noqa: E402
from server.runner import RunManager                    # noqa: E402
from server.schemas import ModelResponse                # noqa: E402


class FakeClient:
    async def complete(self, model_id, messages, config, spec=None):
        return ModelResponse(model_id=model_id, content='{"ok": true}',
                             latency_s=0.05, finish_reason="stop")


@pytest.fixture()
def fresh_db():
    if os.path.exists(os.environ["MODEL_LAB_DB"]):
        os.remove(os.environ["MODEL_LAB_DB"])
    yield
    if os.path.exists(os.environ["MODEL_LAB_DB"]):
        os.remove(os.environ["MODEL_LAB_DB"])


def test_six_recipes_present_and_complete():
    recipes = load_recipes()
    assert len(recipes) == 6
    ids = {r.id for r in recipes}
    assert len(ids) == 6
    for r in recipes:
        assert r.archetype_id in BY_ID, f"{r.id} links to unknown archetype"
        assert r.example_prompt and r.system_instruction and r.why_useful
        assert r.qualities_evaluated and r.suggested_model_categories
        assert r.test_case.name.startswith("recipe:")


def test_json_extraction_recipe_has_schema():
    recipe = next(r for r in load_recipes() if r.id == "strict-json-extraction")
    assert recipe.test_case.json_schema is not None
    assert "total_usd" in recipe.test_case.json_schema["required"]


def test_recipe_to_test_case_round_trip():
    recipe = next(r for r in load_recipes() if r.id == "fast-customer-support-reply")
    tc = recipe.to_test_case()
    assert tc.user_prompt == recipe.example_prompt
    assert tc.system_prompt == recipe.system_instruction
    assert "A-48213" in tc.required_phrases


@pytest.mark.asyncio
async def test_recipes_endpoints(fresh_db):
    app = create_app()
    async with app.router.lifespan_context(app):
        app.state.runner._client = FakeClient()
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://t") as c:
            r = await c.get("/api/recipes")
            assert r.status_code == 200 and len(r.json()) == 6

            r = await c.post("/api/recipes/strict-json-extraction/run",
                             json={"model_ids": ["m/a", "m/b"]})
            assert r.status_code == 202
            status = r.json()
            assert status["label"] == "Strict JSON Extraction"
            assert status["archetype_id"] == "structured-extraction"

            import asyncio
            await asyncio.sleep(0.4)
            r = await c.get(f"/api/runs/{status['id']}")
            assert r.json()["status"] == "completed"

            # test case was seeded and deterministic checks ran
            detail = (await c.get(f"/api/runs/{status['id']}/detail")).json()
            evaluators = {s["evaluator"] for resp in detail["responses"]
                          for s in resp["scores"]}
            assert "deterministic.json_validity" in evaluators

            r = await c.post("/api/recipes/no-such-recipe/run",
                             json={"model_ids": ["m/a"]})
            assert r.status_code == 404


@pytest.mark.asyncio
async def test_recipe_rerun_is_idempotent(fresh_db):
    """Seeding the same recipe twice updates one test case, not duplicates."""
    app = create_app()
    async with app.router.lifespan_context(app):
        app.state.runner._client = FakeClient()
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://t") as c:
            for _ in range(2):
                r = await c.post("/api/recipes/long-document-summary/run",
                                 json={"model_ids": ["m/a"]})
                assert r.status_code == 202
            cases = (await c.get("/api/test-cases")).json()
            named = [t for t in cases
                     if t["name"] == "recipe:long-document-summary"]
            assert len(named) == 1
