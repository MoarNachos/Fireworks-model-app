"""Tests for the deterministic evaluators. No network access required.

Run: .venv/bin/python -m pytest tests/ -v
"""

from server.evaluators.deterministic import (
    exact_match,
    forbidden_phrase_check,
    json_schema_validity,
    json_validity,
    length_compliance,
    required_phrase_coverage,
    run_deterministic,
)
from server.schemas import TestCase  # noqa: F401  (used to construct test cases)


# ------------------------------------------------------------ exact match ---

def test_exact_match_normalizes_case_and_whitespace():
    r = exact_match("  The answer   is 42.\n", "the answer is 42.")
    assert r.passed and r.score == 10.0


def test_exact_match_fails_on_difference():
    r = exact_match("The answer is 43.", "the answer is 42.")
    assert not r.passed and r.score == 0.0


# ------------------------------------------------------- required phrases ---

def test_required_phrase_coverage_full():
    r = required_phrase_coverage("Paris is the capital of France", ["paris", "france"])
    assert r.passed and r.score == 10.0


def test_required_phrase_coverage_partial():
    r = required_phrase_coverage("Paris is nice", ["paris", "france", "baguette", "wine"])
    assert not r.passed and r.score == 2.5
    assert "france" in r.details


# ------------------------------------------------------- forbidden phrases ---

def test_forbidden_phrase_detected():
    r = forbidden_phrase_check("As an AI language model, I can help", ["as an ai"])
    assert not r.passed and r.score == 0.0


def test_forbidden_phrase_clean():
    r = forbidden_phrase_check("Happy to help!", ["as an ai", "cannot"])
    assert r.passed and r.score == 10.0


# ------------------------------------------------------------------- json ---

def test_json_validity_plain():
    assert json_validity('{"a": 1}').passed


def test_json_validity_fenced_block():
    assert json_validity('Sure!\n```json\n{"a": 1}\n```\nDone.').passed


def test_json_validity_garbage():
    r = json_validity("this is not json at all")
    assert not r.passed and r.score == 0.0


def test_json_schema_validity_pass():
    schema = {"type": "object", "required": ["name"],
              "properties": {"name": {"type": "string"}}}
    assert json_schema_validity('{"name": "kimi"}', schema).passed


def test_json_schema_validity_fail():
    schema = {"type": "object", "required": ["name"],
              "properties": {"name": {"type": "string"}}}
    r = json_schema_validity('{"title": 3}', schema)
    assert not r.passed and "name" in r.details


# ------------------------------------------------------------------ length ---

def test_length_compliance_within_bounds():
    assert length_compliance("hello world", 5, 20).passed


def test_length_compliance_too_long():
    r = length_compliance("x" * 100, None, 50)
    assert not r.passed and r.score == 0.0


def test_length_compliance_too_short():
    assert not length_compliance("hi", 10, None).passed


# ------------------------------------------------------- runner selection ---

def test_run_deterministic_applies_only_relevant_evaluators():
    tc = TestCase(name="t", user_prompt="p", expected_answer="42")
    names = [s.evaluator for s in run_deterministic(tc, "42")]
    assert names == ["exact_match"]

    tc2 = TestCase(name="t2", user_prompt="p",
                   json_schema={"type": "object"}, max_response_chars=10)
    names2 = sorted(s.evaluator for s in run_deterministic(tc2, "{}"))
    assert names2 == ["json_schema_validity", "json_validity", "length_compliance"]


def test_run_deterministic_empty_case_scores_nothing():
    tc = TestCase(name="bare", user_prompt="anything")
    assert run_deterministic(tc, "some response") == []
