# Trip Munshi

A digital clerk for small Indian truck operators. Drivers send Hindi/Punjabi voice
notes and slip photos on WhatsApp. Trip Munshi transcribes and reads them, **matches
each one to the right trip without a trip ID**, applies the customer's contract,
and drafts the right action (delay warning, detention invoice, shortage dispute,
payment follow-up) with a **confidence score**. A human approves every send.

```
WhatsApp (Twilio) ─┐                  SIE: Whisper · GLM-OCR · MADLAD · GLiClass · GLiNER · Qwen3-Reranker · Granite Guardian
Simulator replay ──┴─► intake ─► transcribe/OCR ─► classify ─► extract ─► match trip ─► contract engine ─► draft (Claude) ─► gate ─► approval queue ─► send
```

![Architecture](docs/img/architecture.svg)

Source: [`docs/img/architecture.svg`](docs/img/architecture.svg) (PNG alongside). Offline demo: `MUNSHI_MODE=replay` reads the committed `backend/data/cache/`.

## Repository layout

```
.
├── backend/     FastAPI app + Python pipeline, data, tests, eval, docs
└── frontend/    Next.js + TypeScript dashboard (Bun)
```

There is no authentication: both apps expose a single internal operator view.

| Directory | Stack | Dev server |
|---|---|---|
| `backend/` | Python, FastAPI, SQLite | `http://localhost:8000` |
| `frontend/` | Next.js (App Router), TypeScript, Bun | `http://localhost:3000` |

`CLAUDE.md` at the repo root is the only agent guide. See it for detailed commands.

## Quick start

```bash
# backend — one terminal
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
make run        # http://localhost:8000 (seed + API)
make test       # pytest

# frontend — second terminal
cd frontend
bun install
bun run dev     # http://localhost:3000, proxies /api and /media to the backend
```

From the repo root: `make install` installs both, `make backend` and
`make frontend` start the two dev servers, `make test` / `make replay` / `make eval`
delegate to the backend. Windows: `backend/run.ps1` mirrors the backend Makefile.

Offline demo (no keys, no network): `cd backend && make replay` pushes the 18 seed
messages through the pipeline, then use the dashboard's **Next message** /
**Replay day** buttons and approve actions.

## Modes (`MUNSHI_MODE` in `backend/.env`)

| Mode | What happens |
|---|---|
| `fixture` (default) | No network. STT/OCR come from `data/seed/stub_outputs.json`; classification, extraction and matching use heuristics; drafts use templates. |
| `live` | Real SIE + Claude calls; every response is cached in `backend/data/cache/`. |
| `replay` | Cache first, fixture fallback. **Use this for the demo**: offline and deterministic. |

## How SIE is used (and why)

| Capability | Model | Why it's needed |
|---|---|---|
| Speech-to-text | `openai/whisper-large-v3-turbo` | Voice notes are the main input |
| OCR | `zai-org/GLM-OCR` | Weighbridge slips, diesel/toll receipts |
| Translation | `google/madlad400-3b-mt` | Hindi/Punjabi → English for the classifiers |
| Zero-shot classification | `knowledgator/gliclass-instruct-large-v1.0` | Message type, with scores used by the gate |
| Zero-shot NER | `urchade/gliner_multi-v2.1` | Places, issues, parties, amounts, with per-field scores |
| Rerank | `Qwen/Qwen3-Reranker-0.6B` | Message vs. "trip cards" for matching without an ID |
| Guardrail | `ibm-granite/granite-guardian-3.0-2b` | Safety check on every outbound draft |

Claude (`claude-opus-5-5`) writes the final messages and serves as the Claude-only
baseline in `backend/eval/`.

## API ↔ UI

The Next.js app calls the FastAPI JSON API through same-origin rewrites:
`GET /api/health|/api/trips|/api/parties|/api/feed|/api/actions`,
`POST /api/messages|/api/simulate/next|/api/simulate/replay|/api/reset`,
`POST /api/actions/{id}/decision`, and `POST /webhook/twilio`.
Image files are served by the backend at `/media/...`.
For a separately hosted frontend, set `CORS_ORIGINS` in `backend/.env` and
`NEXT_PUBLIC_API_BASE_URL` in `frontend/.env.local`.

## Backend map

| Path | What |
|---|---|
| `backend/munshi/app.py`, `api/`, `channels/`, `understanding/` | app factory, one router per resource, WhatsApp in/out, STT/OCR, classify, extract |
| `backend/munshi/brain/`, `pipeline/`, `adapters/`, `core/`, `eval/`, `tests/` | matching, contracts, actions, gate, drafting, orchestration, SIE/Claude/SQLite/cache, shared contracts, eval |
| `backend/data/`, `scripts/make_media.py` | mock world, messages, labels, media |
| `backend/docs/` | [STATUS](backend/docs/STATUS.md) · [PLAN_V2](backend/docs/PLAN_V2.md) · [SCOPE_V2](backend/docs/SCOPE_V2.md) · [old PLAN](backend/docs/PLAN.md) · [CONTRACTS](backend/docs/CONTRACTS.md) · [EVAL](backend/docs/EVAL.md) · [SUBMISSION](backend/docs/SUBMISSION.md) · [RISKS](backend/docs/RISKS.md) |

## Data disclosure

Trips, parties and contracts are synthetic. Voice notes are recorded by the team,
and slips are rendered, printed and photographed. Nothing is ever sent without
human approval.
