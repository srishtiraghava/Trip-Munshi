# Shared contracts

The source of truth is **`munshi/core/schemas.py`** (pydantic). This file is the readable copy. Change both in the same commit and ping the team.
All times are ISO-8601 with offset (`+05:30`). Money is INR (float). Weights are kg. Phones are E.164.

## Master data
**Party**: `{id, name, role: customer|consignee|driver|owner, phone, language: hi|mr|hinglish|en, tone: formal|warm, city}`

**Contract** (one per customer):
```json
{"id":"K-MAHA","customer_id":"P-MAHA","free_waiting_hours":24,"detention_rate_per_day":1500,
 "credit_days":21,"shortage_tolerance_pct":0.5,"late_grace_hours":12,"late_penalty_per_day":1000,"notes":"..."}
```
**Trip**:
```json
{"id":"T3","truck_no":"MH15JK9034","driver_id":"D-GANESH","customer_id":"P-MAHA","consignee_id":"P-MAHAJAN",
 "contract_id":"K-MAHA","origin":"Nashik","destination":"Jalgaon","route":["Nashik","Malegaon","Dhule","Jalgaon"],
 "cargo":"pomegranate","loaded_net_kg":null,"freight_inr":26000,"advance_inr":8000,
 "loaded_at":"2026-12-05T05:00:00+05:30","eta":"2026-12-05T18:00:00+05:30",
 "status":"loading|in_transit|at_unloading|delivered|closed","invoice_date":null,
 "events":[{"at":"...","kind":"loaded|location|breakdown|arrived|unloaded|delivered|paid","detail":"","source_message_id":null}]}
```

## Pipeline objects (in order)
| Object | Produced by | Key fields |
|---|---|---|
| **Message** | intake (A) | `id, channel: whatsapp\|simulator, sender_phone, received_at, kind: text\|audio\|image, text, media_path, media_content_type` |
| **Transcript** | `ingest.transcribe` (A) | `message_id, text` (original script), `text_en, language, confidence 0..1, engine` |
| **OCRResult** | `ingest.ocr` (A) | `message_id, text` (markdown), `confidence, engine` |
| **Classification** | `understand.classify` (A) | `message_id, msg_type, language, scores{label:score}, confidence, engine` |
| **ExtractedFields** | `understand.extract` (A) | `message_id, fields{key: {value, score, span}}, confidence, engine` |
| **MatchResult** | `brain.matcher` (B) | `message_id, trip_id\|null, confidence, candidates[{trip_id, score, reasons[]}], method` |
| **Action** | `brain.actions` (B) | see below |
| **ApprovalEvent** | API (A) on a click from the dashboard (C) | `action_id, decision: approve\|edit\|reject, edited_text, by, at, send_result` |
| **PipelineResult** | `pipeline.process` | all of the above plus `timings_ms, cost_usd, errors[]`, stored per message |

`msg_type` ∈ `status_update, breakdown_delay, arrival_unloading, weighbridge_slip, expense_receipt, shortage_claim, payment_query, other`

Canonical field keys: `location, truck_no, net_weight_kg, gross_weight_kg, tare_weight_kg, slip_no, amount_inr, expense_kind, shortage_kg, party_name, cargo, issue, person`

**Action**
```json
{"id":"A-1f3c9a2e","trip_id":"T3","message_id":"M11","type":"consignee_warning",
 "to_party_id":"P-MAHAJAN","to_phone":"+919000000023","language":"mr",
 "draft_text":"नमस्कार Mahajan Cold Storage, गाडी MH15JK9034 ...","amount_inr":null,"value_inr":null,"proactive":false,"dedupe_key":null,
 "evidence":[{"message_id":"M11","kind":"voice_note","summary":"धुले के पास गणेश की गाड़ी का ब्रेक फेल...","media_path":"data/media/audio/M11.ogg"},
             {"message_id":"M11","kind":"computed","summary":"ETA 05 Dec 18:00 -> 06 Dec 18:00, 24h late, penalty exposure INR 500"}],
 "confidence":0.78,"gate_reasons":[],"status":"pending_approval","created_at":"2026-12-05T11:30:00+05:30"}
```
- `type` ∈ `consignee_warning, detention_invoice, shortage_dispute, payment_followup, record_evidence, ask_human`
- `status` ∈ `pending_approval → approved|edited → sent|failed`, `rejected`, `recorded` (internal, nothing sent), `superseded` (replaced by a newer calculation)
- **Invariant: only `POST /api/actions/{id}/decision` can move an action to `sent`.**
- Gate rule: `confidence = min(input, type, trip[, fields for shortage])`. Any part below `MUNSHI_CONFIDENCE_THRESHOLD` (0.75), a near-tie between trips, or a failed guardrail adds a `gate_reasons` entry and puts the action at the top of the queue in red.

