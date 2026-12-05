# Trip Munshi

A digital clerk for small Indian truck operators. Drivers send Hindi/Marathi voice notes and slip photos on WhatsApp. Trip Munshi transcribes and reads them, **matches each one to the right trip without a trip ID**, applies the customer's contract, and drafts the right action (delay warning, detention invoice, shortage dispute, payment follow-up) with a **confidence score**. A human approves every send.

```
WhatsApp (Twilio) ─┐                  SIE: Whisper · GLM-OCR · MADLAD · GLiClass · GLiNER · Qwen3-Reranker · Granite Guardian
Simulator replay ──┴─► intake ─► transcribe/OCR ─► classify ─► extract ─► match trip ─► contract engine ─► draft (Claude) ─► gate ─► approval queue ─► send
```

## Quick start (no keys, no network)
```bash
python -m pip install -r requirements.txt
make test        # or: python -m pytest -q
make replay      # pushes the 18 seed messages through the pipeline, prints trip + action per message
make run         # http://localhost:8000 : dashboard (Replay day → approve actions)
make eval        # accuracy vs data/labels/labels.json
```
Windows without make: `./run.ps1 run`, `./run.ps1 replay`, etc.

## Modes (`MUNSHI_MODE` in `.env`)
| Mode | What happens |
|---|---|
| `fixture` (default) | No network. STT/OCR come from `data/seed/stub_outputs.json`; classification, extraction and matching use heuristics; drafts use templates. |
| `live` | Real SIE + Claude calls; every response is cached in `data/cache/`. |
| `replay` | Cache first, fixture fallback. **Use this for the demo**: offline and deterministic. |

## How SIE is used (and why)
| Capability | Model | Why it's needed |
|---|---|---|
| Speech-to-text | `openai/whisper-large-v3-turbo` | Voice notes are the main input |
| OCR | `zai-org/GLM-OCR` | Weighbridge slips, diesel/toll receipts |
| Translation | `google/madlad400-3b-mt` | Hindi/Marathi → English for the classifiers |
| Zero-shot classification | `knowledgator/gliclass-instruct-large-v1.0` | Message type, with scores used by the gate |
| Zero-shot NER | `urchade/gliner_multi-v2.1` | Places, issues, parties, amounts, with per-field scores |
| Rerank | `Qwen/Qwen3-Reranker-0.6B` | Message vs. "trip cards" for matching without an ID |
| Guardrail | `ibm-granite/granite-guardian-3.0-2b` | Safety check on every outbound draft |

Claude (`claude-opus-5-5`) writes the final messages and serves as the Claude-only baseline in `eval/`.

## Repo map
| Path | Owner | What |
|---|---|---|
| `munshi/ingest/`, `munshi/understand/`, `munshi/clients/sie.py`, `munshi/api.py`, `munshi/sender.py` | A | intake, STT, OCR, classify, extract, Twilio |
| `munshi/brain/`, `munshi/pipeline.py`, `munshi/db.py`, `munshi/clients/llm.py`, `eval/`, `tests/` | B | matching, contracts, actions, gate, drafting, eval |
| `data/`, `dashboard/`, `scripts/make_media.py` | C | mock world, messages, labels, media, UI |
| `docs/` | all | [STATUS](docs/STATUS.md) · [PLAN_V2](docs/PLAN_V2.md) · [SCOPE_V2](docs/SCOPE_V2.md) · [old PLAN](docs/PLAN.md) · [CONTRACTS](docs/CONTRACTS.md) · [EVAL](docs/EVAL.md) · [SUBMISSION](docs/SUBMISSION.md) · [RISKS](docs/RISKS.md) |

## Data disclosure
Trips, parties and contracts are synthetic. Voice notes are recorded by the team, and slips are rendered, printed and photographed. Nothing is ever sent without human approval.
