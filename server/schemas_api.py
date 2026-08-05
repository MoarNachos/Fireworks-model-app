"""API request/response schemas — the contract between frontend and backend.

Domain models (TestCase, ModelResponse, etc.) live in server/schemas.py;
these are the shapes the REST API actually accepts and returns.
"""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator

from .schemas import AutomaticScore, EvaluationRun, HumanRating, ModelResponse


class CreateRunRequest(BaseModel):
    kind: Literal["compare", "evalset"] = "compare"
    prompt: str = ""                          # compare runs
    system_prompt: Optional[str] = None
    model_ids: list[str] = Field(min_length=1, max_length=4)
    temperature: float = Field(default=0.6, ge=0.0, le=2.0)
    top_p: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    max_tokens: int = Field(default=8192, ge=1)
    timeout_s: float = Field(default=120.0, gt=0)
    concurrency: int = Field(default=8, ge=1, le=32)
    test_case_ids: list[int] = Field(default_factory=list)   # evalset runs
    judge_model_id: Optional[str] = None      # auto-judge after completion
    archetype_id: Optional[str] = None        # guided-flow application type
    label: Optional[str] = None               # short human title for history
    parent_run_id: Optional[int] = None       # what-changed rerun linkage

    @model_validator(mode="after")
    def check_kind_requirements(self):
        if self.kind == "compare":
            if not self.prompt.strip():
                raise ValueError("compare runs require a prompt")
            # what-changed reruns are single-model by design
            if len(self.model_ids) < 2 and self.parent_run_id is None:
                raise ValueError("compare runs require at least 2 models")
        if self.kind == "evalset" and not self.test_case_ids:
            raise ValueError("evalset runs require at least one test case")
        return self


class RunStatus(BaseModel):
    id: int
    status: Literal["pending", "running", "completed", "failed"]
    kind: str
    created_at: str
    completed_at: Optional[str] = None
    model_ids: list[str] = Field(default_factory=list)
    prompt: str = ""
    system_prompt: Optional[str] = None
    archetype_id: Optional[str] = None
    label: Optional[str] = None
    parent_run_id: Optional[int] = None
    config: dict = Field(default_factory=dict)   # request settings (temp, top_p…)
    winner_model_id: Optional[str] = None        # set on history listing
    responses_completed: int = 0
    responses_total: int = 0
    error: Optional[str] = None


class ResponseDetail(BaseModel):
    response: ModelResponse
    scores: list[AutomaticScore] = Field(default_factory=list)
    ratings: list[HumanRating] = Field(default_factory=list)


class RunDetail(BaseModel):
    run: RunStatus
    responses: list[ResponseDetail] = Field(default_factory=list)
    # response_id (as string, JSON keys) -> comparative badge keys
    badges: dict[str, list[str]] = Field(default_factory=dict)


class RatingRequest(BaseModel):
    kind: Literal["thumbs_up", "thumbs_down", "note", "winner"]
    notes: str = ""


class JudgeTriggerRequest(BaseModel):
    judge_model_id: str


class ModelAggregate(BaseModel):
    model_id: str
    responses: int
    error_rate: Optional[float] = None
    mean_latency_s: Optional[float] = None
    median_latency_s: Optional[float] = None
    mean_ttft_s: Optional[float] = None
    avg_prompt_tok: Optional[float] = None
    avg_completion_tok: Optional[float] = None
    total_cost_usd: Optional[float] = None
    det_score_0_10: Optional[float] = None
    judge_score_0_10: Optional[float] = None
    human_win_rate: Optional[float] = None


class AggregateResults(BaseModel):
    models: list[ModelAggregate] = Field(default_factory=list)
    total_runs: int = 0
    total_responses: int = 0


class TrendPoint(BaseModel):
    date: str
    model_id: str
    value: float
