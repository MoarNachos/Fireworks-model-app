"""top_p and guided-flow run metadata: validation, plumbing, persistence."""

import os

import pytest

os.environ["MODEL_LAB_DB"] = "/tmp/model_lab_test_top_p.db"

from server import database as db                     # noqa: E402
from server.runner import RunManager                  # noqa: E402
from server.schemas import EvaluationRun, ModelResponse, RequestConfig  # noqa: E402
from server.schemas_api import CreateRunRequest       # noqa: E402


class RecordingClient:
    """Fake Fireworks client that captures the config it receives."""

    def __init__(self):
        self.received: list[RequestConfig] = []

    async def complete(self, model_id, messages, config, spec=None):
        self.received.append(config)
        return ModelResponse(model_id=model_id, content="ok", latency_s=0.01,
                             finish_reason="stop")


@pytest.fixture()
def fresh_db():
    if os.path.exists(os.environ["MODEL_LAB_DB"]):
        os.remove(os.environ["MODEL_LAB_DB"])
    db.init_db()
    yield
    if os.path.exists(os.environ["MODEL_LAB_DB"]):
        os.remove(os.environ["MODEL_LAB_DB"])


def _manager(client) -> RunManager:
    mgr = RunManager.__new__(RunManager)
    mgr._tasks = {}
    mgr._client = client
    mgr._specs = {}
    return mgr


def test_top_p_bounds():
    assert CreateRunRequest(prompt="x", model_ids=["a", "b"], top_p=0.0).top_p == 0.0
    assert CreateRunRequest(prompt="x", model_ids=["a", "b"], top_p=1.0).top_p == 1.0
    assert CreateRunRequest(prompt="x", model_ids=["a", "b"]).top_p is None
    with pytest.raises(Exception):
        CreateRunRequest(prompt="x", model_ids=["a", "b"], top_p=1.5)
    with pytest.raises(Exception):
        RequestConfig(top_p=-0.1)


@pytest.mark.asyncio
async def test_top_p_reaches_client_config(fresh_db):
    client = RecordingClient()
    mgr = _manager(client)
    req = CreateRunRequest(kind="compare", prompt="hi",
                           model_ids=["m/a", "m/b"], top_p=0.3, max_tokens=16)
    run_id = db.create_run(EvaluationRun(kind="compare", config={}),
                           prompt=req.prompt, responses_total=2)
    await mgr._execute(run_id, req)
    assert len(client.received) == 2
    assert all(c.top_p == 0.3 for c in client.received)


@pytest.mark.asyncio
async def test_top_p_defaults_to_none_not_sent(fresh_db):
    client = RecordingClient()
    mgr = _manager(client)
    req = CreateRunRequest(kind="compare", prompt="hi",
                           model_ids=["m/a", "m/b"], max_tokens=16)
    run_id = db.create_run(EvaluationRun(kind="compare", config={}),
                           prompt=req.prompt, responses_total=2)
    await mgr._execute(run_id, req)
    assert all(c.top_p is None for c in client.received)


def test_run_metadata_persists(fresh_db):
    run_id = db.create_run(
        EvaluationRun(kind="compare", config={}),
        prompt="p", archetype_id="coding-assistant",
        label="My first comparison", parent_run_id=None, responses_total=2)
    row = db.get_run(run_id)
    assert row["archetype_id"] == "coding-assistant"
    assert row["label"] == "My first comparison"
    assert row["parent_run_id"] is None


def test_parent_run_linkage(fresh_db):
    parent = db.create_run(EvaluationRun(kind="compare", config={}),
                           prompt="p", responses_total=2)
    child = db.create_run(EvaluationRun(kind="compare", config={}),
                          prompt="p", parent_run_id=parent, responses_total=1)
    assert db.get_run(child)["parent_run_id"] == parent
