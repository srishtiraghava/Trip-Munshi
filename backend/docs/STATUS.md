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
