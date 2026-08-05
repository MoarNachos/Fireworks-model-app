"""Response-profile badge heuristics: comparative, explainable, never fake."""

from server.profiles import compute_badges


def resp(id, **kw):
    base = dict(id=id, error=None, content="answer", latency_s=None,
                ttft_s=None, completion_tokens=None, estimated_cost_usd=None,
                finish_reason="stop")
    base.update(kw)
    return base


def test_fastest_and_concise_and_cost():
    responses = [
        resp(1, latency_s=1.0, completion_tokens=50, estimated_cost_usd=0.002),
        resp(2, latency_s=0.4, completion_tokens=120, estimated_cost_usd=0.001),
        resp(3, latency_s=2.1, completion_tokens=300, estimated_cost_usd=0.005),
    ]
    badges = compute_badges(responses, [])
    assert "fastest" in badges[2]
    assert "most_concise" in badges[1]
    assert "most_detailed" in badges[3]
    assert "lowest_cost" in badges[2]


def test_errors_are_never_awarded():
    responses = [
        resp(1, latency_s=0.1, completion_tokens=1, estimated_cost_usd=0.0001),
        resp(2, latency_s=5.0, completion_tokens=200, estimated_cost_usd=0.01),
        resp(3, error="boom", content=None, latency_s=0.05),
    ]
    badges = compute_badges(responses, [])
    assert 3 not in badges


def test_identical_values_award_nothing():
    responses = [
        resp(1, latency_s=1.0, completion_tokens=100),
        resp(2, latency_s=1.0, completion_tokens=100),
    ]
    badges = compute_badges(responses, [])
    assert "fastest" not in badges.get(1, []) and "fastest" not in badges.get(2, [])
    assert "most_concise" not in badges.get(1, [])


def test_single_response_gets_no_comparative_badges():
    badges = compute_badges([resp(1, latency_s=0.5)], [])
    assert "fastest" not in badges.get(1, [])
    assert "clean_finish" in badges[1]        # non-comparative still applies


def test_judge_and_deterministic_badges():
    responses = [resp(1), resp(2), resp(3)]
    scores = [
        {"response_id": 1, "evaluator": "judge.overall_quality", "score": 6.0},
        {"response_id": 2, "evaluator": "judge.overall_quality", "score": 9.0},
        {"response_id": 1, "evaluator": "deterministic.exact_match", "score": 10.0},
        {"response_id": 1, "evaluator": "deterministic.json_validity", "score": 10.0},
        {"response_id": 3, "evaluator": "deterministic.exact_match", "score": 0.0},
    ]
    badges = compute_badges(responses, scores)
    assert "best_quality" in badges[2]
    assert "best_quality" not in badges.get(1, [])
    assert "best_checked" in badges[1]


def test_clean_finish_excludes_length_cut():
    responses = [resp(1, finish_reason="stop"), resp(2, finish_reason="length")]
    badges = compute_badges(responses, [])
    assert "clean_finish" in badges[1]
    assert "clean_finish" not in badges.get(2, [])
