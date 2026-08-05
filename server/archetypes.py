"""Application archetypes — the guided flow's "what are you building?" step.

Single source of truth for the discovery UI and the recommender's
per-archetype weight profiles. Static data (no DB); served at
GET /api/archetypes and imported by server/recommender.py.

Weights are heuristic tuning knobs for the fit recommendation, summing to
1.0 across quality / speed / cost / consistency. They describe what tends
to matter for each application type — not guarantees about any model.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class ArchetypeWeights(BaseModel):
    quality: float = Field(ge=0, le=1)      # judge/deterministic scores
    speed: float = Field(ge=0, le=1)        # latency (and TTFT when present)
    cost: float = Field(ge=0, le=1)         # estimated $ per response
    consistency: float = Field(ge=0, le=1)  # clean finish, low variability


class Archetype(BaseModel):
    id: str
    name: str
    icon: str
    tagline: str
    description: str
    what_matters: list[str]
    suggested_capabilities: list[str] = Field(default_factory=list)
    weights: ArchetypeWeights


ARCHETYPES: list[Archetype] = [
    Archetype(
        id="coding-assistant",
        name="Coding Assistant",
        icon="💻",
        tagline="Generates, reviews, and debugs code",
        description=(
            "An assistant embedded in a developer workflow — writing functions, "
            "explaining errors, reviewing diffs. It needs to be right, follow the "
            "shape of the request, and handle long files."
        ),
        what_matters=[
            "Reasoning through multi-step problems",
            "Code accuracy — does it run?",
            "Instruction following (format, constraints)",
            "Context handling for long files",
            "Tool-use readiness",
        ],
        suggested_capabilities=["code", "reasoning", "instruction-following"],
        weights=ArchetypeWeights(quality=0.50, speed=0.15, cost=0.10, consistency=0.25),
    ),
    Archetype(
        id="customer-support",
        name="Customer-Support Agent",
        icon="🎧",
        tagline="Replies to customers quickly and politely",
        description=(
            "First-line replies to customer messages. Every response is "
            "customer-facing, so tone and reliability matter as much as content — "
            "and at volume, cost and speed decide whether it's viable."
        ),
        what_matters=[
            "Tone — calm, helpful, on-brand",
            "Reliability — no invented policies or refunds",
            "Cost per reply at volume",
            "Speed — customers are waiting",
            "Consistent formatting",
        ],
        suggested_capabilities=["chat", "instruction-following"],
        weights=ArchetypeWeights(quality=0.30, speed=0.25, cost=0.20, consistency=0.25),
    ),
    Archetype(
        id="research-assistant",
        name="Research Assistant",
        icon="🔬",
        tagline="Digests sources and reasons about them",
        description=(
            "Helps an analyst read papers, compare options, and synthesize "
            "findings. Depth and accuracy beat speed; a wrong citation is worse "
            "than a slow answer."
        ),
        what_matters=[
            "Reasoning depth",
            "Accuracy — no confident invention",
            "Completeness of analysis",
            "Context handling for long documents",
        ],
        suggested_capabilities=["reasoning", "summarization"],
        weights=ArchetypeWeights(quality=0.55, speed=0.10, cost=0.05, consistency=0.30),
    ),
    Archetype(
        id="document-summarizer",
        name="Document Summarizer",
        icon="📄",
        tagline="Condenses long documents faithfully",
        description=(
            "Turns contracts, reports, and threads into tight briefs. The core "
            "risk is drift: summaries must stay faithful to the source at a "
            "predictable length."
        ),
        what_matters=[
            "Faithfulness to the source",
            "Conciseness at a controlled length",
            "Context handling for long inputs",
            "Speed for interactive use",
        ],
        suggested_capabilities=["summarization", "chat"],
        weights=ArchetypeWeights(quality=0.35, speed=0.25, cost=0.15, consistency=0.25),
    ),
    Archetype(
        id="structured-extraction",
        name="Structured-Data Extractor",
        icon="🧾",
        tagline="Turns text into strict JSON",
        description=(
            "Pulls fields out of invoices, emails, and forms into a schema your "
            "code consumes. The output must parse every time — precision and "
            "predictability beat eloquence."
        ),
        what_matters=[
            "JSON reliability — always parseable",
            "Schema compliance",
            "Precision — exact values, no guessing",
            "Low variability between runs",
        ],
        suggested_capabilities=["structured-output", "instruction-following"],
        weights=ArchetypeWeights(quality=0.30, speed=0.10, cost=0.10, consistency=0.50),
    ),
    Archetype(
        id="creative-writing",
        name="Creative Writing Assistant",
        icon="✍️",
        tagline="Drafts prose with a distinct voice",
        description=(
            "Marketing copy, stories, product descriptions. Here variation is a "
            "feature: you want a model that surprises you without losing "
            "coherence or the brief."
        ),
        what_matters=[
            "Voice and style",
            "Variation between drafts",
            "Coherence over long passages",
            "Following the creative brief",
        ],
        suggested_capabilities=["chat", "instruction-following"],
        weights=ArchetypeWeights(quality=0.50, speed=0.15, cost=0.05, consistency=0.30),
    ),
    Archetype(
        id="high-volume-classification",
        name="High-Volume Classification",
        icon="🏷️",
        tagline="Labels thousands of items per hour",
        description=(
            "Moderation queues, routing, tagging — a huge stream of small, "
            "simple judgments. Each call is trivial; the economics and "
            "consistency of a million calls are not."
        ),
        what_matters=[
            "Cost per call",
            "Speed and throughput",
            "Consistent output labels",
            "Structured output for pipelines",
        ],
        suggested_capabilities=["classification", "structured-output"],
        weights=ArchetypeWeights(quality=0.20, speed=0.30, cost=0.30, consistency=0.20),
    ),
    Archetype(
        id="conversational-ui",
        name="Fast Conversational Interface",
        icon="💬",
        tagline="Feels instant in a chat UI",
        description=(
            "A consumer chat surface where perceived speed is the product. "
            "Users forgive a shorter answer; they don't forgive watching a "
            "spinner."
        ),
        what_matters=[
            "Time to first token — feels alive",
            "Total latency",
            "Natural, concise tone",
            "Cost at engagement scale",
        ],
        suggested_capabilities=["chat"],
        weights=ArchetypeWeights(quality=0.30, speed=0.45, cost=0.10, consistency=0.15),
    ),
]

BY_ID: dict[str, Archetype] = {a.id: a for a in ARCHETYPES}
