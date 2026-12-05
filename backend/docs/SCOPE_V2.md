# Scope V2: what we add to win

The core flow stays: **message in → right trip → contract maths → action with confidence → human approves.**
Below, each candidate feature is scored on value to judges (1–5), work hours with Claude Code, risk, and a verdict.

| # | Feature | Value | Hours | Risk | Verdict |
|---|---|---|---|---|---|
| 1 | **Live phone demo**: a judge sends a voice note or slip photo to our WhatsApp sandbox; the board updates | 5 | 5 | **Medium.** The sandbox only accepts numbers that first sent `join <code>`, so we show a QR code. SIE cold start can be a minute or more, so we warm the models up before going on stage. Venue wifi. | **Build** |
| 2 | **Money counter**: ₹ recovered/protected (detention billed, false shortage defeated, overdue chased), only for approved actions | 4 | 2 | Low. Needs a ₹/kg cargo rate per trip to value a shortage. | **Build** |
| 3 | **Proactive agent**: a clock "tick" raises actions by itself (detention just started, payment due tomorrow, truck silent 6h, morning brief to the owner) | 5 | 5 | Low–medium. Needs a simulated clock so the demo can jump time. | **Build** |
| 4 | **Stress test, 150+ messages**: hard cases (wrong truck number, someone else's phone, sarcasm, mixed script, two trucks in one message), each labelled | 5 | 5 | Medium. 150 recordings is impossible, so: about 30 real recordings, the rest text or synthetic audio, clearly disclosed. | **Build** |
| 5 | **Claude-only comparison + ablations**: accuracy, ₹ per 100 messages, seconds per message, "confidently wrong" count | 5 | 3 | Low. The code exists. A baseline run of 150 messages costs roughly $3–5 (estimate). | **Build** |
| 6 | **Learning from the munshi**: edits and rejects become stored corrections (phone→driver alias, phrase→trip, preferred wording). New messages look up similar past corrections with SIE embeddings (bge-m3). Shown as "same mistake not repeated" and a before/after score. | 4 | 5 | Medium. It must be a real effect on held-out messages, not a staged one. | **Build (simple version)** |
| 7 | **Evidence pack**: one page per dispute or invoice (slip photo, timeline, contract clause, calculation, draft) | 4 | 3 | Low, with one catch: Python PDF libraries render Hindi/Marathi letters badly. **Use an HTML page plus the browser's "Save as PDF".** | **Build** |
| 8 | **Calibration chart**: "when it says 90%, it is right X%" | 3 | 2 | Needs the 150-message set to mean anything. Cheap once #4 and #5 exist. | **Build (late)** |
| 9 | **Voice reply**: short spoken Hindi reply to the driver | 3 | 4 | Medium. SIE lists Kokoro-82M for text-to-speech; Hindi support is **to verify** and Marathi is unlikely. Twilio needs a public audio URL. | **Maybe (stretch)** |
| 10 | Multi-operator / multi-day view | 1 | 4 | Low value | **Cut** |
| 11 | *(new)* **"Why this trip?" panel**: click a card to see the reasons and the score of each candidate trip | 4 | 1 | Low. The data already exists. | **Build (folded into C's dashboard)** |
| 12 | *(new)* **Owner's morning brief** on WhatsApp: "3 trucks moving, 1 waiting since 30h, ₹2,175 detention ready to bill" | 4 | 1 | Low. It reuses #3. | **Build (folded into #3)** |

## Final scope, in priority order
1. **Real SIE in the loop** on real recordings and photos (the base; without it nothing else counts)
2. **Live phone demo** (#1)
3. **Proactive agent + morning brief** (#3, #12)
4. **Stress test 150+ with Claude-only comparison** (#4, #5)
5. **Money counter** (#2)
6. **Learning from corrections** (#6)
7. **Evidence pack** (#7)
8. **Calibration chart** (#8), then voice reply (#9) only if everything above is done

**If we run out of time, drop in this order:** voice reply → calibration chart → ablations (keep only the Claude-only comparison) → learning loop before/after chart (keep stored aliases) → evidence pack becomes a plain page with no styling.
**Never drop:** real SIE calls, the three heroes, the human approval step, the measured comparison table, the offline replay backup.
