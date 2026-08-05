"""Deterministic evaluators. No network calls — pure functions of the
response text and the test case. All scores are on a 0–10 scale.

Each evaluator is only applied when the test case provides the relevant
constraint (see run_deterministic).
"""

from __future__ import annotations

import json
import re
from typing import Optional

from ..schemas import ScoreResult, TestCase


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())


def _extract_json(text: str) -> Optional[object]:
    """Parse JSON from a response: try the whole text, then a fenced code
    block, then the first {...} or [...] span."""
    text = text.strip()
    try:
        return json.loads(text)
    except (json.JSONDecodeError, ValueError):
        pass
    fenced = re.search(r"```(?:json)?\s*\n?(.*?)```", text, re.DOTALL)
    if fenced:
        try:
            return json.loads(fenced.group(1).strip())
        except (json.JSONDecodeError, ValueError):
            pass
    for open_ch, close_ch in (("{", "}"), ("[", "]")):
        start = text.find(open_ch)
        end = text.rfind(close_ch)
        if start != -1 and end > start:
            try:
                return json.loads(text[start:end + 1])
            except (json.JSONDecodeError, ValueError):
                pass
    return None


def exact_match(response: str, expected: str) -> ScoreResult:
    """Whitespace/case-normalized equality against the expected answer."""
    ok = _norm(response) == _norm(expected)
    return ScoreResult(
        evaluator="exact_match",
        score=10.0 if ok else 0.0,
        passed=ok,
        details="normalized equality" if ok else "response differs from expected answer",
    )


def required_phrase_coverage(response: str, phrases: list[str]) -> ScoreResult:
    """Fraction of required phrases present (case-insensitive substring)."""
    low = response.lower()
    found = [p for p in phrases if p.lower() in low]
    missing = [p for p in phrases if p.lower() not in low]
    frac = len(found) / len(phrases)
    return ScoreResult(
        evaluator="required_phrase_coverage",
        score=round(10.0 * frac, 2),
        passed=frac == 1.0,
        details=f"{len(found)}/{len(phrases)} present" + (f"; missing: {missing}" if missing else ""),
    )


def forbidden_phrase_check(response: str, phrases: list[str]) -> ScoreResult:
    low = response.lower()
    hits = [p for p in phrases if p.lower() in low]
    return ScoreResult(
        evaluator="forbidden_phrase_check",
        score=0.0 if hits else 10.0,
        passed=not hits,
        details=f"found forbidden: {hits}" if hits else "no forbidden phrases found",
    )


def json_validity(response: str) -> ScoreResult:
    parsed = _extract_json(response)
    return ScoreResult(
        evaluator="json_validity",
        score=10.0 if parsed is not None else 0.0,
        passed=parsed is not None,
        details="valid JSON" if parsed is not None else "no parseable JSON found",
    )


def json_schema_validity(response: str, schema: dict) -> ScoreResult:
    from jsonschema import ValidationError, validate

    parsed = _extract_json(response)
    if parsed is None:
        return ScoreResult(evaluator="json_schema_validity", score=0.0,
                           passed=False, details="response is not valid JSON")
    try:
        validate(instance=parsed, schema=schema)
        return ScoreResult(evaluator="json_schema_validity", score=10.0,
                           passed=True, details="valid against schema")
    except ValidationError as e:
        return ScoreResult(evaluator="json_schema_validity", score=0.0,
                           passed=False, details=f"schema violation: {e.message}")


def length_compliance(response: str,
                      min_chars: Optional[int],
                      max_chars: Optional[int]) -> ScoreResult:
    n = len(response)
    problems = []
    if min_chars is not None and n < min_chars:
        problems.append(f"{n} < min {min_chars}")
    if max_chars is not None and n > max_chars:
        problems.append(f"{n} > max {max_chars}")
    return ScoreResult(
        evaluator="length_compliance",
        score=0.0 if problems else 10.0,
        passed=not problems,
        details=f"length {n}: " + ("; ".join(problems) if problems else "within bounds"),
    )


def run_deterministic(tc: TestCase, response: str) -> list[ScoreResult]:
    """Apply every evaluator the test case has constraints for."""
    results: list[ScoreResult] = []
    if tc.expected_answer:
        results.append(exact_match(response, tc.expected_answer))
    if tc.required_phrases:
        results.append(required_phrase_coverage(response, tc.required_phrases))
    if tc.forbidden_phrases:
        results.append(forbidden_phrase_check(response, tc.forbidden_phrases))
    if tc.json_schema is not None:
        results.append(json_validity(response))
        results.append(json_schema_validity(response, tc.json_schema))
    if tc.min_response_chars is not None or tc.max_response_chars is not None:
        results.append(length_compliance(response, tc.min_response_chars, tc.max_response_chars))
    return results
