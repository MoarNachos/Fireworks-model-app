# 🎆 Model Discovery Lab — Powered by Fireworks

A local, consumer-friendly lab for **understanding how AI models actually
behave** — and which one fits your application. Pick what you're building,
watch 2–4 Fireworks Serverless models answer the same prompt in parallel,
see plain-English profiles of each response, and get an honest,
heuristic-based fit recommendation — all persisted in SQLite.

Built as a Fireworks AI interview demo: deep Serverless inference usage,
real product workflow thinking, and enterprise tech made approachable.

**Stack:** React 19 + TypeScript + Vite · FastAPI (async) · SQLite ·
OpenAI Python SDK (AsyncOpenAI) · Pydantic.

## Quickstart

```bash
python3.12 -m venv .venv          # any Python >= 3.12 works
.venv/bin/pip install -r requirements.txt
cp .env.example .env              # add your FIREWORKS_API_KEY

cd web && npm install && npm run build && cd ..   # one-time frontend build

.venv/bin/uvicorn server.main:app --port 8000
# open http://localhost:8000  (API + built React app, single process)
```

**Dev mode** (hot-reloading frontend):

```bash
.venv/bin/uvicorn server.main:app --reload --port 8000   # terminal 1
cd web && npm run dev                                    # terminal 2 → http://localhost:5173
```

Tests: `.venv/bin/python -m pytest tests/ -v`

## The product journey

1. **Explore Models** (`/`) — guided flow: *what are you building?* → pick
   an application archetype (coding assistant, customer support, structured
   extraction, …), each explained in plain English.
2. **Pick your models** — rich profiles (provider, description, context
   window, capabilities, strengths, tradeoffs) from the configurable
   `models.json` catalog; "good fit" hints come from the archetype.
3. **Prompt & settings** — temperature, top-p, max tokens, and system
   instructions, each with plain-English teaching copy.
4. **Compare** (`/compare/:id`) — live per-model progress (who's
   generating, elapsed time, per-model errors), then answers side by side
   with comparative **profile badges** (Fastest, Most concise, Judge
   favorite…), metric explainers, voting, an optional anonymized LLM judge,
   a **What changed?** single-model rerun with setting overrides, and a
   technical-details drawer (exact Fireworks model ID, request settings,
   raw headers, token metrics).
5. **Fit summary** — a per-archetype weighted heuristic says which model
   fit best, why, what you'd trade off, alternatives for speed/cost/
   quality, and what to test before production. It never declares a
   universal winner and always shows its disclaimer.

Also: **Recipes** (`/recipes`) — six curated runnable scenarios with
deterministic checks; **Model Catalog** (`/models`); **What We're
Learning** (`/history`) — visual experiment history; **Insights**
(`/insights`) — aggregates, trends, CSV/JSONL export; **Quick Compare**
(`/compose`) and **Test Cases** (`/test-cases`) for power users.

## Architecture

```
server/                     FastAPI backend (single event loop)
├── main.py                 app factory, CORS, lifespan (init_db + migrate +
│                           orphan cleanup), serves web/dist when built
├── runner.py               RunManager: runs execute as asyncio background
│                           tasks; status/progress persisted to SQLite
├── fireworks_client.py     AsyncOpenAI wrapper — max_retries=0, per-model
│                           error capture, Fireworks perf headers (TTFT)
├── archetypes.py           8 application archetypes + recommender weights
├── recipes.py/.json        6 curated recipes (loader + data)
├── profiles.py             comparative response badges (pure functions)
├── recommender.py          per-archetype fit heuristic (pure functions)
├── database.py             stdlib sqlite3, short-lived connections
├── database_migration.py   idempotent ALTER TABLE for older DBs
├── schemas.py              Pydantic domain models
├── schemas_api.py          API request/response contract
├── evaluators/
│   ├── deterministic.py    pure (response, testcase) → 0–10 scores
│   └── llm_judge.py        anonymized shuffled A/B/C candidates,
│                           temperature 0, Pydantic-validated JSON verdicts
└── routes/                 models · runs · ratings · judge · results ·
                            test_cases · archetypes · recipes · recommendations

web/src
├── pages/                  Explore · Compare · Recipes · ModelCatalog ·
│                           History · Results (Insights) · Compose · TestCases
├── components/             glass design-system consumers (selector, cards,
│                           progress roster, drawers, badges, summaries…)
├── styles/                 tokens (dark+light) · base · glass · components · pages
├── lib/                    format helpers, badge + explanation copy
└── theme.tsx               dark-first ThemeProvider (localStorage)
```

### How the Fireworks integration works

- One shared `FireworksClient` (AsyncOpenAI, base URL
  `https://api.fireworks.ai/inference/v1`, `max_retries=0`).
