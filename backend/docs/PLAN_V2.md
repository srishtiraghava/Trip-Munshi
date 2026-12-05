# Plan V2: Trip Munshi (replaces PLAN.md)

**Goal:** a judge sends a Hindi voice note from their own phone, and our board picks the right truck, does the contract maths, drafts the reply in the right language, and counts the rupees saved. Then we prove on 150+ hard messages that it beats "just ask Claude" on accuracy, cost and honesty.

Why each feature made the cut: `docs/SCOPE_V2.md`. What exists today: `docs/STATUS.md`. Data shapes: `docs/CONTRACTS.md`.

## Rules (read once)
- **Git:** three branches, `a-channels`, `b-brain`, `c-product`. Merge into `main` only at a checkpoint, with `make test` green. Pull `main` into your branch after each merge.
- **Never edit another member's files without asking.** Shared files: `munshi/core/schemas.py` and `docs/CONTRACTS.md`. Change them only after a message in the team chat.
- **API routes:** A owns `munshi/app.py` + `munshi/api/`. Nobody edits another person's router: B owns `munshi/api/brain.py`, C owns `munshi/api/product.py`. Both are already created and wired into `munshi/api/__init__.py` — just add routes.
- **`make test` must stay green on `main`.** Fixture mode must always work with no network.
- **Claude Code habit:** start each task with *"Read docs/CONTRACTS.md and <my files>. Then …"*. End each task with *"add a test and run make test"*.
- **Time:** H0 = kickoff, H36 = submitted. Everyone sleeps H16–H21.

## Checkpoints
- **CP1, H8:** real SIE calls work on our own recordings, and all three heroes still pass.
- **CP2, H20:** a phone voice note reaches the board live. The proactive tick, money counter and stress-test set exist. First comparison numbers.
- **CP3, H30:** full demo runs **with wifi off** (replay mode). Final numbers. Code freeze at H31.

---

## A: Understanding and channels
**Owns:** `munshi/channels/*`, `munshi/understanding/*`, `munshi/adapters/sie.py`, `munshi/app.py` + `munshi/api/`, `munshi/channels/sender.py`, `scripts/warmup.py` (new), `data/cache/`

- [ ] **H0–2 SIE smoke test.** Get a US-region SIE key. Call every model in `munshi/adapters/sie.py` once and fix the response parsing.
  *Claude Code:* "Write scripts/sie_smoke.py that calls each function in munshi/adapters/sie.py on one sample and prints the raw result; then fix the parsing to match."
  *Done when:* each SIE call returns real output and is saved in `data/cache/`.
- [ ] **H2–5 Real voice notes.** Transcribe C's first recordings and measure the error rate per language. Try the `language` hint.
  *Claude Code:* "Run transcribe on data/media/audio/*, compare to labels.json transcripts, print CER per language."
  *Done when:* a CER table is posted in the team chat, with a decision on what to do about Marathi.
- [ ] **H5–8 Real photos.** OCR on C's slip photos; regex for gross/tare/net/slip no.
  *Done when:* slip fields are ≥90% right on the photos. **→ CP1**
- [ ] **H8–12 Live WhatsApp in.** Twilio sandbox, ngrok, media download, voice note → board in under 15 s.
  *Claude Code:* "Make /webhook/twilio download media with basic auth and process it in a background task so Twilio gets a fast reply."
  *Done when:* a voice note sent from your phone appears on the board.
- [ ] **H12–14 Warm-up and speed.** Write `scripts/warmup.py` to call every model before the demo. Run calls in parallel where possible.
  *Done when:* the first live message on stage takes under 15 s.
- [ ] **H14–16 Classification on real text.** Translate, then classify, merged with the keyword fallback.
  *Done when:* message-type accuracy is ≥85% on the stress set. **→ CP2 (H20)**
- [ ] **H21–24 Live WhatsApp out.** An approved message arrives on a real phone. Make a QR code for judges to join the sandbox.
  *Done when:* the Marathi warning arrives on a second phone.
- [ ] **H24–28 Full live run and cache.** Run all 150+ messages in live mode, commit `data/cache/`, test with wifi off.
  *Done when:* `MUNSHI_MODE=replay` reproduces everything offline. **→ CP3**
- [ ] **H26–27 Architecture diagram** (PNG + source).
  *Claude Code:* "Draw an SVG architecture diagram from README.md."
- [ ] **Stretch, only after CP3:** voice reply. Check whether SIE's Kokoro speaks Hindi; if not, skip it.

---

## B: Brain and proof
**Owns:** `munshi/brain/*`, `munshi/pipeline/processor.py`, `munshi/adapters/database.py`, `munshi/adapters/llm.py`, `munshi/api/brain.py`, `munshi/clock.py` (new), `eval/*`, `tests/*`

- [ ] **H0–3 Better matching.** Add "driver's last known place" and "trip stage". Stop flagging routine updates. Turn on SIE rerank when A's smoke test works.
  *Claude Code:* "Read brain/matcher.py and gate.py; reduce false red flags on status updates without causing any silent wrong trip; run make eval."
  *Done when:* no silent wrong trips, and at least half of red flags really need a human.
