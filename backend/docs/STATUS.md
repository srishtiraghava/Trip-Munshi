# Status (5 Dec 2026, before kickoff)

## 1. Done and tested (works on fixture data)
- **Whole pipeline runs end to end, offline.** `make test` (6 tests) and `make replay` (18 messages) pass. Code: `munshi/pipeline/processor.py`.
- **Contract maths:** detention, shortage vs slip, payment overdue, delay exposure. 5 unit tests. `munshi/brain/contracts.py`, `tests/test_contracts.py`.
- **Three hero scenarios** are produced correctly and checked in `tests/test_pipeline.py`:
  - **a:** brake fail near Dhule → trip T3 → Marathi warning.
  - **b:** "2 quintal short" → finds the earlier slip → Hindi dispute with the slip attached.
  - **c:** vague voice note → goes to the human.
- **Approval flow:** approve / edit / reject. A send can only happen after approval, and sending writes to `data/outbox.jsonl`. `munshi/app.py` + `munshi/api/`, `munshi/channels/sender.py`.
- **Dashboard:** trips, feed with candidate bars, approval queue. Now the Next.js app at `../frontend/` (the old static `dashboard/` was removed). The page loads; it has not been tried by a real user.
- **Twilio webhook route** accepts a form post and runs the pipeline. Tested with a fake form, not with Twilio.
- **Detention re-calculation:** a newer invoice supersedes the old one (M14 → M17).
- **Eval script** scores the pipeline against labels. `eval/run_eval.py`. Fixture score on 18 messages: right trip and right action on all 18.
- **Seed world:** 6 trips, 3 contracts, 15 parties, 18 messages, 18 labels. `data/seed/*`, `data/labels/labels.json`.

## 2. Stubbed (looks like it works but uses fake data)
- **Transcripts and OCR** come from `data/seed/stub_outputs.json`, which we typed ourselves. **There are no audio files** in `data/media/audio/`.
- **Message type** is decided by **keywords**, and **fields** by **regex** (`munshi/understanding/classify.py`, `munshi/understanding/extract.py`). The SIE calls are wired in but have never run.
- **Trip matching** uses hand-tuned rules (`brain/matcher.py`). The SIE rerank step has never run.
- **Drafts** come from **templates** (`brain/drafting.py`). Claude has never been called.
- **Slip and receipt photos** are plain rendered text images (`scripts/make_media.py`), not real photos.
- **Claude-only baseline** (`eval/baseline_claude.py`) is written but has never run.
- **Confidence numbers** are made-up formulas, not calibrated.

## 3. Unverified (marked "to verify" in code)
- **SIE audio:** what `extract()` with Whisper returns (`data` keys); whether the `/v1/audio/transcriptions` fallback works; the `language` option. `munshi/adapters/sie.py`
- **SIE guard model:** the prompt format for `granite-guardian` and how to read its answer (we guess "No" = safe).
- **SIE translate:** whether MADLAD accepts the `<2en>` prefix through `generate`.
- **SIE GLiNER2 schema mode:** the schema format.
- **SIE account:** free credits, cold-start time (docs say a minute or more), real latency per call.
- **Claude:** no call made yet (the structured-output call in `clients/llm.py` is untested).
- **Twilio:** sandbox number, join flow, media download auth, 24-hour window, trial limits, sending.
- **Python 3.14:** `sie-sdk`, `anthropic` and `twilio` install fine. Nothing beyond import has been tested.

## Honest view
The weakest part is that **nothing is intelligent yet**. Every "smart" step runs on keywords and regex over transcripts we wrote ourselves, so the 100% scores only show that our rules fit our own 18 messages. A judge would notice three things first:
1. The voice notes don't exist. There is nothing to play, so "Hindi voice note in" is not demonstrated.
2. Perfect accuracy on a tiny set we wrote ourselves looks rigged.
3. The queue flags too much. Only 29% of red items really need a human, so ordinary "left Malegaon" messages show up as warnings.

The first real SIE calls and real recordings will lower the numbers, and that's fine. The goal is real numbers on a hard, larger test set.


