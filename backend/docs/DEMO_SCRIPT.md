# Demo script (3:00) — exact words and clicks

Setup (2 min before): `python -m scripts.warmup`; backend `MUNSHI_MODE=replay make run`; frontend `bun run dev`; open `http://localhost:3000`
full-screen; click **Reset**; phone joined to the Twilio sandbox, `MUNSHI_SEND_MODE=twilio`, `MUNSHI_DEMO_PHONE` set. Second tab: `eval/results/table.md`.
If anything is down: see "Failure drills" at the bottom.

| Time | Click / action | Say |
|---|---|---|
| 0:00 | Dashboard, money counter at ₹0. | "Small Indian truck operators run on WhatsApp: voice notes in Hindi and Punjabi, photos of weighbridge slips, no trip IDs. Today a munshi reads all of it. Trip Munshi does the reading and proposes the action. A human approves every send." |
| 0:20 | Press **▶ Next message** 4 times (M01 slip, M02 slip, M03, M07). | "A weighbridge slip photo is read and filed against the right trip. Voice notes are transcribed and matched. Nothing here needs a human, so nothing interrupts." |
| 0:45 | **Hero (a).** Next message (M11, Punjabi consignee warning). Click **Why this trip?** on the card. | "Brake failure near Dhule. Three trucks are on that road. It picked T3 because the driver's phone, the cargo and the driver's name all point there, and it shows you the scores. It drafted the warning in the consignee's language, Punjabi, with the new ETA and the late-penalty exposure." |
| 1:05 | Click **Approve & send**. Hold up the phone. | "I approve. The message is on the phone now." (Show the WhatsApp message; the card says Delivered via WhatsApp.) |
| 1:20 | **Hero (b).** Next message (M08, shortage claim). Click **📄 Open evidence pack**. | "Sharma Traders says two quintals short. The agent found the weighbridge slip we read yesterday: 24,850 kg at loading. It drafts a polite Hindi dispute with the slip attached, the contract's tolerance clause, and the calculation, as a printable pack." |
| 1:45 | Back, **Approve**. Money counter jumps. | "Money recovered goes up only when a human approves." |
| 1:55 | **Hero (c).** Next message (M15, vague voice note). | "No truck, no place, just 'the truck is standing'. It doesn't guess. It goes to the top of the queue in red: no trip matched. When it isn't sure, it asks." |
| 2:10 | Click **⏰ +1d**. New ⏰ cards appear (detention, payment, silent truck, brief). | "Now it acts without being asked. A day passes: detention has started on one truck, a payment is overdue, a truck has been silent six hours. Click again and nothing duplicates." |
| 2:30 | Switch to the table tab. | "On 168 labelled messages, synthetic and I'll say so: right trip 100%, zero silent wrong trips, about ₹11 per hundred messages. One Claude call per message with the whole world gets the trip right 79% of the time, picks the wrong action 46% of the time and costs about fifteen times more." |
| 2:50 | Dashboard. | "SIE does the reading: speech, OCR, translation, classification, entities, embeddings. Our contract rules do the arithmetic. Each piece exists somewhere. What doesn't exist is this system for an operator who will never install an app." |

## Failure drills
| What fails | What you do | What the audience sees |
|---|---|---|
| Wifi / SIE down | Already `MUNSHI_MODE=replay`: outputs come from `data/cache/`. | Identical results (tested with endpoints dead). |
| Twilio down | Approve anyway. | Card says "Outbox: …"; message is in `data/outbox.jsonl`. Say "the real send is on the phone in the recording / earlier." |
| Claude down or slow | Nothing. | Drafts fall back to templates after 4 s. |
| Everything down | Show `eval/results/table.md` + `docs/img/architecture.png`, then run `make replay` in a terminal. | The same pipeline output in the console. |
| Backend won't start | `make test` output + the table + the video backup. | — |

Numbers to quote must match `eval/results/table.md`; re-read it after any re-run.
