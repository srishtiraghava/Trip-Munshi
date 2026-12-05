# Trip Munshi — repository guide

Two top-level directories only:

```
backend/    FastAPI + Python pipeline (data, scripts, tests, eval, docs)
frontend/   Next.js (App Router) + TypeScript UI, managed with Bun
```

There is **no authentication** in this app. Do not add login/session middleware,
tokens, or user accounts. The dashboard is a single internal operator view.

## Backend (`backend/`)

Run every backend command **from `backend/`** — `munshi/config.py` sets `ROOT`
to that directory, so seed/media/db paths are relative to it.

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # once
pip install -r requirements.txt
make run       # seed + uvicorn munshi.api:app on http://localhost:8000
make test      # pytest
make replay    # push the 18 seed messages through the pipeline
make eval      # accuracy vs data/labels/labels.json
```

Layout:

| Path | What |
|---|---|
| `munshi/api.py` | FastAPI app (health, messages, replay, trips/parties/feed/actions, approval decisions, reset). CORS allows the Next.js origin. |
| `main.py` | Thin `uvicorn main:app` entry point. |
| `munshi/config.py` | `.env` settings and all path roots. |
| `munshi/schemas.py` | Pydantic contracts — mirror changes in `frontend/lib/types.ts`. |
| `munshi/{ingest,understand,brain,clients}/` | STT/OCR → classify/extract → match/contract/actions/gate → LLM/Twilio clients. |
| `munshi/{pipeline,db,sender,fixtures}.py` | Orchestration, SQLite state, outbound sends, fixture stubs. |
| `data/` | Seed world/messages, labels, media, cache, SQLite DB. |
| `scripts/` | `seed`, `replay`, `make_media`. |
| `tests/`, `eval/`, `docs/` | Pytest suites, scoring harness, design docs. |

Modes (`MUNSHI_MODE` in `.env`): `fixture` (offline stubs, default), `live`
(real SIE/Claude/Twilio, cached), `replay` (cache first, fixture fallback — demo
default). Nothing is ever sent without a human decision through
`POST /api/actions/{id}/decision`.

## Frontend (`frontend/`)

Managed with **Bun** (`bun install`, `bun run …`), not npm/yarn.

```bash
cd frontend
bun install
bun run dev        # http://localhost:3000
bun run build      # production build
bun run typecheck  # tsc --noEmit
bun run lint       # eslint
```

Layout:

| Path | What |
|---|---|
| `app/page.tsx`, `app/layout.tsx`, `app/globals.css` | App Router entry, metadata, shared styles. |
| `components/Dashboard.tsx` | Client component: trips, WhatsApp feed, approval queue, replay controls; polls the API every 4s. |
| `lib/api.ts` | Fetch wrapper for the FastAPI JSON API. |
| `lib/types.ts` | TypeScript mirror of the backend Pydantic schemas. |
| `next.config.ts` | Dev rewrites: `/api/*` and `/media/*` → FastAPI (`BACKEND_URL`, default `http://localhost:8000`). |

The browser calls same-origin paths by default. If `NEXT_PUBLIC_API_BASE_URL`
is set, requests go straight to that host, which must be listed in the
backend's `CORS_ORIGINS`. Media paths returned as `data/media/...` are served by
the backend under `/media/...` (see `mediaUrl` in the dashboard component).

## Working rules

- Keep the repo at two top-level app directories; the legacy static
  `dashboard/` (plain HTML/CSS/JS) was removed — the UI lives in `frontend/`.
- The FastAPI app serves JSON and `/media` only; it does not serve HTML.
- Update `frontend/lib/types.ts` whenever a Pydantic schema in
  `munshi/schemas.py` changes.
- Prefer `bun` for all frontend dependency and script commands.
- Keep all data paths under `backend/`; never point `config.ROOT` at the repo root.
