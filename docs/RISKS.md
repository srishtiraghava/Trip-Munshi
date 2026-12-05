# Top 8 risks

| # | Risk | Likelihood / impact | Mitigation (do now) | Fallback (if it happens) |
|---|---|---|---|---|
| 1 | **Marathi (and noisy Hindi) transcription is poor.** Whisper is weak on Marathi; SenseVoice and Parakeet don't support it at all. | High / High | Measure CER on our own 6 clips by H5. Pass `language` hints. Record in moderate noise. Translate then classify, so the downstream steps tolerate spelling errors. | Hero voice notes in Hindi (Whisper's stronger language) and the reply in Marathi, which is *generated*, not transcribed. Report Marathi CER honestly. Should-have: IndicWhisper locally. |
| 2 | **SIE API unknowns**: response shapes for Whisper `data`, GLiNER2 schema dialect, guard prompt format, cold starts (≥1 min), credits/quotas unknown | Medium / High | A's H1–3 smoke test calls every model once. Every wrapper has a fallback. `live` mode caches every response. Ask the organisers about credits at H0. | Drop the failing capability to its fallback (e.g. regex for slips, keywords for type). Keep ≥4 SIE capabilities working: STT, OCR, NER, rerank. |
| 3 | **Trip matching is wrong when trips look alike** (that's the point of the demo) | Medium / High | Explainable features + rerank + margin-based confidence. Near-ties are always flagged. Eval tracks "silent wrong trip". | Raise the threshold so the gate catches it. A flagged right answer is still a good demo ("it asked"). |
| 4 | **Demo failure live** (wifi, Twilio, ngrok, cold model) | Medium / Fatal | `replay` mode with the committed `data/cache/` runs with wifi off. Rehearse it at H30. The video is pre-recorded. | Play the video. For live Q&A, show replay mode on a laptop. |
| 5 | **Twilio sandbox limits**: recipients must "join" first; free-form messages only within the 24h window; message caps on trial accounts; media URLs need auth. *Exact limits to verify in the console.* | High / Medium | Join every demo phone at H1. Message the sandbox from each phone right before recording. Outbound defaults to `simulate`. | Show `data/outbox.jsonl` plus a pre-recorded phone clip. The sandbox isn't a must-have. |
| 6 | **Time overrun / scope creep** | High / High | Strict cut-line in PLAN §7. Code freeze H33. Checkpoints at H6/H18/H30 decide cuts. | At H18, if hero (b) isn't live, cut Twilio inbound and the guard model and ship heroes a+c on replay. |
| 7 | **Mock data looks fake or too easy**, so judges discount the accuracy | Medium / Medium | Trips that look alike on purpose (3 MH15 trucks near Dhule), real recorded voices, photographed slips, 6 designed "hard" messages, an honest disclosure. | Show the error list: "here's where it fails". Honesty beats a suspicious 100%. |
| 8 | **LLM drafts invent numbers or the wrong tone/language** | Medium / High (money) | Facts-only prompt. A deterministic guardrail checks every number in the draft against the facts and the amount must match. Guard model. Template fallback. Human approval always. | Use the templates (already in hi/mr/en) for the demo. Claude becomes a should-have. |

**New in V2:**
| 9 | **Live judge demo**: the judge's phone hasn't joined the sandbox; SIE cold start on stage | High / High | Show the QR code with `join <code>` on the first slide. Run `scripts/warmup.py` 5 min before. Keep one team phone already joined. | Use the team phone. If still slow, switch to replay. |
| 10 | **Stress set mostly synthetic**: judges discount it | Medium / Medium | Disclose the exact split (about 30 real audio, about 20 real photos). Report real-recording accuracy separately. | Lead with the real-recording numbers. |
| 11 | **Learning loop looks staged** | Medium / Medium | Measure it on held-out messages only, with the script in `eval/`. | Show the stored corrections working (alias fixed) without the chart. |
| 12 | **Hindi/Marathi letters break in PDF** | High / Low | Evidence pack is HTML, saved as PDF by the browser. | Show the HTML page. |

Also watch:
- Python 3.14 compatibility. `sie-sdk` and `anthropic` installed fine on 3.14 here, but for team machines, 3.12 is the safe choice.
- Windows console encoding for Devanagari. `scripts/*` force UTF-8; set `PYTHONIOENCODING=utf-8`.
- SIE serverless needs a **US-region key** (EU keys can't run inference yet, per the docs).
