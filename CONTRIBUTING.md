# Contributing

Read [`CLAUDE.md`](CLAUDE.md) for exact commands and [`backend/docs/PLAN_V2.md`](backend/docs/PLAN_V2.md) for the 36-hour plan and ownership. The short version:

## Two apps, two package managers

- **Backend** — everything runs from `backend/` (`munshi/core/config.py` resolves all data paths from there). `make install`, `make test`, `make replay`, `make eval`, `make run`. Python deps are declared once in `backend/pyproject.toml`; `requirements.txt` just installs the package with its `dev` and `live` extras.
- **Frontend** — Bun only (`bun install`, `bun run dev|build|typecheck|lint`). No npm/yarn.

## Branch discipline

Work on `a-channels`, `b-brain` or `c-product`. Merge into `main` only at a checkpoint and only with `make test` green; pull `main` back into your branch after each merge. Never edit another member's files without asking.

## Layering rule

```
api (transport) → pipeline (orchestration) → channels/understanding/brain (decisions) → adapters (I/O)
```

- **No business logic in routers.** Put endpoints in the router your team owns: `munshi/api/brain.py` (B), `munshi/api/product.py` (C); both are already wired into `munshi/api/__init__.py`.
- **No network calls outside `munshi/adapters/`.** Every external call goes through the disk cache so `replay` mode stays offline.
- **Every stage degrades safely** — a model failure becomes an `ask_human` action, never a crashed demo.

## Contract changes need three edits

`munshi/core/schemas.py` is the single source of truth. Changing a field means updating `backend/docs/CONTRACTS.md`, `frontend/lib/types.ts`, and pinging the team in the same commit.

## Test gate

Add a test with every change and run `make test` from `backend/`. Fixture mode must always work with no network, no keys, no audio files. The demo default is `MUNSHI_MODE=replay` (cache first, fixture fallback); nothing is ever sent without a human decision at `POST /api/actions/{id}/decision`.
