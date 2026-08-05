"""Pydantic data model for Fireworks Model Lab.

These models are the single source of truth for structured data:
request configuration, persisted records, and LLM-judge output.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, Field


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------- config ---

class ModelSpec(BaseModel):
    """One entry in models.json — the configurable model catalog.

    Prices are USD per 1M tokens; None means 'unknown' and cost will be
    reported as n/a until you fill them in. Profile fields (provider,
    description, strengths, ...) power the discovery UI; leave them empty
    rather than inventing facts, and set pricing_verified only after
    confirming prices on the model's Fireworks page."""

    id: str
    label: str
    provider: str = ""                      # e.g. "Meta", "Mistral AI"
    family: str = ""                        # e.g. "Llama 4", "Qwen3"
    description: str = ""                   # 1–2 plain-English sentences
    context_window: Optional[int] = None    # max context tokens, if known
    capabilities: list[str] = Field(default_factory=list)   # e.g. ["code", "reasoning"]
    strengths: list[str] = Field(default_factory=list)
    tradeoffs: list[str] = Field(default_factory=list)
    input_usd_per_mtok: Optional[float] = None
    output_usd_per_mtok: Optional[float] = None
    pricing_verified: bool = False


class RequestConfig(BaseModel):
    temperature: float = Field(default=0.6, ge=0.0, le=2.0)
    top_p: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    max_tokens: int = Field(default=4096, ge=1)
    timeout_s: float = Field(default=120.0, gt=0)
    concurrency: int = Field(default=8, ge=1, le=32)


# ------------------------------------------------------------ test cases ---

class TestCase(BaseModel):
    id: Optional[int] = None
    name: str
    category: str = "general"
    user_prompt: str
    system_prompt: Optional[str] = None
    expected_answer: Optional[str] = None
    required_phrases: list[str] = Field(default_factory=list)
    forbidden_phrases: list[str] = Field(default_factory=list)
    json_schema: Optional[dict] = None
    rubric: Optional[str] = None
    # Optional length bounds used by the length-compliance evaluator.
    min_response_chars: Optional[int] = Field(default=None, ge=0)
    max_response_chars: Optional[int] = Field(default=None, ge=0)
    created_at: datetime = Field(default_factory=utcnow)


# --------------------------------------------------------------- records ---

class EvaluationRun(BaseModel):
    id: Optional[int] = None
    kind: Literal["compare", "evalset"]
    config: dict = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=utcnow)


class ModelResponse(BaseModel):
    """One model's answer to one prompt, with observed performance data."""

    id: Optional[int] = None
    run_id: Optional[int] = None
    test_case_id: Optional[int] = None
    model_id: str
    content: Optional[str] = None
    reasoning_content: Optional[str] = None
    error: Optional[str] = None
    latency_s: Optional[float] = None          # application-observed total
    ttft_s: Optional[float] = None             # only if Fireworks reports it
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    total_tokens: Optional[int] = None
    finish_reason: Optional[str] = None
    retry_count: int = 0                       # retries are disabled (max_retries=0)
    fireworks_headers: dict = Field(default_factory=dict)
    estimated_cost_usd: Optional[float] = None
    created_at: datetime = Field(default_factory=utcnow)

    @property
    def ok(self) -> bool:
        return self.error is None


class ScoreResult(BaseModel):
    """Output of one evaluator for one response (before persistence)."""

    evaluator: str
    score: float = Field(ge=0, le=10)
    passed: bool
    details: str = ""


class AutomaticScore(BaseModel):
    id: Optional[int] = None
    response_id: int
    evaluator: str          # e.g. "deterministic.exact_match" or "judge.overall_quality"
    score: float
    passed: bool
    details: str = ""
    created_at: datetime = Field(default_factory=utcnow)


class HumanRating(BaseModel):
    id: Optional[int] = None
    response_id: int
    run_id: int
    kind: Literal["thumbs_up", "thumbs_down", "winner", "note"]
    notes: str = ""
    created_at: datetime = Field(default_factory=utcnow)


# -------------------------------------------------------------- llm judge ---

class JudgeVerdict(BaseModel):
    """Structured output required from the judge model (temperature 0)."""

    correctness: int = Field(ge=0, le=10)
    relevance: int = Field(ge=0, le=10)
    completeness: int = Field(ge=0, le=10)
    instruction_following: int = Field(ge=0, le=10)
    clarity: int = Field(ge=0, le=10)
    overall_quality: int = Field(ge=0, le=10)
    reason: str = Field(max_length=500)