## Module function signatures (stable; implement behind them)
```python
ingest.intake.from_twilio(form: dict) -> Message
ingest.intake.from_simulator(d: dict) -> Message
ingest.transcribe.transcribe(msg) -> Transcript | None              # None if not audio
ingest.ocr.read_image(msg) -> OCRResult | None                      # None if not image
understand.classify.classify(msg, text, text_en=None) -> Classification
understand.extract.extract(msg, text, cls) -> ExtractedFields
brain.matcher.match(msg, text, fields, cls) -> MatchResult
brain.actions.propose(msg, text, cls, fields, match, input_conf) -> list[Action]
brain.contracts.detention(trip, contract, now) / shortage_check(...) / payment_status(...) / delay_exposure(...) -> dict
brain.drafting.draft(action_type, to_party, facts) -> (text, engine)
brain.gate.score(cls, fields, match, action_type, input_conf) -> (conf, reasons)
brain.gate.guardrails(action, facts) -> list[str]
pipeline.process(msg) -> PipelineResult
sender.send(action, text) -> str                                    # SID or "simulated"
adapters.sie.{transcribe, ocr, translate, classify, extract_entities, extract_schema, embed, rerank, guard}
adapters.llm.complete_json(system, user, schema, op, effort) -> dict | None
```
Rule: **every stage must return something valid even when its model call fails** (fixture or heuristic fallback). `pipeline.process` never raises.

## HTTP API (FastAPI, `munshi/app.py` + `munshi/api/`)
| Method | Path | Body / query | Returns |
|---|---|---|---|
| POST | `/webhook/twilio` | Twilio form (`MessageSid, From, Body, NumMedia, MediaUrl0, MediaContentType0`) | empty TwiML |
| POST | `/api/messages` | `Message` JSON | `PipelineResult` |
| POST | `/api/simulate/next` | `?file=` | next unprocessed `PipelineResult` or `{done:true}` |
| POST | `/api/simulate/replay` | `{file?, upto?}` | `{processed:[ids]}` |
| GET | `/api/trips` · `/api/parties` · `/api/feed` | — | lists |
| GET | `/api/actions` | `?status=pending_approval` | `Action[]` |
| POST | `/api/actions/{id}/decision` | `{decision, edited_text?, by?}` | `{action, event}`; 409 if not pending |
| POST | `/api/reset` | — | reseeds the DB |
| GET | `/api/health` | — | `{mode, send_mode, trips, messages}` |

## Planned in V2 (add to schemas.py when built; ping the team first)
- `Action.value_inr: float | None`: ₹ recovered or protected (B, money counter)
- `Action.source: "message" | "proactive"`: proactive actions have `message_id = "tick-<iso time>"` (B)
- `Trip.cargo_rate_per_kg: float`: used to value a shortage (C adds it to world.json)
- `Correction {id, action_id, kind: alias|trip_fix|wording, key_text, value, at}` (B, learning)
- Label row gets `category`: `normal | wrong_truck_no | other_phone | sarcasm | mixed_script | two_trucks | unknown_sender | junk` (C)
- New endpoints: `POST /api/tick?to=<iso>` and `GET /api/money` (B, `munshi/api/brain.py`); `GET /api/pack/{action_id}` (C, `munshi/api/product.py`)

## Files C owns that the code reads
- `data/seed/world.json`: parties, contracts, trips
- `data/seed/messages.json`: `Message[]` in time order (`media_path` relative to the repo root)
- `data/seed/stub_outputs.json`: `{message_id: {transcript, transcript_en, language} | {ocr} | {text_en}}`, the "perfect model" stand-in
- `data/labels/labels.json`: ground truth (schema in `EVAL.md`)


## Phase 2 additions
- `Action.value_inr` (INR at stake: detention amount, shortage kg x freight/kg, overdue balance), `Action.proactive`, `Action.dedupe_key` (`type:trip:day`).
- New `ActionType`s: `silent_truck_check`, `morning_brief` (internal, to owner).
- `GET /api/clock`, `POST /api/clock/reset`, `POST /api/tick?to=<ISO | +Nh | +Nd>` -> `{now, new_actions[]}` (idempotent).
- `GET /api/money` -> `{total_inr, count, by_type}`; counts only human-approved actions (`sent`/`approved`/`edited`).


## Phase 3 additions
- `Message.source` = `simulator | whatsapp_live`.
- `POST /api/actions/{id}/decision` body gains `correct_trip_id`; response gains `learned: ["phone"|"phrase+"|"phrase-"|"wording"]`.
- `GET /api/actions/{id}/pack` -> `{action, trip, to, customer, slip_media, timeline, clause, calculation[], draft, reported_by, disclaimer}`.
- `GET /api/product/whatsapp` -> `{number, join_text, configured, link}`; `GET /api/product/whatsapp/qr.svg`. Set `TWILIO_SANDBOX_JOIN_CODE` in `.env`.
- DB table `corrections(kind phone|phrase|wording, key, body)`; `brain/learning.py`.