## Baseline (Gate 0) and Phase 2 progress
- Baseline fixture: `make test` 9 passed; `make eval` lang 94.4, msg_type 94.4, field 87.0, trip 100, action 100, human precision 28.6, recall 100, silent_wrong_trip 0.
- Phase 2 B done: `clock.py`, `brain/proactive.py`, `/api/tick`, `/api/clock`, `/api/money`, `value_inr`, `tests/test_proactive.py` (`make test` 13 passed).
- Blocked on humans/keys: SIE key, real recordings, Twilio, Phase 1 stress set.

## Language change: Marathi -> Punjabi (`pa`, Gurmukhi)
- Replaced `mr` with `pa` in schemas, `types.ts`, classifier (Gurmukhi script detection), drafting templates, seed world, labels, stub outputs and tests.
- Finding: `whisper-large-v3-turbo` accepts `language=pa` but returns Punjabi in Devanagari script (CER vs Gurmukhi labels ~0.35). The transcript is still understood, since translation to English works. Options: Claude/transliteration step to Gurmukhi, or score CER after script normalisation. Decision pending.

## Findings fixed
- Punjabi STT script: Whisper output (Devanagari) is rewritten to Gurmukhi by Claude (`_to_gurmukhi`), CER 0.35 -> 0.12.
- Classifier: keywords weighted 60/40 over SIE; slip/receipt labels down-weighted for non-image messages. M08, M14, M17 fixed.
- Live (18 msgs): lang 100, msg_type 100, trip 100, action 100, amount 100, silent_wrong_trip 0. Still weak: human_precision 14.3 (too many red flags), field_acc 82.6.

## Gate 1 progress: synthetic stress set (`python -m scripts.make_stress`)
- 168 messages / labels (18 seed + 150 synthetic), each label has `category`: normal 92, wrong_truck_no 12, other_phone 12, sarcasm 10, mixed_script 12, two_trucks 10, unknown_sender 10, junk 10. Labels are correct by construction (templates), not model output. Disclose as synthetic text; voice = TTS, slips = rendered.
- Fixes it forced: two trucks in one message -> never silently matched; shortage-claim matching prefers trips with a slip on file; Gurmukhi/Devanagari aliases for cargo/driver names; Punjabi shortage regex; confidence floor so weak+ambiguous matches go to a human; recalibrated classifier/matcher confidence.
- Result (168 msgs): fixture trip 100 / action 100 / msg_type 99.4 / silent_wrong_trip 0 / human recall 100 / human precision 47.8. Live: trip 100 / action 100 / msg_type 97.6 / silent_wrong 0 / precision 33.8. Replay reproduces live offline.
- Caveat: thresholds were tuned on this same set, so these numbers are optimistic; the held-out/real-data check is still open. Gate "at least half of red flags truly need a human" is met on fixture (47.8 ~ borderline) and NOT yet on live (33.8).

## Phase 2 frontend (dashboard v2) done
- Money counter (`/api/money`), clock pill + ⏰ +6h/+1d/+3d jump buttons (`/api/tick`), ⏰ badge on proactive cards, "Why this trip?" candidate panel, `value_inr` on cards.
- `next build`, `tsc`, `eslint` clean. Not yet done: Live-WhatsApp badge (needs `source=whatsapp_live`), 10-second stranger test, ui-ux-pro-max review.

## Phase 2 track A done
- `/webhook/twilio` acks instantly, processes in a background task; messages carry `source=whatsapp_live` (UI LIVE badge). Tests: `tests/test_webhook.py`.
- `scripts/warmup.py` wakes all models in parallel (first translate cold start ~47s -> run before demo).
- Parallelised: rerank prefetch alongside classify, Gurmukhi rewrite + translation together. Claude drafting capped at 4s then template.
- Measured (cold cache, live): Punjabi voice note M11 -> action card in 14.0s; warm 4.1s. Gate 2 "<15s" met, but with little margin (STT ~3-5s, Claude ~7s total). Still needs a real phone + ngrok test.