- [ ] **H3–5 Claude drafting live.** Language and tone per party; the numbers check stays on.
  *Done when:* a native speaker says the 3 hero drafts sound natural.
- [ ] **H5–9 Proactive agent.** `munshi/clock.py` holds a simulated "now". `POST /api/tick?to=...` checks all trips and raises actions without any new message: detention just started, payment due tomorrow or overdue, truck silent 6h, and a **morning brief** for the owner.
  *Claude Code:* "Build brain/proactive.py: given now, return new Actions for detention start, payment due, silent trucks, and a daily brief; no duplicates; add tests."
  *Done when:* jumping the clock forward makes new cards appear by themselves. **→ CP1 (H8)**
- [ ] **H9–11 Money counter.** Each action gets `value_inr` (detention amount, shortage kg × cargo rate, overdue balance). `GET /api/money` returns totals for approved actions only.
  *Done when:* the totals change when you approve.
- [ ] **H11–16 Learning from the munshi.** On edit or reject, store a correction (phone → driver, phrase → trip, preferred wording). New messages look up similar corrections with SIE `bge-m3` embeddings, and these feed into matching.
  *Claude Code:* "Build brain/learning.py: save corrections from decisions; at match time embed the message, find similar past corrections, boost or penalise trips; add a test that the same mistake does not repeat."
  *Done when:* on held-out messages, accuracy after 10 corrections is higher than before, measured by the script. **→ CP2 (H20)**
- [ ] **H21–25 Comparison runs.** Our system vs Claude-only on the full stress set, plus ablations: no SIE (rules only), no rerank, no learning. Count ₹ cost, seconds per message, and confidently-wrong answers.
  *Claude Code:* "Run eval for all systems, write eval/results/table.md, break down errors by hard-case category."
- [ ] **H25–27 Calibration chart.** Group predictions by stated confidence and plot how often each group was right.
  *Done when:* `eval/results/calibration.png` exists.
- [ ] **H27–29 Results slide numbers** go to C, and the tables in `docs/EVAL.md` are filled in. **→ CP3**

---

## C: Product and story
**Owns:** `data/seed/*`, `data/labels/*`, `data/media/*`, `dashboard/*`, `munshi/api/product.py`, `munshi/pack.py` (new), `scripts/make_media.py`, `docs/SUBMISSION.md`, video, PPT

- [ ] **H0–2 First recordings.** Record the 6 hero and core voice notes on a real phone (WhatsApp, some background noise). Paste the hackathon form fields into `SUBMISSION.md`.
  *Done when:* the `.ogg` files are in `data/media/audio/` and handed to A.
- [ ] **H2–7 Stress set, 150+ messages.** About 30 real voice notes, about 20 real photos, the rest text. Include these hard cases: wrong truck number, someone else's phone, sarcasm, mixed script, two trucks in one message, unknown sender, junk photo. Every message gets a label.
  *Claude Code:* "Read world.json and labels.json; generate 130 new realistic messages + labels following these hard-case categories; vary style per driver; no repeated sentences." Then **check every label by hand**.
  *Done when:* `messages.json` and `labels.json` have 150+ rows each, with a `category` field. **→ CP1 (H8)**
- [ ] **H7–9 Real photos.** Print slips and receipts, crumple them, photograph them in a truck or on a desk, plus 2 handwritten bills.
- [ ] **H9–14 Dashboard v2:** money counter at the top, "why this trip?" panel (candidate reasons), proactive cards with a ⏰ badge, a clock "jump" button, and a live badge for real WhatsApp messages.
  *Claude Code:* "Redesign dashboard/ for a projector: big money counter, three columns, click a card to show candidate trips and reasons."
  *Done when:* a stranger understands the screen in 10 seconds.
- [ ] **H14–16 Evidence pack.** An HTML page per dispute or invoice: slip photo, timeline, contract clause, calculation, draft. Saved as PDF from the browser (Python PDF libraries render Hindi/Marathi letters badly).
  *Claude Code:* "Build munshi/pack.py + dashboard/pack.html: one printable A4 page for an action, Devanagari-safe."
  *Done when:* the hero (b) pack prints cleanly. **→ CP2 (H20)**
- [ ] **H21–24 Demo script** (exact words and clicks, 3:00). Rehearse with A and B. Due **H24**.
- [ ] **H24–26 Search log.** Run the uniqueness searches and fill in the slide with real results only. Due **H26**.
- [ ] **H26–30 PPT, 6 slides:** problem, why now, product, how SIE is used, results (numbers from B), roadmap. Due **H30**.
  *Claude Code:* "Write python-pptx code for these 6 slides using this text and these PNGs."
- [ ] **H31–32 Screen recording** (A drives the phone, C records), with a backup take in replay mode. Due **H32**.
- [ ] **H32–34 Video edit**, with English subtitles, under 3:00. Due **H34**.
- [ ] **H34–35 Submit the form.** Check every link in an incognito window. Due **H35**. H35–36 is buffer.

