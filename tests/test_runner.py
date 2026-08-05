"""RunManager tests with a mocked FireworksClient — no network, temp DB."""

import os

import pytest

# point the DB at a temp file BEFORE importing server modules
os.environ["MODEL_LAB_DB"] = "/tmp/model_lab_test_runner.db"

from server import database as db                     # noqa: E402
from server.runner import RunManager                  # noqa: E402
from server.schemas import EvaluationRun, ModelResponse, TestCase  # noqa: E402
from server.schemas_api import CreateRunRequest       # noqa: E402


class FakeClient:
    def __init__(self, fail_on: str | None = None):
        self.fail_on = fail_on

    async def complete(self, model_id, messages, config, spec=None):
        if self.fail_on and self.fail_on in model_id:
            return ModelResponse(model_id=model_id, error="boom", latency_s=0.01)
        return ModelResponse(
            model_id=model_id,
            content="pong",
            latency_s=0.05,
            prompt_tokens=10,
            completion_tokens=3,
            total_tokens=13,
            finish_reason="stop",
        )


@pytest.fixture()
def fresh_db():
    if os.path.exists(os.environ["MODEL_LAB_DB"]):
        os.remove(os.environ["MODEL_LAB_DB"])
    db.init_db()
    yield
    if os.path.exists(os.environ["MODEL_LAB_DB"]):
        os.remove(os.environ["MODEL_LAB_DB"])


def _make_manager(fake: FakeClient) -> RunManager:
    mgr = RunManager.__new__(RunManager)
    mgr._tasks = {}
    mgr._client = fake
    mgr._specs = {}
    return mgr


@pytest.mark.asyncio
async def test_compare_run_completes(fresh_db):
    mgr = _make_manager(FakeClient())
    req = CreateRunRequest(kind="compare", prompt="say pong",
                           model_ids=["m/a", "m/b"], max_tokens=64)
    run_id = db.create_run(EvaluationRun(kind="compare", config={}),
                           prompt=req.prompt, responses_total=2)
    await mgr._execute(run_id, req)

    run = db.get_run(run_id)
    assert run["status"] == "completed"
    assert run["responses_completed"] == 2 and run["responses_total"] == 2
    rows = db.responses_for_run(run_id)
    assert len(rows) == 2 and all(r["content"] == "pong" for r in rows)


@pytest.mark.asyncio
async def test_per_model_error_does_not_fail_run(fresh_db):
    mgr = _make_manager(FakeClient(fail_on="m/b"))
    req = CreateRunRequest(kind="compare", prompt="say pong",
                           model_ids=["m/a", "m/b"], max_tokens=64)
    run_id = db.create_run(EvaluationRun(kind="compare", config={}),
                           prompt=req.prompt, responses_total=2)
    await mgr._execute(run_id, req)

    run = db.get_run(run_id)
    assert run["status"] == "completed"          # run survives
    rows = db.responses_for_run(run_id)
    errors = [r for r in rows if r["error"]]
    assert len(errors) == 1 and errors[0]["model_id"] == "m/b"


@pytest.mark.asyncio
async def test_evalset_scores_deterministic(fresh_db):
    tc_id = db.upsert_test_case(TestCase(
        name="pong-check", user_prompt="say pong",
        expected_answer="pong", required_phrases=["pong"]))
    mgr = _make_manager(FakeClient())
    req = CreateRunRequest(kind="evalset", model_ids=["m/a"],
                           test_case_ids=[tc_id], max_tokens=64)
    run_id = db.create_run(EvaluationRun(kind="evalset", config={}),
                           responses_total=1)
    await mgr._execute(run_id, req)

    resp = db.responses_for_run(run_id)[0]
    scores = db.fetch_scores([resp["id"]])
    names = {s["evaluator"] for s in scores}
    assert "deterministic.exact_match" in names
    assert "deterministic.required_phrase_coverage" in names
    assert all(s["score"] == 10.0 for s in scores)


@pytest.mark.asyncio
async def test_orphaned_runs_marked_failed(fresh_db):
    run_id = db.create_run(EvaluationRun(kind="compare", config={}),
                           prompt="x", responses_total=1)
    db.update_run_status(run_id, "running")
    assert db.mark_orphaned_runs_failed() == 1
    assert db.get_run(run_id)["status"] == "failed"


@pytest.mark.asyncio
async def test_rejudge_replaces_scores(fresh_db, monkeypatch):
    """Judging a run twice must not stack duplicate verdicts (a second pass
    replaces the first) — otherwise averages blend two gradings."""
    from server import runner as runner_mod
    from server.schemas import JudgeVerdict

    mgr = _make_manager(FakeClient())
    req = CreateRunRequest(kind="compare", prompt="say pong",
                           model_ids=["m/a", "m/b"], max_tokens=64)
    run_id = db.create_run(EvaluationRun(kind="compare", config={}),
                           prompt=req.prompt, responses_total=2)
    await mgr._execute(run_id, req)

    score = {"score": 7.0}

    async def fake_judge(client, judge_model_id, tc, candidates):
        return {rid: JudgeVerdict(correctness=score["score"], relevance=score["score"],
                                  completeness=score["score"],
                                  instruction_following=score["score"],
                                  clarity=score["score"], overall_quality=score["score"],
                                  reason="fake")
                for rid in candidates}

    monkeypatch.setattr(runner_mod, "judge_candidates", fake_judge)

    await mgr.judge_run(run_id, "m/judge")
    first = db.scores_for_run(run_id)
    assert len(first) == 2 * len(runner_mod.JUDGE_DIMS)

    score["score"] = 3.0
    await mgr.judge_run(run_id, "m/judge")
    second = db.scores_for_run(run_id)
    assert len(second) == 2 * len(runner_mod.JUDGE_DIMS)   # replaced, not doubled
    assert {s["score"] for s in second} == {3.0}           # newest verdict wins


@pytest.mark.asyncio
async def test_rejudge_keeps_deterministic_scores(fresh_db, monkeypatch):
    """Clearing judge scores must leave deterministic evaluator scores intact."""
    from server import runner as runner_mod

    tc_id = db.upsert_test_case(TestCase(
        name="pong-check", user_prompt="say pong",
        expected_answer="pong", required_phrases=["pong"]))
    mgr = _make_manager(FakeClient())
    req = CreateRunRequest(kind="evalset", model_ids=["m/a"],
                           test_case_ids=[tc_id], max_tokens=64)
    run_id = db.create_run(EvaluationRun(kind="evalset", config={}),
                           responses_total=1)
    await mgr._execute(run_id, req)
    before = {s["evaluator"] for s in db.scores_for_run(run_id)}
    assert any(n.startswith("deterministic.") for n in before)

    async def empty_judge(client, judge_model_id, tc, candidates):
        return {}

    monkeypatch.setattr(runner_mod, "judge_candidates", empty_judge)
    await mgr.judge_run(run_id, "m/judge")

    after = {s["evaluator"] for s in db.scores_for_run(run_id)}
    assert {n for n in before if n.startswith("deterministic.")} <= after
