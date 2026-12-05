> **SUPERSEDED by [PLAN_V2.md](PLAN_V2.md) (5 Dec).** Keep this file only for the SIE capability table in §1 and the mock-data recipe in §4.

# Trip Munshi: 36-hour build plan

> One flow, done properly: **Hindi/Marathi voice note or slip photo → right trip (no ID) → contract-aware action with a confidence score → human approves → WhatsApp.**
> The scaffold already runs this end to end on fixtures (`make replay`, `make test`). Every hour from now on swaps a stub for the real thing without breaking the flow.

## 0. Assumptions (correct me; nothing below blocks on them)
| # | Question | Assumption used in this plan |
|---|---|---|
| 1 | Skills? | A = strongest Python/ML, B = strongest backend/logic, C = frontend + storytelling. All can run Python. |
| 2 | Languages we can record? | At least one person speaks Hindi and someone can do (or get) Marathi. If no Marathi speaker, C asks a friend for 6 clips over WhatsApp on hour 1. |
| 3 | Hours? | ~22 focused hours each, with a sleep gap between hour 16 and hour 22. |
| 4 | Twilio already set up? | No. A sets up the sandbox at hour 1 (about 20 min). The demo never depends on it. |
| 5 | Submission deadline / form? | Hour 36. I could not find the Luma page from here, so C pastes the form fields into `SUBMISSION.md` §1 at hour 1. |

## 1. What SIE actually offers (verified from superlinked.com/docs, sie-sdk source, 5 Dec 2026)
SDK: `pip install sie-sdk` → `SIEClient(base_url=None, api_key=...)`. Four primitives: **`encode`, `score`, `extract`, `generate`**, plus OpenAI-compatible `/v1/chat/completions` and `/v1/audio/transcriptions`. Serverless needs `SIE_API_KEY` (US-region key). Free credits: **unknown, ask the organisers**.

| Job in Trip Munshi | SIE call | Model (✅ = serverless) | Status |
|---|---|---|---|
| Voice note → text | `extract(model, Item(audio=path))` → `data` | ✅ `openai/whisper-large-v3-turbo` | Audio slot confirmed in the SDK source. Exact output keys **to verify** with one call. |
| Slip / receipt → text | `extract(model, Item(images=[{data,format}]))` → `entities[0].text` | ✅ `zai-org/GLM-OCR` (fallback ✅ `lightonai/LightOnOCR-2-1B`) | Documented |
| Hindi/Marathi → English | `generate(model, "<2en> ...")` | ✅ `google/madlad400-3b-mt`, ✅ `tencent/Hy-MT2-1.8B` | The prompt prefix is the model-card convention. **To verify** through SIE. |
| Message type | `extract(model, item, labels=[...])` → `classifications[{label,score}]` | ✅ `knowledgator/gliclass-instruct-large-v1.0` | Documented. **There is no multilingual GLiClass on serverless**, so we classify the English translation. |
| Field extraction (place, issue, party, amount) | `extract(model, item, labels=[...])` → `entities[{text,label,score}]` | ✅ `urchade/gliner_multi-v2.1` | Documented, scores 0..1 |
| Slip fields as JSON (should-have) | `extract(model, item, output_schema={...})` → `data` | ✅ `fastino/gliner2-large-v1` | Schema dialect **to verify** |
| Trip-matching rerank | `score(model, query, items, instruction=)` → `scores[{item_id,score,rank}]` | ✅ `Qwen/Qwen3-Reranker-0.6B` / `-4B` | Documented. Scores are logits; only their order matters. |
| Candidate embeddings (nice-to-have) | `encode(model, items, is_query=)` → `dense` | ✅ `BAAI/bge-m3` | Documented. Six trips don't need it. |
| Outbound guardrail | `generate(model, prompt)` | ✅ `ibm-granite/granite-guardian-3.0-2b` (also ✅ `Qwen/Qwen3Guard-Gen-4B`) | Used in SIE's own contract-review example. Prompt format **to verify**. |
| Yes/no decisions (optional) | `/v1/decisions` (OpenAI-Decisions style) | ✅ `fastino/GLiNER2.5-Decide` | Documented on the migrate page only. Skip unless we have time. |

