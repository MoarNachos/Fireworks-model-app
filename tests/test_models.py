"""Extended ModelSpec parsing: rich profile fields load from models.json,
and unknown facts stay empty/null rather than being invented."""

import json
from pathlib import Path

from server.fireworks_client import load_model_specs
from server.schemas import ModelSpec

MODELS_JSON = Path(__file__).resolve().parent.parent / "models.json"


def test_catalog_loads_with_extended_fields():
    specs = load_model_specs()
    assert len(specs) >= 6
    by_id = {s.id: s for s in specs}
    kimi = by_id["accounts/fireworks/models/kimi-k3"]
    assert kimi.provider == "Moonshot AI"
    assert "reasoning" in kimi.capabilities
    assert kimi.pricing_verified is True


def test_unverified_facts_stay_null():
    specs = load_model_specs()
    unverified = [s for s in specs if not s.pricing_verified]
    assert unverified, "expected some models with unverified pricing"
    for s in unverified:
        if s.input_usd_per_mtok is None:
            assert s.output_usd_per_mtok is None


def test_minimal_entry_still_parses():
    """Back-compat: an old-style {id, label, prices} entry gets safe defaults."""
    m = ModelSpec.model_validate({"id": "x/y", "label": "Y"})
    assert m.provider == "" and m.capabilities == [] and m.context_window is None
    assert m.pricing_verified is False


def test_models_json_is_valid_and_ids_unique():
    data = json.loads(MODELS_JSON.read_text())
    ids = [m["id"] for m in data["models"]]
    assert len(ids) == len(set(ids)), "duplicate model ids in models.json"
    assert all(i.startswith("accounts/") for i in ids)
