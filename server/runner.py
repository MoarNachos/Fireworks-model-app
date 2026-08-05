"""RunManager: executes comparison/eval runs as in-process asyncio tasks.

Run status and progress are persisted to SQLite as responses arrive, so
polling and browser refreshes are always safe. One shared FireworksClient
per process (FastAPI runs a single event loop — the Streamlit-era
fresh-client-per-run workaround is gone).
"""

from __future__ import annotations

import asyncio
import logging

from . import database as db
from .evaluators.deterministic import run_deterministic
from .evaluators.llm_judge import judge_candidates
from .fireworks_client import FireworksClient, load_model_specs
from .schemas import (EvaluationRun, ModelResponse, RequestConfig, ScoreResult,
                      TestCase)
from .schemas_api import CreateRunRequest

log = logging.getLogger(__name__)

JUDGE_DIMS = ("correctness", "relevance", "completeness",
              "instruction_following", "clarity", "overall_quality")


def _messages(user_prompt: str, system_prompt: str | None) -> list[dict]:
    msgs = []
    if system_prompt and system_prompt.strip():
        msgs.append({"role": "system", "content": system_prompt.strip()})
    msgs.append({"role": "user", "content": user_prompt})
    return msgs


class RunManager:
    def __init__(self):
        self._tasks: dict[str, asyncio.Task] = {}
        self._client: FireworksClient | None = None
        self._specs = {s.id: s for s in load_model_specs()}

    @property
    def client(self) -> FireworksClient:
        if self._client is None:
            self._client = FireworksClient()
        return self._client

    # ------------------------------------------------------------- runs ---

    def start_run(self, run_id: int, req: CreateRunRequest) -> None:
        task = asyncio.create_task(self._execute(run_id, req))
        self._tasks[f"run:{run_id}"] = task
        task.add_done_callback(lambda _: self._tasks.pop(f"run:{run_id}", None))

    async def _execute(self, run_id: int, req: CreateRunRequest) -> None:
        db.update_run_status(run_id, "running")
        try:
            if req.kind == "compare":
                await self._run_compare(run_id, req)
            else:
                await self._run_evalset(run_id, req)
            db.update_run_status(run_id, "completed", completed=True)
        except Exception as e:
            log.exception("run %d failed", run_id)
            db.update_run_status(run_id, "failed", error=str(e), completed=True)
            return
        if req.judge_model_id:
            await self.judge_run(run_id, req.judge_model_id)

    async def _complete_one(self, run_id: int, model_id: str,
                            messages: list[dict], cfg: RequestConfig,
                            test_case_id: int | None) -> ModelResponse:
        r = await self.client.complete(model_id, messages, cfg,
                                       self._specs.get(model_id))
        r.run_id = run_id
        r.test_case_id = test_case_id
        r.id = db.insert_response(r)
        if r.ok and r.content and test_case_id is not None:
            tc = db.get_test_case(test_case_id)
            if tc:
                for s in run_deterministic(tc, r.content):
                    db.insert_score(r.id, f"deterministic.{s.evaluator}", s)
        db.bump_run_progress(run_id)
        return r

    @staticmethod
    def _config(req: CreateRunRequest) -> RequestConfig:
        return RequestConfig(temperature=req.temperature,
                             top_p=req.top_p,
                             max_tokens=req.max_tokens,
                             timeout_s=req.timeout_s,
                             concurrency=req.concurrency)

    async def _run_compare(self, run_id: int, req: CreateRunRequest) -> None:
        cfg = self._config(req)
        msgs = _messages(req.prompt, req.system_prompt)
        await asyncio.gather(*[
            self._complete_one(run_id, m, msgs, cfg, None) for m in req.model_ids
        ])

    async def _run_evalset(self, run_id: int, req: CreateRunRequest) -> None:
        cfg = self._config(req)
        sem = asyncio.Semaphore(req.concurrency)

        async def one(tc_id: int, model_id: str) -> None:
            tc = db.get_test_case(tc_id)
            if tc is None:
                log.warning("test case %d vanished mid-run, skipping", tc_id)
                db.bump_run_progress(run_id)
                return
            async with sem:
                await self._complete_one(
                    run_id, model_id, _messages(tc.user_prompt, tc.system_prompt),
                    cfg, tc_id)

        await asyncio.gather(*[
            one(tc_id, m) for tc_id in req.test_case_ids for m in req.model_ids
        ])

    # ------------------------------------------------------------ judge ---

    def start_judge(self, run_id: int, judge_model_id: str) -> None:
        task = asyncio.create_task(self.judge_run(run_id, judge_model_id))
        self._tasks[f"judge:{run_id}"] = task
        task.add_done_callback(lambda _: self._tasks.pop(f"judge:{run_id}", None))

    async def judge_run(self, run_id: int, judge_model_id: str) -> None:
        """Grade every group (test case, or the single compare prompt) in a
        run. Judge failures are recorded on the run as a non-fatal error."""
        run = db.get_run(run_id)
        if run is None:
            return
        rows = [r for r in db.responses_for_run(run_id)
                if not r["error"] and r["content"]]
        # re-judging replaces the previous verdicts instead of stacking on top
        db.clear_judge_scores(run_id)
        groups: dict[int | None, list[dict]] = {}
        for r in rows:
            groups.setdefault(r["test_case_id"], []).append(r)

        for tc_id, group in groups.items():
            if tc_id is not None:
                tc = db.get_test_case(tc_id)
            else:  # compare run: ephemeral test case from the run's prompt
                tc = TestCase(name=f"run-{run_id}",
                              user_prompt=run["prompt"] or "",
                              system_prompt=run["system_prompt"])
            if tc is None:
                continue
            candidates = {str(r["id"]): r["content"] for r in group}
            try:
                verdicts = await judge_candidates(self.client, judge_model_id,
                                                  tc, candidates)
            except ValueError as e:
                log.warning("judge failed for run %d case %s: %s", run_id, tc_id, e)
                db.set_run_error(run_id, f"judge: {e}")
                continue
            for resp_id, v in verdicts.items():
                for dim in JUDGE_DIMS:
                    db.insert_score(int(resp_id), f"judge.{dim}", ScoreResult(
                        evaluator=f"judge.{dim}",
                        score=float(getattr(v, dim)),
                        passed=getattr(v, dim) >= 5,
                        details=v.reason if dim == "overall_quality" else "",
                    ))

    # ---------------------------------------------------------- shutdown ---

    async def shutdown(self) -> None:
        for task in self._tasks.values():
            task.cancel()
        if self._tasks:
            await asyncio.gather(*self._tasks.values(), return_exceptions=True)
