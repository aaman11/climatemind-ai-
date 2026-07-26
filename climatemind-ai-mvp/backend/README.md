# ClimateMind AI — Backend (Phase 2 MVP)

Scoped MVP for the Google DeepMind Accelerator: AI for the Planet (APAC).
Three agents, wired end-to-end and gated by verification — not a stub, a
working slice of the full platform described in the Phase 1 architecture doc.

## What's actually implemented

- **Research Agent** — retrieves real literature via the Semantic Scholar
  Graph API, then asks Gemini to synthesize *only* from what was retrieved.
- **Carbon Intelligence Agent** — computes Scope 1/2/3 emissions from
  structured line items using a deterministic calculator (`domain/carbon/`).
  The LLM never invents a number; it only narrates one already computed.
- **Verification Agent** — a hard gate. Every response passes through it;
  if evidence is missing or confidence is too low, the Writer says so
  instead of returning an unsupported answer.
- **LangGraph orchestrator** — planner routes to the agents a query actually
  needs (fan-out), both converge on verification (fan-in) before the writer
  runs. This graph shape means a future agent can't accidentally skip
  verification.

This has been tested end-to-end with fake/offline LLM and retrieval clients
(`tests/`) — the graph wiring, routing, and verification gate are proven
correct without needing a live Gemini key. Swap in real credentials and it
runs against live data with no code changes.

## Quickstart

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then set GEMINI_API_KEY
uvicorn app.main:app --reload
```

Health check: `GET http://localhost:8000/health`
Interactive docs: `http://localhost:8000/docs`

## Try the carbon calculator (no API key needed for this path's numbers —
the arithmetic is deterministic; only the narration needs Gemini)

```bash
curl -X POST http://localhost:8000/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is our Scope 2 and Scope 3 footprint this quarter?",
    "line_items": [
      {"category_key": "electricity_grid_avg_apac", "quantity": 42000, "label": "Q3 office electricity (kWh)"},
      {"category_key": "air_travel_long_haul", "quantity": 18000, "label": "Q3 business travel (passenger-km)"}
    ]
  }'
```

## Run tests

```bash
PYTHONPATH=. pytest tests/ -v
```

## Known gaps (honest, not hidden)

- **Emission factors are placeholders.** `domain/carbon/emission_factors.py`
  says so at the top of the file — replace with current-year DEFRA/EPA/Climate
  TRACE figures before any number here goes in front of a real ESG report.
  In the target architecture this table lives in Postgres, versioned by
  publication year, not hardcoded in source.
- **Planner is keyword-based**, not LLM intent classification — deliberately
  simple for this scope; swapping it is a contained change to `_plan()` in
  `graph/orchestrator.py`.
- **No auth, no persistence layer wired up yet** — `DATABASE_URL` is
  configured but nothing writes to it yet. That's Phase 3.
- **Climate Risk, Policy, ESG, Writer-as-report-generator agents** are
  architected in the Phase 1 doc but not built here — this MVP deliberately
  narrows to the two agents that produce the most checkable, demo-ready
  output for accelerator judges.
