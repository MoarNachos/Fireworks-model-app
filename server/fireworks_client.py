"""Async Fireworks serverless client wrapper.

- OpenAI-compatible API via the official openai SDK (AsyncOpenAI)
- max_retries=0: no silent retries; retry_count is reported on responses
- sensible default timeout; per-model errors are captured in ModelResponse
  rather than raised, so one failing model never sinks a comparison
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Optional

from openai import AsyncOpenAI

from .schemas import ModelResponse, ModelSpec, RequestConfig

BASE_URL = "https://api.fireworks.ai/inference/v1"

_MODELS_JSON = Path(__file__).resolve().parent.parent / "models.json"


def load_model_specs(path: str | Path = _MODELS_JSON) -> list[ModelSpec]:
    data = json.loads(Path(path).read_text())
    return [ModelSpec.model_validate(m) for m in data["models"]]


def estimate_cost(spec: ModelSpec,
                  prompt_tokens: Optional[int],
                  completion_tokens: Optional[int]) -> Optional[float]:
    """USD estimate; None when the price table or usage data is incomplete."""
    if spec.input_usd_per_mtok is None or spec.output_usd_per_mtok is None:
        return None
    if prompt_tokens is None or completion_tokens is None:
        return None
    return (prompt_tokens / 1e6 * spec.input_usd_per_mtok
            + completion_tokens / 1e6 * spec.output_usd_per_mtok)


def _perf_headers(headers) -> dict:
    """Keep only Fireworks performance/identity headers."""
    keep = {}
    for k, v in headers.items():
        lk = k.lower()
        if lk.startswith(("fireworks-", "x-fireworks-")) or lk == "x-request-id":
            keep[k] = v
    return keep


def _ttft_from_headers(headers: dict) -> Optional[float]:
    """Fireworks may expose a time-to-first-token header; parse if present."""
    for k, v in headers.items():
        if "time-to-first-token" in k.lower():
            try:
                return float(v)
            except ValueError:
                return None
    return None


class FireworksClient:
    def __init__(self, api_key: Optional[str] = None, timeout_s: float = 120.0):
        self._client = AsyncOpenAI(
            base_url=BASE_URL,
            api_key=api_key or os.environ["FIREWORKS_API_KEY"],
            timeout=timeout_s,
            max_retries=0,  # no silent retries
        )

    async def complete(self,
                       model_id: str,
                       messages: list[dict],
                       config: RequestConfig,
                       spec: Optional[ModelSpec] = None) -> ModelResponse:
        t0 = time.perf_counter()
        try:
            kwargs: dict = {}
            if config.top_p is not None:
                kwargs["top_p"] = config.top_p
            raw = await self._client.chat.completions.with_raw_response.create(
                model=model_id,
                messages=messages,
                temperature=config.temperature,
                max_tokens=config.max_tokens,
                **kwargs,
            )
            latency = time.perf_counter() - t0
            resp = raw.parse()
            headers = _perf_headers(raw.headers)
            choice = resp.choices[0] if resp.choices else None
            msg = choice.message if choice else None
            usage = resp.usage
            pt = usage.prompt_tokens if usage else None
            ct = usage.completion_tokens if usage else None
            total = (pt or 0) + (ct or 0) if (pt is not None or ct is not None) else None
            return ModelResponse(
                model_id=model_id,
                content=msg.content if msg else None,
                reasoning_content=getattr(msg, "reasoning_content", None) if msg else None,
                latency_s=latency,
                ttft_s=_ttft_from_headers(headers),
                prompt_tokens=pt,
                completion_tokens=ct,
                total_tokens=total,
                finish_reason=choice.finish_reason if choice else None,
                fireworks_headers=headers,
                estimated_cost_usd=estimate_cost(spec, pt, ct) if spec else None,
            )
        except Exception as e:  # per-model failure, not a comparison failure
            return ModelResponse(
                model_id=model_id,
                error=f"{type(e).__name__}: {e}",
                latency_s=time.perf_counter() - t0,
            )
