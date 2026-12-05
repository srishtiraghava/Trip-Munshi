# Trip Munshi — backend

FastAPI + Python pipeline. See the [root README](../README.md) for the product story and the [repository guide](../CLAUDE.md) for commands.

Run everything from this directory: `make test`, `make replay`, `make eval`, `make run`.

## Package layout

```
munshi/
├── app.py            ASGI app factory (CORS, media mount, router wiring)
├── api/              HTTP transport: one router per resource; brain.py + product.py are extension points
├── core/             settings, shared Pydantic contracts, logging
├── pipeline/         orchestration: one message -> one PipelineResult
├── channels/         WhatsApp intake/send, STT, OCR            (Member A)
├── understanding/    message type, language, field extraction (Member A)
├── brain/            matching, contract maths, drafting, gates (Member B)
├── adapters/         SIE, Claude, SQLite, disk cache           (external I/O only)
└── fixtures.py       offline stub transcripts / OCR text
```

Rule: **adapters translate, domain layers decide, API only transports.** A message flows
`api -> pipeline -> channels -> understanding -> brain -> adapters (db/send)`.

`munshi/core/schemas.py` is the shared data contract; mirror any change in
`frontend/lib/types.ts` and `docs/CONTRACTS.md`.
