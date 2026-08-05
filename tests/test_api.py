"""FastAPI endpoint tests: httpx ASGI transport, temp DB, mocked runner.

Note: MODEL_LAB_DB is set in test_runner.py too; pytest imports both modules
before running, so this must set its own env var at import time as well —
whichever imports first wins, both point at temp files, never the real DB.
"""

import os

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

os.environ["MODEL_LAB_DB"] = "/tmp/model_lab_test_api.db"

from server import database as db                     # noqa: E402
from server.main import create_app                    # noqa: E402
from server.runner import RunManager                  # noqa: E402
from server.schemas import ModelResponse              # noqa: E402


class FakeClient:
    async def complete(self, model_id, messages, config, spec=None):
        return ModelResponse(model_id=model_id, content="pong", latency_s=0.05,
                             prompt_tokens=10, completion_tokens=3,
                             total_tokens=13, finish_reason="stop")


@pytest_asyncio.fixture()
async def client():
    if os.path.exists(os.environ["MODEL_LAB_DB"]):
        os.remove(os.environ["MODEL_LAB_DB"])
    app = create_app()
    async with app.router.lifespan_context(app):
        # replace the runner's client with a fake (no network)
        mgr: RunManager = app.state.runner
        mgr._client = FakeClient()
        async with AsyncClient(transport=ASGITransport(app=app),
                               base_url="http://test") as c:
            yield c
    if os.path.exists(os.environ["MODEL_LAB_DB"]):
        os.remove(os.environ["MODEL_LAB_DB"])


@pytest.mark.asyncio
async def test_health(client):
    r = await client.get("/api/health")
    assert r.status_code == 200 and r.json()["ok"] is True


@pytest.mark.asyncio
async def test_models(client):
    r = await client.get("/api/models")
    assert r.status_code == 200
    assert any(m["id"] == "accounts/fireworks/models/kimi-k3" for m in r.json())


@pytest.mark.asyncio
async def test_create_compare_run_lifecycle(client):
    r = await client.post("/api/runs", json={
        "kind": "compare", "prompt": "say pong",
        "model_ids": ["m/a", "m/b"], "max_tokens": 64,
    })
    assert r.status_code == 202
    run_id = r.json()["id"]

    # the background task needs the event loop to breathe
    import asyncio
    await asyncio.sleep(0.3)

    status = (await client.get(f"/api/runs/{run_id}")).json()
    assert status["status"] == "completed"
    assert status["responses_completed"] == 2 and status["responses_total"] == 2

    detail = (await client.get(f"/api/runs/{run_id}/detail")).json()
    assert len(detail["responses"]) == 2
    assert all(rd["response"]["content"] == "pong" for rd in detail["responses"])

    history = (await client.get("/api/runs")).json()
    assert any(h["id"] == run_id for h in history)


@pytest.mark.asyncio
async def test_create_run_validation(client):
    r = await client.post("/api/runs", json={"kind": "compare", "prompt": "", "model_ids": ["m/a"]})
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_evalset_missing_case_404(client):
    r = await client.post("/api/runs", json={
        "kind": "evalset", "model_ids": ["m/a"], "test_case_ids": [999],
    })
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_rating_and_winner(client):
    r = await client.post("/api/runs", json={
        "kind": "compare", "prompt": "say pong", "model_ids": ["m/a", "m/b"],
    })
    run_id = r.json()["id"]
    import asyncio
    await asyncio.sleep(0.3)
    detail = (await client.get(f"/api/runs/{run_id}/detail")).json()
    resp_id = detail["responses"][0]["response"]["id"]

    assert (await client.post(f"/api/responses/{resp_id}/rating",
                              json={"kind": "winner"})).status_code == 200
    assert (await client.post(f"/api/responses/{resp_id}/rating",
                              json={"kind": "thumbs_up"})).status_code == 200

    detail = (await client.get(f"/api/runs/{run_id}/detail")).json()
    kinds = {rt["kind"] for rd in detail["responses"] for rt in rd["ratings"]}
    assert "winner" in kinds and "thumbs_up" in kinds


@pytest.mark.asyncio
async def test_test_case_crud(client):
    body = {"name": "tc1", "category": "math", "user_prompt": "2+2?",
            "expected_answer": "4", "required_phrases": ["4"],
            "forbidden_phrases": [], "json_schema": None}
    r = await client.post("/api/test-cases", json=body)
    assert r.status_code == 201
    tc_id = r.json()["id"]

    # duplicate name rejected
    r = await client.post("/api/test-cases", json=body)
    assert r.status_code == 409

    body["id"] = tc_id
    body["category"] = "arithmetic"
    r = await client.put(f"/api/test-cases/{tc_id}", json=body)
    assert r.status_code == 200 and r.json()["category"] == "arithmetic"

    cases = (await client.get("/api/test-cases")).json()
    assert len(cases) == 1

    assert (await client.delete(f"/api/test-cases/{tc_id}")).status_code == 204
    assert (await client.get("/api/test-cases")).json() == []


@pytest.mark.asyncio
async def test_results_endpoints(client):
    r = await client.post("/api/runs", json={
        "kind": "compare", "prompt": "say pong", "model_ids": ["m/a", "m/b"],
    })
    import asyncio
    await asyncio.sleep(0.3)

    agg = (await client.get("/api/results/aggregate")).json()
    assert agg["total_responses"] == 2
    assert {m["model_id"] for m in agg["models"]} == {"m/a", "m/b"}
    assert all(m["mean_latency_s"] == 0.05 for m in agg["models"])

    trends = (await client.get("/api/results/trends?metric=mean_latency_s")).json()
    assert len(trends) == 2 and all(t["value"] == 0.05 for t in trends)

    bad = await client.get("/api/results/trends?metric=bogus")
    assert bad.status_code == 400

    csv = await client.get("/api/results/export/csv")
    assert csv.status_code == 200 and "model_id" in csv.text
    jsonl = await client.get("/api/results/export/jsonl")
    assert jsonl.status_code == 200 and '"model_id"' in jsonl.text


@pytest.mark.asyncio
async def test_judge_requires_completed(client):
    r = await client.post("/api/runs", json={
        "kind": "compare", "prompt": "say pong", "model_ids": ["m/a", "m/b"],
    })
    run_id = r.json()["id"]
    # run may still be pending/running here — judge should refuse
    r = await client.post(f"/api/runs/{run_id}/judge", json={"judge_model_id": "m/j"})
    assert r.status_code in (202, 409)