---

## End-game timeline
| Hour | What | Owner |
|---|---|---|
| H24 | Demo script final | C |
| H26 | Search-log slide | C |
| H27 | Architecture diagram | A |
| H29 | Results numbers + calibration chart | B |
| H30 | PPT done · CP3 offline run | C · all |
| **H31** | **Code freeze** (bug fixes only, on `main`) | all |
| H32 | Screen recording done | C + A |
| H34 | Video edited and uploaded | C |
| H35 | Form submitted | C |

---

## Demo day plan

**3 minutes:**
1. **0:00–0:20 Problem.** Real photo of a phone full of voice notes. "80 messages a day, no trip IDs, the munshi does it by hand."
2. **0:20–1:00 Live.** A judge (or we) sends a Hindi voice note: *"Dhule ke paas Ganesh ki gaadi ka brake fail…"*. The board shows the transcript, three similar trucks, and T3 winning, with reasons. A Marathi warning is drafted; we approve, and it arrives on a second phone.
3. **1:00–1:40 Memory.** Sharma Traders claims 2 quintal short. It pulls yesterday's slip and drafts a dispute. Open the evidence pack. The money counter jumps by ₹X.
4. **1:40–2:10 Proactive.** Jump the clock: "Truck T6 waiting 30h, detention ₹2,175 ready"; "Patil payment 8 days overdue". Then the owner's morning brief on WhatsApp.
5. **2:10–2:25 Honest.** A vague note goes red, "not sure which truck", and the munshi picks one. The next similar message gets it right.
6. **2:25–2:55 Proof.** Table on 150+ hard messages: our system vs Claude-only, comparing accuracy, confidently-wrong count, ₹ per 100 messages and speed. Plus the calibration chart.
7. **2:55–3:00** "Voice note to the right trip to a contract-aware action with a confidence score. No app for the driver."

**If something fails:**
- **Wifi or SIE down:** switch to `MUNSHI_MODE=replay` (everything is cached) and say "this is the same run, recorded".
- **Twilio down:** run the same message through the dashboard "▶ Next" button, and show the outbox instead of the phone.
- **Claude down:** drafts fall back to the built-in Hindi/Marathi/English templates automatically.
- **Everything down:** play the recorded video from a laptop and a phone.

**5 hardest judge questions:**
1. *"Isn't this just a WhatsApp bot?"* A bot answers whoever messages it. This one listens to many people, works out which truck each message is about with no ID, and acts towards *other* people (consignee, customer) using each customer's contract.
2. *"Your data is fake."* The trips are synthetic, but the voice notes and slip photos are real recordings by us, and 150+ messages include deliberately hard cases. We show where it fails, not just where it works.
3. *"Why not just use Claude for everything?"* We measured it. [Numbers from B.] Small SIE models do the reading and matching cheaply and give scores we can trust. Claude only writes the final words.
4. *"Marathi speech-to-text is bad."* Yes, and our error rate is on the slide. That's why every action has a confidence score and a human approves before anything is sent.
5. *"Would operators really pay?"* One missed detention day is ₹1,200–2,400, and one accepted false shortage is ₹4,000+. The money counter shows this on one day of data. Price around ₹1,500/month (our guess, not tested with customers).

---

## Kickoff: first 2 hours

**A**
- [ ] `git checkout -b a-channels`; `make install`; `make test` is green
- [ ] Sign up at console.superlinked.com, get a **US-region** key, put it in `.env` (copy from `.env.example`)
- [ ] Confirm `munshi/api/brain.py` and `munshi/api/product.py` exist and are wired into `munshi/api/__init__.py`; push `main`
- [ ] Ask Claude Code to write `scripts/sie_smoke.py`; run it with `MUNSHI_MODE=live`; fix the parsing in `munshi/adapters/sie.py`
- [ ] Start the Twilio sandbox signup in the background (only if the SIE smoke test is going well)

**B**
- [ ] `git checkout -b b-brain`; `make test`; `make eval`; read `brain/actions.py`, `matcher.py`, `gate.py`
- [ ] `ant auth login` (or set `ANTHROPIC_API_KEY`); call `clients/llm.complete_json` once in live mode to confirm Claude works
- [ ] Ask Claude Code to reduce false red flags in `gate.py` and `matcher.py` with no silent wrong trips; `make eval`
- [ ] Sketch `munshi/clock.py` + `brain/proactive.py` signatures; post them in the team chat

**C**
- [ ] `git checkout -b c-product`; `make run`; click through `localhost:8000`
- [ ] Paste the hackathon form fields and deadline into `docs/SUBMISSION.md`
- [ ] Record 6 voice notes on a phone (M03, M07, M10, M11, M14, M15 from `stub_outputs.json`; say them naturally, not word for word). Export them to `data/media/audio/` and hand them to A
- [ ] Update `labels.json` transcripts to what was **actually said**
- [ ] Ask Claude Code to draft the first 40 stress-test messages; start checking the labels by hand