## Phase 3 built (synthetic data)
- Learning: `brain/learning.py`, `corrections` table, boosts/penalises trips at match time (bge-m3 similarity, token-overlap fallback offline). `python -m eval.learning_eval`: held-out trip accuracy 0% -> 100% after 10 corrections (synthetic scenario: three drivers on new phones; optimistic by design). Tests: `tests/test_learning.py`.
- Evidence pack: `munshi/pack.py`, `/api/actions/{id}/pack`, printable A4 page `frontend/app/pack/[actionId]` (@media print, Noto Sans Devanagari/Gurmukhi), button on dispute/invoice/payment cards.
- Outbound: Twilio failure falls back to `outbox.jsonl` (tested); UI shows Delivered vs Outbox; QR + join text panel.
- NOT verified (needs you): a real approved message arriving on a phone (set `MUNSHI_SEND_MODE=twilio`, `TWILIO_SANDBOX_JOIN_CODE`, join the sandbox); printing the pack in a browser to check Hindi/Punjabi glyphs; native-speaker review of hero drafts; first comparison numbers (Phase 4).

## Draft review (synthetic) and Twilio wiring
- `python -m eval.draft_review` (add `MUNSHI_MODE=live` for the Claude judge): 5 hero-style drafts (Punjabi breakdown, Hindi shortage, English detention, Punjabi payment, Hindi detention), template + Claude versions. Checks: right script only, every fact number present, sign-off, <=70 words, no markdown. Claude back-translates and scores fluency/politeness/faithfulness. Report: `eval/results/draft_review.md`.
- Real bugs it found and fixed: Devanagari danda in Punjabi templates; Claude writing a 24,850 kg weight as "₹24,850" (units now passed with facts + new gate guardrail "weight as money"); detention drafts lacked the rate; ISO dates; blunt imperatives in hi/pa/en templates.
- Result: all drafts pass deterministic checks; judge scores 4/5 fluency and politeness, faithfulness 3-5. Remaining 3/5 = judge wants invoice no./end time/payment details that are not in our facts. Left as is (adding them would mean inventing data). This is a model's opinion, not a native speaker; disclose that.
- Twilio: credentials verified (`python -m scripts.twilio_check`). `TWILIO_WHATSAPP_FROM` is normalised (the `++` typo is tolerated). Seed parties have fake numbers, so set `MUNSHI_DEMO_PHONE=+91<your joined phone>` and every approved send goes to your phone, prefixed with the intended recipient. Also set `MUNSHI_SEND_MODE=twilio` and `TWILIO_SANDBOX_JOIN_CODE`. Verify with `python -m scripts.twilio_check --send`.

## Twilio live send VERIFIED
- Root cause of the first failure: `TWILIO_WHATSAPP_FROM` pointed at the account's SMS number (`+12768811624`), which has no WhatsApp channel. The WhatsApp sandbox sender is `+14155238886`; `.env` fixed.
- Test message and the hero (a) Punjabi consignee warning (approved via `POST /api/actions/{id}/decision`) both delivered to the demo phone (status `read`). Fallback to outbox on failure is covered by `tests/test_pack.py`.
- Gate 3 left: print the evidence pack in a browser to check Hindi/Punjabi glyphs; comparison numbers come in Phase 4.

## Phase 4 (CP3) status
- Done: ablation switches, cost/latency metrics, `eval/compare.py` -> `eval/results/table.md` + `calibration.png`, `docs/EVAL.md` results + honest framing, architecture diagram (`docs/img/architecture.svg/.png`, linked from README), `data/cache/` (2.4 MB) committed-ready, `tests/test_replay_offline.py`.
- Offline replay proof: `MUNSHI_MODE=replay` with SIE/Claude/HTTP proxies pointed at a dead address -> all 168 predictions (incl. drafts) identical to the live run.
- Headline (synthetic, optimistic): Munshi trip 100% / 0 silent wrong / action 100% / ~₹11 per 100 msgs / ~2 s per msg; Claude-only trip 78.6% / 2 silent wrong / action 53.6% / amount 18.2% / ~₹167 per 100 msgs / ~6 s per msg.
- Not done (track C, human): demo script, search log, 6-slide PPT, judge Q&A; merge to main. Rerank shows no gain on this set (reported honestly).