**Honest language notes (from my own knowledge, not the SIE docs; check each with 5 of our own clips in hour 2):**
- **Whisper large-v3(-turbo):** usable for Hindi, **weak for Marathi** (high WER, sometimes writes Marathi in Hindi spelling). Turbo is a little worse than full large-v3 on low-resource languages. Hinglish code-switching is OK.
- **SenseVoice does not support Hindi or Marathi** (it covers zh/en/yue/ja/ko). **Parakeet-tdt-v3 covers European languages only.** Do not use either.
- **Qwen2-Audio:** Indic support is thin. Not worth the setup time.
- **Best Marathi option if Whisper fails:** AI4Bharat IndicWhisper / IndicConformer (open, Indian). It is not on SIE and is heavy to run locally, so it is a **should-have**, not a dependency.
- **PaddleOCR:** has a Devanagari model, but our slips are mostly Latin script and digits, so GLM-OCR on SIE is enough. PaddleOCR-VL is self-host only on SIE.
- **The mitigation that matters:** the demo runs on our own recorded clips. We measure CER on them and keep the munshi in the loop.

## 2. Roles: one owner per file, no shared files except `schemas.py`
| | **A: Ingestion & understanding** | **B: Trip brain & eval** | **C: Product, data & story** |
|---|---|---|---|
| Owns | `munshi/channels/*`, `munshi/understanding/*`, `munshi/adapters/sie.py`, `munshi/channels/sender.py`, `munshi/app.py` + `munshi/api/` (routes), Twilio | `munshi/brain/*`, `munshi/pipeline/processor.py`, `munshi/adapters/database.py`, `munshi/adapters/llm.py`, `eval/*`, `tests/*` | `data/seed/*`, `data/labels/*`, `data/media/*`, `dashboard/*`, `scripts/make_media.py`, `docs/SUBMISSION.md`, video, deck |
| Delivers | Real transcript, OCR text, type, language and fields, each with a score | Trip match with candidates, contract maths, actions, gate, drafts, accuracy numbers | 60 realistic messages with labels, a dashboard that sells it, the 3-minute video, the submission |
| Never touches | brain logic | dashboard / data | Python pipeline (except `stub_outputs.json`) |

`munshi/core/schemas.py` and `docs/CONTRACTS.md`: any change needs a ping in the team chat, in the same commit as the code.

## 3. Hour-by-hour (H = hours from kickoff)

### Member A: Ingestion & understanding
| H | Task | Est | Done when |
|---|---|---|---|
| 0–1 | Clone, `make install`, `make test` green. Get an SIE key. Create the Twilio sandbox and join it from 2 phones. | 1h | `make replay` prints 18 lines; the sandbox echoes a message |
| 1–3 | **SIE smoke script**: one real call per row of §1 table (STT, OCR, classify, NER, rerank, translate, guard). Fix the response parsing in `munshi/adapters/sie.py`. | 2h | `MUNSHI_MODE=live python -m scripts.replay` runs with no exceptions; cache files appear in `data/cache/` |
| 3–5 | Transcription on C's first 6 real clips (hi/mr/Hinglish). Try `language=` hints. Record CER per clip. | 2h | A CER table in the team chat, plus a decision: Whisper alone, or Whisper plus IndicWhisper fallback |
| 5–6 | **Checkpoint 1** with B and C | — | see §5 |
| 6–9 | OCR on C's slip photos. Regex-plus-OCR for gross/tare/net/slip no. Handle rotated and blurry images. | 3h | ≥90% field accuracy on slips in `make eval` |
| 9–12 | Twilio inbound: ngrok, webhook, media download (basic auth), voice note → pipeline → dashboard | 3h | Sending a voice note from a phone makes the card appear on the dashboard within 15 s |
| 12–16 | Classification tuning: label descriptions, translate-then-classify, keyword fallback merge. NER on both original and English text. | 4h | msg_type acc ≥ 85% on the full labelled set |
| 16–22 | *sleep* | | |
| 22–24 | Twilio outbound (`MUNSHI_SEND_MODE=twilio`) to joined phones. Approve → message arrives. | 2h | The approved Marathi warning shows on a real phone |
| 24–28 | Robustness: timeouts, retries, cache everything. Full `live` run over 60 messages, then commit `data/cache/`. | 4h | `MUNSHI_MODE=replay` with wifi off reproduces the whole day |
| 28–30 | **Checkpoint 3**, then fix only what it surfaces | 2h | |
| 30–36 | Support recording. Architecture diagram source. Freeze code at H33. | | |

