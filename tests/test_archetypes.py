"""Archetype catalog: structure, completeness, and recommender weight sanity."""

import pytest

from server.archetypes import ARCHETYPES, BY_ID, Archetype


def test_eight_archetypes_present():
    assert len(ARCHETYPES) == 8
    expected = {
        "coding-assistant", "customer-support", "research-assistant",
        "document-summarizer", "structured-extraction", "creative-writing",
        "high-volume-classification", "conversational-ui",
    }
    assert {a.id for a in ARCHETYPES} == expected


def test_ids_unique_and_lookup_consistent():
    assert len(BY_ID) == len(ARCHETYPES)
    for a in ARCHETYPES:
        assert BY_ID[a.id] is a


@pytest.mark.parametrize("archetype", ARCHETYPES, ids=lambda a: a.id)
def test_each_archetype_is_complete(archetype: Archetype):
    assert archetype.name and archetype.icon and archetype.description
    assert len(archetype.what_matters) >= 3
    assert archetype.suggested_capabilities, "guided flow hints need capabilities"


@pytest.mark.parametrize("archetype", ARCHETYPES, ids=lambda a: a.id)
def test_weights_sum_to_one(archetype: Archetype):
    w = archetype.weights
    total = w.quality + w.speed + w.cost + w.consistency
    assert total == pytest.approx(1.0, abs=1e-6)
