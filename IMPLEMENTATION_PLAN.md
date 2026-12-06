# Trip Munshi: Phase-wise Implementation Plan (from `backend/docs/PLAN_V2.md`)

Excludes: screen recording, video edit, and any video-related submission work.

Adjustments to V2 for the current repo:
- The legacy `dashboard/` no longer exists. All "dashboard" work goes in `frontend/` (Next.js, Bun). The evidence pack page becomes `frontend/app/pack/[actionId]/page.tsx`.
- No auth anywhere. Nothing is sent without `POST /api/actions/{id}/decision`.
- Every schema change in `munshi/core/schemas.py` is mirrored in `frontend/lib/types.ts` and `docs/CONTRACTS.md`.
- Backend commands run from `backend/`. Fixture mode must work offline at every gate.
- Tracks: **A** = channels/understanding, **B** = brain/eval, **C** = product/data/frontend.

**Universal gate (applies to every phase):** `make test` green, `make eval` runs, `bun run typecheck && bun run lint` clean, `MUNSHI_MODE=fixture` works with no network, and no regression on the 3 hero messages.

---

## Phase 0: Baseline and Kickoff (H0–2)

| Track | Tasks |
|---|---|
| A | Create the US-region SIE key and put it in `.env`. Write `scripts/sie_smoke.py`, which calls every function in `adapters/sie.py` once and prints the raw result. Start the Twilio sandbox signup. |
| B | Run `make test` and `make eval` to record baseline numbers in `docs/STATUS.md`. Confirm Claude works with one live `adapters/llm.py` call. Sketch the `clock.py` and `brain/proactive.py` signatures. |
| C | Record 6 hero voice notes (M03, M07, M10, M11, M14, M15) on a real phone. Update `labels.json` transcripts to what was actually said. Paste the form fields into `docs/SUBMISSION.md`. |

**Gate 0**
- [ ] Baseline test and eval numbers are written down.
- [ ] Both `api/brain.py` and `api/product.py` are wired in.
- [ ] A SIE key works in live mode.
- [ ] 6 `.ogg` files are in `data/media/audio/`.
- [ ] Proactive and clock signatures are agreed in chat.

---

## Phase 1: Real Inputs and Matching Foundation (H2–8) → **CP1**

**A: Real SIE, voice, photos**
1. Fix response parsing in `adapters/sie.py` until each model returns real output. Cache the results in `data/cache/`.
2. Transcribe C's recordings. Write a script that computes CER per language against `labels.json`, and test the `language` hint. Decide how to handle Marathi (hint, fallback, or lower confidence).
3. OCR C's slip photos. Add regexes for gross, tare, net and slip no. in `understanding/extract.py`.

**B: Matching**
1. Add "driver's last known place" and "trip stage" features to `brain/matcher.py`.
2. Reduce false red flags on routine status updates in `brain/gate.py`. Never let a silent wrong trip through.
3. Enable SIE rerank once A's smoke test passes, behind a config flag.
4. Wire up live Claude drafting with per-party language and tone. Keep the numbers check on, and keep the template fallback for when Claude is down.

**C: Stress set**
1. Generate 130+ more messages and labels, covering the hard-case categories: wrong truck number, someone else's phone, sarcasm, mixed script, two trucks in one message, unknown sender, junk photo.
2. Add a `category` field to each label, and extend `schemas.py` and `types.ts` if needed.
3. Hand-verify every label.
4. Record about 30 real voice notes. Photograph about 20 real slips: printed, crumpled, in a truck or on a desk, plus 2 handwritten bills.

**Gate 1 (CP1)**
- [ ] SIE calls return real data and are cached.
- [ ] A CER table is posted, with a Marathi decision.
- [ ] Slip field accuracy is ≥90% on real photos.
- [ ] `messages.json` and `labels.json` have 150+ rows each, with `category`.
- [ ] Eval shows no silent wrong trips, and at least half of red flags truly need a human.
- [ ] All 3 heroes still pass.

---

## Phase 2: Proactive Agent, Money, Live Channel (H8–16)

**B**
1. Create `munshi/clock.py` with a simulated now, `get_now()`, `set_now()`, and `reset()`.
2. Create `brain/proactive.py`, where `run_tick(now)` returns new Actions. Cases: detention started, payment due tomorrow or overdue, truck silent for 6h, and the owner's daily morning brief. Dedupe by a stable key (type + trip + day).
3. Add `POST /api/tick?to=...` in `api/brain.py`. Also add `GET /api/clock`.
4. Add `value_inr` to Action (detention amount, shortage kg × cargo rate, overdue balance). Add `GET /api/money`, which sums approved actions only. Update the schema, `types.ts` and `CONTRACTS.md`.
5. Tests: clock jumps create cards, ticks are idempotent, and money changes only on approve.

**A**
1. Make `/webhook/twilio` download media with basic auth and process it in a background task, so Twilio gets a fast reply.
2. Set up ngrok, and set the message `source=whatsapp_live` so the UI can badge it.
3. Write `scripts/warmup.py`, which calls every model in parallel. Parallelise STT, OCR and embedding calls inside the pipeline.
4. Classification on real text: translate, classify, then merge with the keyword fallback.

