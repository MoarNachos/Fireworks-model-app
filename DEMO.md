# Demo Script — Model Discovery Lab (Fireworks Interview)

~8 minutes. Goal: show product thinking + deep, genuine Fireworks usage,
not a benchmarking dashboard.

## Before the demo (15 min of prep)

1. **Verify the catalog.** Open `models.json` and confirm every model ID
   against app.fireworks.ai/models; fill in current pricing and set
   `pricing_verified: true`. Non-Kimi entries ship unverified.
2. **Warm up.** Start the app (`uvicorn server.main:app --port 8000`),
   run 2–3 comparisons and 1–2 recipes so **What We're Learning** and
   **Insights** have real data even if live calls hiccup.
3. **Pick your models for the live run.** 3 contrasting models work best:
   one small/fast (e.g. Llama 3.1 8B), one large general (70B class),
   one reasoning model (Kimi K3 / DeepSeek R1).
4. Set theme to dark, window to ~1400px wide.

## Act 1 — The question (45s)

> "When a customer picks a model on Fireworks, the real question isn't
> 'what's the benchmark score' — it's **what does this model feel like,
> what is it good at, and should I use it for my app?** This is a tool
> that answers that."

Open `/` — point out the framing: **Explore Models**, not "new
evaluation". Sidebar footer: *Powered by Fireworks Serverless*.

## Act 2 — Guided flow (2 min)

1. **"What are you building?"** — choose **Coding Assistant**. Read one
   "what matters" bullet aloud. Point: the app teaches, it doesn't quiz.
2. **Model picker** — rich profiles, not model IDs. Hover a "good fit"
   chip: archetype-aware guidance. Select your 3 models.
3. **Prompt & settings** — don't rush past the parameter panel: read the
   temperature explainer verbatim ("Lower values usually produce more
   consistent answers…"). Toggle top-p on: "most apps tune one, not
   both — the app says so." Use the pre-written coding prompt (or the
   off-by-one pagination bug from the code-review recipe).
4. **Run.** Watch the progress roster: 3 models generating in parallel,
   per-model elapsed time.

> "Three independent Fireworks calls, concurrent, one shared client.
> A failed model would error in place without sinking the others."

## Act 3 — Reading the differences (2 min)

1. **Profile badges** — hover *Fastest*, *Most concise*: comparative,
   derived from real data, tooltips say exactly why.
2. **Metric explainers** — click the `?` on *cost* and *finish reason*:
   plain English, plus why it matters.
3. **The reasoning model's card** — open its hidden chain-of-thought.
   Note it's stored but never scored.
4. **Vote** a winner ★ with a one-line note. Then **Run judge**: the
   judge grades A/B/C anonymously at temperature 0, validated JSON —
   scores arrive without a refresh.

## Act 4 — What changed? (1 min)

Rerun the coding model with **temperature 0.2 → 1.2**. Show the side-by-
side before/after with the change chip (`temperature: 0.2 → 1.2`).

> "This is the fastest way to *feel* a parameter. No prompt engineering
> folklore — just the diff."

## Act 5 — The recommendation (1 min)

Scroll to the fit summary: best fit for Coding Assistant *with reasons
and caveats*, alternatives ("prefer when cost matters most"), tradeoffs,
and the production checklist. **Read the disclaimer aloud** — it's the
product's honesty: one comparison is a starting point, not a verdict.

## Act 6 — Breadth (1 min)

- **Recipes** — open *Strict JSON Extraction*: "this one checks JSON
  validity and schema compliance deterministically — measurable, not
  vibes." Mention the other five scenarios.
- **What We're Learning** — the experiment history cards (winner ★,
  params, archetype tags).
- **Insights** — per-model tendencies across everything saved; export
  CSV/JSONL in one click.

## Closer — under the hood (30s)

Open a response's **Technical details** drawer: exact Fireworks model ID,
request settings, API path, raw `fireworks-*` headers, TTFT, token usage.

> "Everything you saw is one AsyncOpenAI client against the
> Fireworks OpenAI-compatible endpoint, `max_retries=0` so latency is
> honest, per-model error isolation, and SQLite so every experiment is
> remembered. The catalog is one JSON file — it updates as fast as
> Fireworks ships models."

## If live calls fail

- Fall back to the pre-seeded runs in **What We're Learning** — every
  screen works identically on saved data.
- Error states are part of the demo: a model that errors shows its error
  in place while siblings finish. Say so.

## Sound bites (reuse freely)

- "A model lab, not a leaderboard — fit depends on the application."
- "Badges are comparative and explainable; nothing subjective is
  presented as fact."
- "The judge never sees model names — it grades A/B/C at temperature 0."
- "Parameters shift tendencies, not guarantees — the copy says exactly
  that."
