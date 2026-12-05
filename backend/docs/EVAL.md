# Evaluation

**Claim we want to be able to make:** "On N labelled WhatsApp messages from a simulated operating day, Trip Munshi picks the right trip X% of the time, never acts silently on a wrong trip, and routes the genuinely ambiguous ones to a human, at Y× lower cost than sending everything to a frontier LLM."

## Ground truth: `data/labels/labels.json` (one row per message, Member C)
```json
{"message_id":"M11","language":"hi","msg_type":"breakdown_delay","trip_id":"T3","action_type":"consignee_warning",
 "transcript":"धुले के पास गणेश की गाड़ी का ब्रेक फेल हो गया है, ...","fields":{"location":"Dhule","issue":"brake failure"},
 "expected_amount_inr":null,"expected_language_out":"mr","hero":"a","notes":""}
```
- `trip_id: null` means "a human must decide". In that case the correct `action_type` is `ask_human`.
- `transcript` is what the speaker actually said, typed by a native speaker **before** looking at model output.
- Target (V2): **150+ rows**, each with a `category` (hard-case type). About 30 are real voice recordings and about 20 real photos; the rest are text. The disclosure says exactly this. The seed set has 18.

## Metrics (`python -m eval.run_eval`)
| Metric | Definition | Why judges care |
|---|---|---|
| **Transcription CER** | Character error rate vs. the labelled transcript, ignoring spaces. Reported per language (hi / mr / Hinglish). | Honest STT quality. Marathi will be worse; say so. |
| Language acc | Predicted `language` = label | Picking the reply language |
| Msg-type acc | `msg_type` = label | Routing |
| **Field acc** | Exact match after normalising (case, spaces, commas, numbers rounded) over every labelled field | Slip numbers must be right |
| **Trip-match acc** | `trip_id` = label (null = null counts as correct) | The core claim |
| **Silent wrong trip** | Wrong trip **and** not flagged for a human. **Target 0.** | Trust. This is the number to show. |
| **Action acc** | The primary action's type = label. Primary means the first outbound action, else `ask_human`, else `record_evidence`; `superseded` actions are ignored. | Business correctness |
| Amount exact | Computed ₹ = `expected_amount_inr` | Money maths |
| **Human routing P/R** | Flagged = `ask_human` or `gate_reasons` not empty. Should flag = label needs a human, or the trip prediction is wrong. | Confidence handling |
| Latency | Wall seconds for the whole day; p50 per message from `timings_ms` | Feasibility |
| **Cost** | SIE: calls × catalog price (audio min, images, tokens). Claude: input/output tokens × price. Reported per 100 messages. | Business viability |

Draft quality is not auto-scored. A native speaker rates the drafts for the 3 heroes plus 5 random outbound actions on 1–5 for "would send as-is", and we report the mean.

## Systems compared
| System | What it is | Command |
|---|---|---|
| **Trip Munshi** | SIE (STT, OCR, translate, GLiClass, GLiNER, rerank, guard) + rules + Claude for drafts only | `MUNSHI_MODE=live python -m eval.run_eval --system munshi` |
| **Claude-only** | One Claude call per message: the whole world JSON, the last 30 messages, and the same transcript/OCR text. It returns trip, type, fields, action, amount, confidence and draft. No SIE, no rules. | `MUNSHI_MODE=live python -m eval.run_eval --system claude_only` |
| No-SIE ablation | Our pipeline with keywords + heuristics only. This is what fixture mode does, with perfect transcripts. | `MUNSHI_MODE=fixture python -m eval.run_eval` |
| (should-have) No-rerank | Pipeline with `sie.rerank` disabled | set `SIE_RERANK_MODEL=` to empty |

**Fairness rules.** Both systems get identical transcripts and OCR text, so we compare *understand → match → act*, not STT. We report STT CER separately. Both use the same confidence threshold for "flagged". The Claude prompt is in `eval/baseline_claude.py`, so judges can read it. Run each system once with temperature at default, then cache. Do not tune on the test set: tune on M01–M30 and report M31–M60 separately if time allows.

**Cost formula (fill in at H26).** SIE serverless prices from superlinked.com/models (Dec 2026):
- Whisper turbo: $0.00276 per audio minute
- GLM-OCR: $0.25 per 1k images
- GLiNER multi: $0.0907 per 1M tokens
- GLiClass-instruct-large: $0.19 per 1M tokens
- MADLAD: see catalog
- Qwen3-Reranker: see catalog
- Claude Opus 5.5: $4 / $20 per 1M input/output tokens

The baseline's world-JSON prompt is about 4–5k tokens per message, and that drives its cost.

## Results (fill in; keep the fixture row as an "upper bound with perfect STT")
| System | Mode | N | Lang | Type | Fields | **Trip** | **Silent wrong trip** | Action | Amount | Human P / R | CER hi / mr | $ / 100 msgs | s / msg |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Trip Munshi (rules only, perfect STT) | fixture | 18 | 94.4 | 94.4 | 87.0 | 100 | 0 | 100 | 100 | 28.6 / 100 | – | 0 | 0.05 |
| Trip Munshi (SIE) | live | | | | | | | | | | | | |
| Claude-only | live | | | | | | | | | | | | |
| No-rerank | live | | | | | | | | | | | | |

*The fixture row was measured on 5 Dec on the 18-message seed set. Human precision is low because low-confidence status updates are also flagged. That's an over-cautious gate, which B tunes at H22.* **Don't present fixture numbers as model accuracy.**

## Added in V2
- **Per-category accuracy**: trip and action accuracy for each hard-case `category`. This shows where it breaks.
- **Calibration**: bucket actions by stated confidence (0.5–0.6, …, 0.9–1.0) and plot accuracy per bucket (`eval/results/calibration.png`).
- **Learning effect**: replay the first half of the messages with simulated munshi corrections from the labels, then score the second half with and without stored corrections.
- **No-learning ablation** joins the systems table.

## How to read the errors
`run_eval` prints every miss as `{id, trip:[pred,gold], action:[pred,gold]}`, and `eval/results/<system>_<mode>.json` has the full predictions. For the deck, pick one error we fixed and one we didn't, and explain both honestly.