**C: Frontend dashboard v2**
1. Money counter at the top, calling `/api/money` (big projector-readable type).
2. "Why this trip?" panel: click a card to show candidate trips with scores and reasons.
3. Proactive cards with a ⏰ badge.
4. Clock "jump" button calling `/api/tick`.
5. Live WhatsApp badge.
6. Use the `ui-ux-pro-max` skill for the review. Test that a stranger understands the screen in 10 seconds.

**Gate 2**
- [ ] Jumping the clock makes new cards appear, with no duplicates on a repeat tick.
- [ ] The money total changes on approve and does not change on reject.
- [ ] A voice note from a real phone appears on the board in under 15 s.
- [ ] The first message after warmup takes under 15 s.
- [ ] Message-type accuracy is ≥85% on the stress set.
- [ ] Frontend types match the backend, and the build passes.

---

## Phase 3: Learning, Evidence Pack, Outbound (H11–21) → **CP2**

**B: Learning from the munshi** (`brain/learning.py`)
1. Add a `corrections` table in `adapters/database.py`. Store phone → driver, phrase → trip, and preferred wording whenever a decision is an edit or reject.
2. At match time, embed the message with SIE `bge-m3`, find similar corrections, then boost or penalise candidate trips.
3. Add a script that measures held-out accuracy before and after 10 corrections.
4. Test that the same mistake does not repeat.

**C: Evidence pack**
1. Add `munshi/pack.py` and `GET /api/actions/{id}/pack` in `api/product.py`. It returns the slip photo, timeline, contract clause, calculation and draft.
2. Add the printable A4 page in `frontend/` with `@media print` CSS and a Devanagari-safe font (Noto Sans Devanagari). PDF comes from the browser print dialog.
3. Add an "Open evidence pack" button on the dispute and invoice cards.

**A: Live WhatsApp out**
1. Approved actions are sent through `channels/sender.py` using Twilio.
2. A QR code and join instructions for judges are shown in the UI.
3. Confirm the Marathi warning reaches a second phone.

**Gate 3 (CP2)**
- [ ] Held-out accuracy after 10 corrections is higher than before, shown by the script.
- [ ] The hero (b) pack prints cleanly, with Hindi and Marathi letters intact.
- [ ] An approved message arrives on a real phone, and Twilio failure falls back to the outbox.
- [ ] The first comparison numbers exist.
- [ ] Native speaker review: the 3 hero drafts sound natural.

---

## Phase 4: Comparison, Calibration, Live Cache (H21–29) → **CP3**

**B**
1. Extend `eval/run_eval.py` and `eval/baseline_claude.py`. Systems: full, Claude-only, no SIE (rules only), no rerank, no learning.
2. Metrics: accuracy, ₹ cost per 100 messages, seconds per message, confidently-wrong count, with a per-category breakdown.
3. Write `eval/results/table.md`.
4. Calibration: bucket by stated confidence, then plot hit rate to `eval/results/calibration.png`.
5. Fill in `docs/EVAL.md`, and hand the numbers to C.

**A**
1. Run all 150+ messages in `MUNSHI_MODE=live` and commit `data/cache/`.
2. Test with wifi off in `replay` mode, and confirm outputs are identical.
3. Architecture diagram (SVG + PNG) from `README.md`.

**C**
1. Demo script (exact words and clicks, 3:00). Rehearse with A and B.
2. Search log with real results only.
3. 6-slide PPT: problem, why now, product, how SIE is used, results, roadmap. Use `python-pptx`.
4. Prepare answers to the 5 hardest judge questions, using B's numbers.

**Gate 4 (CP3)**
- [ ] `MUNSHI_MODE=replay` reproduces the full run with wifi off.
- [ ] `eval/results/table.md` and `calibration.png` exist and `docs/EVAL.md` is filled in.
- [ ] The architecture diagram is committed.
- [ ] The demo script is final, with the search-log slide and the PPT done.
- [ ] Merge to `main`, `make test` green.

---

## Phase 5: Freeze, Fallbacks, Submit (H29–36)

1. **Code freeze at H31**: bug fixes only, on `main`.
2. Rehearse the full 3:00 demo end-to-end, including the failure drills: wifi/SIE down → replay; Twilio down → "▶ Next" plus the outbox; Claude down → templates; everything down → the backup plan.
3. Check that `docs/SUBMISSION.md` is complete, README setup steps work from a clean clone, and all links open in an incognito window.
4. Submit the form (H35), with H35–36 as buffer.

**Gate 5**
- [ ] Two clean full rehearsals, including a failure drill.
- [ ] A clean clone runs in fixture mode (`make run`, `bun run build`).
- [ ] The form is submitted and links are verified.

---

## Stretch (only after Gate 4)
- Voice reply: check whether SIE Kokoro speaks Hindi. If it does not, skip it.

## Checkpoint summary

| Gate | Hour | Must be true |
|---|---|---|
| 0 | H2 | Keys, recordings, baseline |
| 1 / CP1 | H8 | Real SIE and OCR, 150+ labelled set, heroes pass |
| 2 | H16 | Proactive tick, money counter, live voice note under 15 s |
| 3 / CP2 | H20 | Learning improves accuracy, evidence pack, WhatsApp out |
| 4 / CP3 | H30 | Offline replay, final numbers, PPT |
| 5 | H35 | Frozen, rehearsed, submitted |
