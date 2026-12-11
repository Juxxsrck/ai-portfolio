# AI Portfolio — practical LLM demos for business workflows

Small, production-minded demos built by **Justine Pulido** (backend engineer: Java/Spring, Node, Python, AWS).
Each demo runs **100% locally and free** with [Ollama](https://ollama.com) or with **Claude** via the Anthropic API — switch with one env var.

| Demo | What it does | Status |
|------|--------------|--------|
| [1. Ticket triage](#1-ticket-triage) | Classifies support tickets (category, urgency, sentiment), flags the ones that need a human and drafts a reply. API + web UI + CSV batch. | ✅ |
| 2. Chat with your PDFs (RAG) | Answers questions over your documents with page-level citations. | 🚧 |
| 3. Invoice extractor | PDF/photo invoice → validated JSON / spreadsheet row. | 🚧 |

## Quick start

```bash
# requirements: uv, and either Ollama (free) or an Anthropic API key
ollama pull qwen3:8b
uv sync
uv run uvicorn triage.app:app --reload     # http://localhost:8000
```

Use Claude instead of the local model:

```bash
export LLM_PROVIDER=claude ANTHROPIC_API_KEY=sk-ant-...
```

## 1. Ticket triage

- `POST /api/triage` — one ticket → structured JSON (validated with Pydantic, schema-constrained output on both providers).
- `POST /api/triage/batch` — upload a CSV with a `text` column, get it back with triage columns. Failed rows are reported, not dropped.
- `GET /` — minimal web UI. OpenAPI docs at `/docs`.
- Spanish and English tickets; the reply is written in the customer's language and never promises refunds or dates.

### Measured, not guessed

`uv run python -m triage.eval` scores the model on 16 hand-labeled tickets (`triage/data/labeled_tickets.csv`).

| Prompt version | Model | Category | Urgency (exact) | Urgency (±1 level) | Latency |
|---|---|---|---|---|---|
| v1 — no category definitions | qwen3:8b (local, M-series Mac) | 31% | 75% | 100% | 6.0 s |
| v2 — explicit category definitions | qwen3:8b (local, M-series Mac) | **100%** | **88%** | 100% | 6.0 s |

The one-paragraph prompt fix took category accuracy from 31% to 100% — that is why every demo here ships with an eval.

### Project layout

```
common/llm.py         provider-agnostic structured output (Ollama | Claude)
triage/schema.py      Pydantic models (the contract)
triage/service.py     prompt + business rules
triage/app.py         FastAPI endpoints
triage/eval.py        accuracy eval
tests/                API tests (LLM mocked)
```

```bash
uv run pytest -q
```