- Each selected model gets **one independent request**; compare runs fire
  them concurrently with `asyncio.gather`. `with_raw_response` captures
  Fireworks `fireworks-*` headers (TTFT when reported), token usage, and
  finish reason; latency is app-observed wall time.
- Every per-model failure is captured as a row-level error — one bad model
  never fails a comparison. Timeouts are per-request (default 120s).
- Estimated cost = token usage × per-model prices from `models.json`
  (shown as n/a when pricing isn't configured; never invented).
- The optional judge is a Fireworks-hosted model: candidates are shuffled
  and anonymized (A/B/C), temperature 0, and output must validate against
  `JudgeVerdict` (six 0–10 dimensions + reason) — invalid output surfaces
  as a non-fatal `judge:` error, never silently accepted.
- The API key lives only in `.env` server-side; it is never sent to the
  browser or logged.

### Request lifecycle

1. Explore/Recipes POSTs `/api/runs` (or `/api/recipes/{id}/run`) → `202` +
   `RunStatus`; the run executes as a background asyncio task.
2. ComparePage **polls** `/api/runs/{id}/detail` — progress is written to
   SQLite as each model answers, so a refresh loses nothing. On server
   restart, orphaned `running` runs are marked `failed`.
3. Response-profile badges (`server/profiles.py`) are computed per run
   from real response data — comparative, explainable, error-aware.
4. The recommendation (`server/recommender.py`) combines quality
   (judge/deterministic), speed, cost, and consistency with the
   archetype's weight profile. Unmeasured dimensions stay neutral and are
   flagged as caveats — never faked.

## API surface (all under `/api`)

| Endpoint | Purpose |
|---|---|
| `GET /models` | model catalog + profiles + prices from models.json |
| `GET /archetypes` | 8 application archetypes + weight profiles |
| `GET /recipes` · `POST /recipes/{id}/run` | curated scenarios, seeded + run (202) |
| `POST /runs` · `GET /runs` · `GET /runs/{id}` · `GET /runs/{id}/detail` | create (202), history (with winners), poll, full detail + badges |
| `POST /runs/{id}/rerun` · `GET /runs/{id}/reruns` | what-changed single-model rerun (202), linked children |
| `GET /runs/{id}/recommendation` | heuristic fit summary |
| `POST /responses/{id}/rating` | thumbs_up / thumbs_down / note / winner |
| `POST /runs/{id}/judge` | trigger judge on a completed run (202) |
| `GET /results/aggregate` · `/results/trends` · `/results/categories` | aggregates, daily time series, filter values |
| `GET /results/export/csv` · `/results/export/jsonl` | downloads |
| `GET/POST/PUT/DELETE /test-cases[/{id}]` | eval-set CRUD |

## Configuring the catalog

`models.json` is the model catalog: copy exact IDs from the
[Fireworks Model Library](https://app.fireworks.ai/models) and fill
profile fields (provider, description, context_window, capabilities,
strengths, tradeoffs) only with facts you've verified — empty is better
than invented. Prices are per 1M tokens; `null` shows cost as n/a;
`pricing_verified` flags confirmed prices. Non-Kimi entries currently ship
unverified — see the file's `_readme`.

`server/recipes.json` holds the six recipes; each seeds an idempotent
test case so deterministic checks and the judge work out of the box.

## Design system

Apple-inspired liquid glass: translucent surfaces with backdrop blur,
specular borders, ambient gradients, layered depth, restrained motion
(`prefers-reduced-motion` honored). Tokens live in
`web/src/styles/tokens.css` for **dark (default) and light** themes,
toggled in the sidebar and persisted to localStorage. No UI framework —
small, reusable components only.

## Security & reliability

- API key server-side only (`.env`, gitignored, python-dotenv).
- `max_retries=0` — no silent retries; `retry_count` is displayed.
- Per-model error isolation; run-level failures mark the run failed.
- Single uvicorn worker (SQLite file DB).
- Tests mock the Fireworks client — no network in CI.

## Notes & assumptions

- Kimi K3 is a reasoning model: chain-of-thought arrives in
  `reasoning_content` (stored, viewable, never scored) — budget
  `max_tokens` generously (default 8192).
- All evaluator scores normalized to 0–10 to match the judge's scale.
- Non-streaming responses: latency is total request time; TTFT only when
  Fireworks reports it via headers.
- Example content (recipes, archetypes) is clearly ours; every comparison
  result is a live Fireworks response — no mock data in the product flow.

## Phase 2 ideas (not implemented)

- Fireworks Evaluation Jobs and Batch API for large matrices (the JSONL
  export already carries everything a dataset upload would need).
- Streaming responses for live token-by-token compare.
- Packaging `evaluators/deterministic.py` as Fireworks custom evaluators.