### Member B: Trip brain & eval
| H | Task | Est | Done when |
|---|---|---|---|
| 0–1 | `make test`. Read `brain/*`. Run `make eval`. | 1h | Understands every line of `actions.py` |
| 1–4 | Matcher v1: tune feature weights on the seed set, add a "recent context" feature (the driver's last-known location) | 3h | trip_acc 100% on seed, 0 silent wrong trips |
| 4–6 | SIE rerank in the loop (needs A's smoke test). Calibrate the blend. Log the candidate list. | 2h | `method=heuristic+sie_rerank` in results |
| 5–6 | **Checkpoint 1** | — | |
| 6–10 | Contract engine edge cases plus tests: detention across midnight, the M17 recalculation, partial unload, a payment promise ("Monday tak") | 4h | `pytest` ≥ 12 tests green |
| 10–13 | Claude drafting live: language and tone per party, with guardrails (numbers must come from facts) and the guard model | 3h | 3 hero drafts read naturally to a native speaker (C or A checks) |
| 13–16 | **Claude-only baseline** (`eval/baseline_claude.py`) run on the seed set. Ablations: no-SIE (keywords plus heuristics only), no-rerank. | 3h | `eval/results/*.json` for 3 systems |
| 16–22 | *sleep* | | |
| 22–26 | Full eval on C's 60-message set. Fix the top 3 error classes. Tune the threshold for gate precision/recall. | 4h | Results table filled in `EVAL.md` |
| 26–28 | Cost table (SIE per-unit prices × usage, Claude tokens) | 2h | $/100 messages for both systems |
| 28–30 | **Checkpoint 3** | | |
| 30–36 | Results slide numbers. Freeze at H33. Judge Q&A prep. | | |

### Member C: Product, data & story
| H | Task | Est | Done when |
|---|---|---|---|
| 0–1 | Paste the hackathon form fields and deadline into `SUBMISSION.md`. Open `localhost:8000` and click through. | 1h | Dashboard shows 6 trips and the replayed feed |
| 1–3 | **Record the first 6 voice notes** (the 3 heroes plus 3 others) on a phone over WhatsApp: real noise, real speed. Hand them to A. | 2h | `data/media/audio/M03,M07,M10,M11,M14,M15.ogg` |
| 3–6 | Write the remaining messages to reach **60**, following the §4 data recipe. Add a label row for each. | 3h | `messages.json` 60 rows, `labels.json` 60 rows, `stub_outputs.json` covering every media message |
| 5–6 | **Checkpoint 1** | — | |
| 6–9 | Realistic slips and receipts: print the rendered slips, crumple them, photograph them on a dashboard or seat. Add 2 handwritten kachcha bills. | 3h | ≥8 photos in `data/media/images/` |
| 9–13 | Dashboard polish: hero-friendly layout, candidate bars, evidence thumbnails, Marathi/Hindi fonts, "why flagged" text | 4h | A stranger understands the screen in 10 s |
| 13–16 | Record the remaining voice notes (target 20 audio in total, ≥6 Marathi) | 3h | All audio paths exist |
| 16–22 | *sleep* | | |
| 22–25 | Demo script, then a dry run with A and B on `replay` mode | 3h | Hits 3:00 ±10 s |
| 25–28 | Deck (6 slides), architecture diagram, search-log slide | 3h | |
| 28–30 | **Checkpoint 3**. Record the video take 1. | | |
| 30–34 | Edit the video, subtitles in English, take 2 if needed | 4h | `demo.mp4` < 3:00 |
| 34–36 | Submit. Do the checklist in `SUBMISSION.md`. | 2h | Confirmation screenshot |

## 4. Mock-data recipe (C)
- **6 trips** (done in `world.json`). Make three of them **look alike**: T1, T3 and T4 all run Nashik→Dhule with MH15 trucks. Matching is only impressive if it's hard.
- **60 messages over one simulated day**, roughly: 20 voice (8 hi, 6 mr, 6 Hinglish), 12 photos (6 slips, 4 receipts, 2 junk/selfie), 28 text. Include 6 "hard" ones: an unknown sender, no place named, a driver using someone else's phone, the supervisor talking about another driver's truck (M11), mixed script, a typo'd truck number.
- **Expected-action mix:** about 8 outbound actions, about 6 that need a human, and the rest recorded.
- **Labels:** every row needs `language, msg_type, trip_id, action_type, fields`. Add `transcript` for audio (C types what was actually said) and `expected_amount_inr` where money is computed.
- Never reuse the same sentence twice. Drivers say "gaadi", "truck" and "MH15 wali", and each person has their own style.

## 5. Integration checkpoints
| When | Must work | Who demos |
|---|---|---|
| **H6** | Seed plus fixture replay on everyone's laptop. **One real SIE call of each type** succeeded and is cached. First 6 real voice notes transcribed with a CER number. Dashboard shows feed → queue → approve → outbox. | A shows SIE live, C clicks the dashboard |
| **H18** (before sleep) | **Hero (a) and hero (b) end to end in `live` mode** on real audio/photos: right trip, right action, Marathi/Hindi draft from Claude, numbers correct. Hero (c) routes to the human. Twilio inbound works from a phone. First eval table (munshi vs Claude-only) on the seed set. | B runs eval, A sends from a phone |
| **H30** | Full 60-message day in **`replay` mode with wifi OFF**. Eval table final. Video take 1 recorded. Submission draft filled. **Code freeze at H33**. | All three |

## 6. Dependency map
```
            schemas.py + CONTRACTS.md  (frozen at H1; changes need a ping)
                         |
   C: messages/labels/stub_outputs ──► A: real STT/OCR ──► B: matcher/actions ──► C: dashboard
          (H1 first 6 clips)          (H3 smoke test)      (works on fixtures from H0)
                         └──────────────► B: eval (needs labels; seed set is enough until H22)
```
| Blocked party | Waits on | Unblock early with |
|---|---|---|
| A (STT tuning) | C's real clips | C records 6 clips in H1–3. Until then, A tests on any Hindi YouTube clip. |
| B (rerank) | A's SIE smoke test | B works on heuristic features. `sie.rerank()` already exists; only parsing may change. |
| B (eval at scale) | C's 60 labels | The 18-message seed set plus labels already exists |
| C (dashboard) | real pipeline output | Fixture mode produces the exact same JSON shapes |
| Everyone (demo) | network | `replay` mode plus the committed `data/cache/` |

## 7. Cut-line (strict)
| Must-have (demo fails without it) | Should-have (do if on schedule at H18) | Drop if late (say "roadmap") |
|---|---|---|
| Simulator replay of a day; fixture and replay modes offline | Twilio **inbound** live from a phone | Twilio outbound to a real phone (show the outbox instead) |
| Real SIE STT + OCR + classify + NER + rerank, all cached | GLiNER2 schema extraction for slips | bge-m3 embeddings / vector search |
| Trip matching with a candidate list and confidence | Claude tie-breaker for close matches | IndicWhisper fallback for Marathi |
| Contract engine: detention, shortage vs slip, payment overdue, delay warning | Guard-model check on drafts | Decisions API, PII redaction |
| Approval queue: approve / edit / reject; nothing auto-sends | Recalculated detention (supersede) shown live | Voice reply / TTS (kokoro) |
| Hero a, b, c | Cost comparison table | Multi-operator / login / mobile UI |
| Eval table: munshi vs Claude-only on the labelled set | Ablation (no-SIE, no-rerank) | Fine-tuning anything |
| 3-minute video plus submission | Deck | |
