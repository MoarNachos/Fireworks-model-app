"""What-changed reruns: linkage, param fallback/override, validation."""

import asyncio
import os

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

os.environ["MODEL_LAB_DB"] = "/tmp/model_lab_test_rerun.db"

from server.main import create_app                    # noqa: E402
from server.schemas import ModelResponse              # noqa: E402


class FakeClient:
    async def complete(self, model_id, messages, config, spec=None):
        return ModelResponse(model_id=model_id, content="rerun pong",
                             latency_s=0.05, finish_reason="stop")


@pytest_asyncio.fixture()
async def client():
    if os.path.exists(os.environ["MODEL_LAB_DB"]):
        os.remove(os.environ["MODEL_LAB_DB"])
    app = create_app()
    async with app.router.lifespan_context(app):
        app.state.runner._client = FakeClient()
        async with AsyncClient(transport=ASGITransport(app=app),
                               base_url="http://test") as c:
            yield c
    if os.path.exists(os.environ["MODEL_LAB_DB"]):
        os.remove(os.environ["MODEL_LAB_DB"])


async def _completed_run(client) -> int:
    r = await client.post("/api/runs", json={
        "kind": "compare", "prompt": "say pong",
        "model_ids": ["m/a", "m/b"], "temperature": 0.6, "max_tokens": 64,
    })
    run_id = r.json()["id"]
    await asyncio.sleep(0.3)
    return run_id


@pytest.mark.asyncio
async def test_single_model_compare_needs_parent():
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app),
                           base_url="http://test") as c:
        r = await c.post("/api/runs", json={
            "kind": "compare", "prompt": "x", "model_ids": ["only-one"],
        })
        assert r.status_code == 422


@pytest.mark.asyncio
async def test_rerun_links_and_overrides(client):
    parent_id = await _completed_run(client)

    r = await client.post(f"/api/runs/{parent_id}/rerun",
                          json={"model_id": "m/a", "temperature": 1.4})
    assert r.status_code == 202
    child = r.json()
    assert child["parent_run_id"] == parent_id
    assert child["config"]["temperature"] == 1.4
    assert child["config"]["max_tokens"] == 64       # fell back to parent

    await asyncio.sleep(0.3)
    detail = (await client.get(f"/api/runs/{child['id']}/detail")).json()
    assert detail["run"]["status"] == "completed"
    assert len(detail["responses"]) == 1
    assert detail["responses"][0]["response"]["model_id"] == "m/a"

    reruns = (await client.get(f"/api/runs/{parent_id}/reruns")).json()
    assert [x["id"] for x in reruns] == [child["id"]]


@pytest.mark.asyncio
async def test_rerun_rejects_foreign_model(client):
    parent_id = await _completed_run(client)
    r = await client.post(f"/api/runs/{parent_id}/rerun",
                          json={"model_id": "m/not-in-run"})
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_rerun_missing_parent_404(client):
    r = await client.post("/api/runs/99999/rerun", json={"model_id": "m/a"})
    assert r.status_code == 404
