"""Recommendation heuristics: archetype weighting, error exclusion, honesty."""

from server.recommender import DISCLAIMER, recommend


def run(archetype_id=None):
    return {"archetype_id": archetype_id}


def resp(id, model, **kw):
    base = dict(id=id, model_id=model, error=None, content="answer",
                latency_s=1.0, ttft_s=None, estimated_cost_usd=None,
                finish_reason="stop")
    base.update(kw)
    return base


def judge(rid, score):
    return {"response_id": rid, "evaluator": "judge.overall_quality", "score": score}


class Spec:
    def __init__(self, label):
        self.label = label


SPECS = {"m/fast": Spec("Fast One"), "m/smart": Spec("Smart One"),
         "m/cheap": Spec("Cheap One")}


def test_speed_archetype_prefers_fast_model():
    responses = [
        resp(1, "m/fast", latency_s=0.3),
        resp(2, "m/smart", latency_s=3.0),
    ]
    scores = [judge(1, 7.0), judge(2, 9.0)]   # smart is better but slow
    rec = recommend(run("conversational-ui"), responses, scores, [], SPECS)
    assert rec.best_fit.model_id == "m/fast"
    assert rec.archetype_name == "Fast Conversational Interface"


def test_quality_archetype_prefers_high_judge_score():
    responses = [
        resp(1, "m/fast", latency_s=0.3),
        resp(2, "m/smart", latency_s=3.0),
    ]
    scores = [judge(1, 7.0), judge(2, 9.0)]
    rec = recommend(run("research-assistant"), responses, scores, [], SPECS)
    assert rec.best_fit.model_id == "m/smart"


def test_cost_archetype_rewards_cheap_model():
    responses = [
        resp(1, "m/smart", latency_s=1.0, estimated_cost_usd=0.01),
        resp(2, "m/cheap", latency_s=1.0, estimated_cost_usd=0.0005),
    ]
    scores = [judge(1, 8.5), judge(2, 8.0)]
    rec = recommend(run("high-volume-classification"), responses, scores, [], SPECS)
    assert rec.best_fit.model_id == "m/cheap"


def test_errored_models_are_never_recommended():
    responses = [
        resp(1, "m/fast", latency_s=2.0),
        resp(2, "m/smart", error="boom", content=None, latency_s=0.1),
    ]
    rec = recommend(run("conversational-ui"), responses, [], [], SPECS)
    assert rec.best_fit.model_id == "m/fast"
    assert all(a.model_id != "m/smart" for a in rec.alternatives)


def test_all_errors_means_insufficient_data():
    responses = [resp(1, "m/fast", error="x", content=None)]
    rec = recommend(run(), responses, [], [], SPECS)
    assert rec.insufficient_data is True
    assert rec.best_fit is None


def test_disclaimer_and_checklist_always_present():
    responses = [resp(1, "m/fast"), resp(2, "m/smart")]
    rec = recommend(run(), responses, [], [], SPECS)
    assert rec.disclaimer == DISCLAIMER
    assert len(rec.testing_checklist) >= 4


def test_length_finish_is_penalized_and_explained():
    responses = [
        resp(1, "m/fast", latency_s=1.0, finish_reason="stop"),
        resp(2, "m/smart", latency_s=1.0, finish_reason="length"),
    ]
    rec = recommend(run("structured-extraction"), responses, [], [], SPECS)
    assert rec.best_fit.model_id == "m/fast"
    alt = next(a for a in rec.alternatives if a.model_id == "m/smart")
    assert any("cut off" in c for c in alt.caveats)


def test_human_winner_is_surfaced():
    responses = [resp(1, "m/fast"), resp(2, "m/smart")]
    ratings = [{"response_id": 2, "kind": "winner"}]
    rec = recommend(run(), responses, [], ratings, SPECS)
    assert rec.human_winner_model_id == "m/smart"


def test_unmeasured_dimensions_are_flagged_not_faked():
    responses = [resp(1, "m/fast"), resp(2, "m/smart")]
    rec = recommend(run(), responses, [], [], SPECS)   # no scores, no costs
    for fit in [rec.best_fit, *rec.alternatives]:
        assert any("unmeasured" in c or "couldn't be estimated" in c
                   for c in fit.caveats)
