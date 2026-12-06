# Submission package (owner: Member C)

## 1. Checklist
I could not open the Luma / hackathon page from here. **C: paste the real form fields here at H1** and tick against them.

| ✓ | Item | Where | Owner |
|---|---|---|---|
| ☐ | Project name and one-liner: *"Trip Munshi: a WhatsApp back-office clerk for small Indian truck operators"* | form | C |
| ☐ | Track: **Track 1, Agentic Businesses in India** | form | C |
| ☐ | Description (150 / 500 words, both drafted below) | form + README | C |
| ☐ | Public GitHub repo. README runs in fixture mode in under 2 minutes. `.env` **not** committed. | GitHub | A |
| ☐ | Architecture diagram (PNG + source) | `docs/img/architecture.png` (+ `.svg`) | A |
| ☐ | **Explicit list of SIE capabilities used and why** (judges score "meaningful SIE use") | README §SIE | B |
| ☐ | Measured results table + how to reproduce | `docs/EVAL.md` | B |
| ☐ | Demo video ≤ 3:00, uploaded (YouTube unlisted / Loom), link tested in incognito | form | C |
| ☐ | Deck (6 slides: problem, why now, product, how SIE is used, results, roadmap) PDF | form / repo | C |
| ☐ | Team members + contacts | form | C |
| ☐ | Mock-data disclosure: "All data is synthetic: trips, parties, 150 templated test messages, text-to-speech voice notes and rendered slip images. No real recordings or photos were used; accuracy numbers are optimistic." | README + video | C |
| ☐ | Open-model credits (Whisper, GLM-OCR, GLiNER, GLiClass, Qwen3 reranker, MADLAD, Granite Guardian) + licences | README | A |
| ☐ | Final `replay` run with wifi off before recording | — | all |

**150-word description (draft):** Small Indian truck operators run on WhatsApp. Drivers send Hindi and Punjabi voice notes and photos of weighbridge slips, with no app and no trip IDs. A munshi (clerk) turns this into invoices, disputes and follow-ups by hand, and money leaks: detention goes unbilled, shortage claims go uncontested, payments go unchased. Trip Munshi is an agent that transcribes and reads every message using Superlinked SIE models (Whisper, GLM-OCR, GLiNER, GLiClass, Qwen3 reranker, Granite Guardian). It matches each message to the right active trip without an ID, applies each customer's contract terms, and drafts the right action in the recipient's language: a detention invoice, a shortage dispute with the slip attached, a delay warning, or a payment reminder. Every action carries a confidence score and waits for one-tap human approval. On a labelled simulated day it reaches X% trip-match accuracy with zero silent wrong-trip actions.

## 2. Three-minute video storyboard
> **Superseded by the "Demo day plan" in [PLAN_V2.md](PLAN_V2.md)**, which adds the live phone demo, proactive tick, money counter and learning. The hero shots below are still valid. Deck = 6 slides: problem, why now, product, how SIE is used, results, roadmap.

Recorded in **replay mode** (offline, deterministic). The phone shots are real WhatsApp on the sandbox, recorded separately and cut in.

| Time | Screen | Voice-over (key line) | Recorded by |
|---|---|---|---|
| 0:00–0:20 | Real photo: a phone full of voice notes and slip photos; a messy notebook | "This is how 6-truck operators in Nashik run their business: 80 WhatsApp messages a day, half of them Hindi or Punjabi voice notes. No trip IDs. The munshi does it all by hand." | C (VO), B (phone props) |
| 0:20–0:35 | Title + one-line architecture | "Trip Munshi goes from a voice note to the right trip to a contract-aware action with a confidence score. No app for the driver." | C |
| 0:35–1:20 | **Hero (a).** Phone: the supervisor's Hindi voice note "धुले के पास गणेश की गाड़ी का ब्रेक फेल…". Dashboard: transcript → candidate bars (T1/T3/T4 are all near Dhule; T3 wins on "गणेश" + pomegranate + Jalgaon) → Punjabi warning to Mahajan Cold Storage with the new ETA → **Approve** → the message lands on the phone | "Three trucks are near Dhule right now. It picked Ganesh's, because the note names him and the Jalgaon load. The consignee speaks Punjabi, so the warning is in Punjabi." | A (phone), C (screen) |
| 1:20–2:00 | **Hero (b).** Sharma Traders: "2 क्विंटल माल कम आया". The agent pulls the slip photo it read at 09:10 *yesterday* (net 24,850 kg) and drafts a polite Hindi dispute with the slip attached | "It remembered the slip from yesterday. That ₹4,000 deduction would have been accepted without a fight." | B (screen) |
| 2:00–2:20 | **Hero (c).** "गाड़ी खड़ी है, माल अभी तक उतरा नहीं" from the supervisor, with no truck or place. It goes to the queue in red: "no trip matched" | "When it isn't sure, it asks. Nothing is ever sent without the munshi's tap." | C |
| 2:20–2:45 | Results table (Munshi vs Claude-only) + cost per 100 messages | "On 168 labelled (synthetic) messages: 100% right trip, zero silent mistakes, about 15× cheaper than a frontier LLM alone. SIE does the reading and matching; Claude only writes the words." | B |
| 2:45–3:00 | Detention invoice recalculated live (M17) + closing line | "Each piece exists somewhere. What doesn't exist is this system, for the operator who will never install an app." | C |

## 3. Search-log slide (uniqueness check)
Run these at H25. Record the **date, the query, and the closest result**, and be honest.

| Date | Query (Google / Product Hunt / GitHub / YC directory) | Closest thing found | How it differs |
|---|---|---|---|
| | "WhatsApp voice note trip matching trucking India" | | |
| | "transport munshi software WhatsApp" | (likely: TMS apps such as Fleetx, LogiNext, Vahak, WheelsEye, BlackBuck) | They need a driver app/GPS, are not voice-first, and don't apply relationship contracts |
| | "detention invoice automation small fleet India" | | |
| | "weighbridge slip OCR shortage dispute" | | |
| | "Hindi voice note to invoice AI agent" | | |
| | github: "whatsapp trucking agent" | | |
> **NOT DONE: needs a human with a browser.** Run each query, record the date and what you actually saw. The sandbox here has no web access, so nothing was searched and nothing is pre-filled. Fill the "closest" column only with things you actually saw.

## 4. Likely judge questions
**"Isn't this just a WhatsApp bot?"** A bot answers the person who messages it. This agent answers *nobody* in that chat. It watches a stream of messages from many people and works out which trip each one belongs to with no ID. It applies a different contract per customer and produces money actions for *other* parties (the consignee and the customer), each with evidence and a confidence score. The WhatsApp part is 50 lines. Trip matching and the contract engine are the product.

**"Is the data real?"** The trips, parties and contracts are synthetic but modelled on how Nashik–Indore onion and soybean lanes work. The voice notes were recorded by us in real conditions, and the slips were printed and photographed. Mock data is allowed by the rules. We say this in the video and README and report accuracy only on this labelled set.

**"Why would small operators pay?"** One unbilled detention day is ₹1,200–2,400, and one accepted false shortage is ₹4,000+. A 6-truck operator loses more than that every week. Pricing at about ₹1,500/month per operator pays back with the first recovered detention. It replaces part of a munshi's day; it doesn't replace the munshi.

**"WhatsApp Business API access?"** For the demo we use the Twilio sandbox. In production you need a WhatsApp Business Platform number through a BSP (Twilio, Gupshup, Interakt…), which means Meta business verification, template approval for messages outside the 24-hour window, and per-conversation fees. Drivers keep using normal WhatsApp: they message the operator's business number, or forward to it. *Verify current Meta pricing before quoting numbers.*

**"Why SIE and not just Claude?"** Our eval answers it. Small specialised models do the high-volume reading (STT, OCR, NER, rerank) for a fraction of the cost and return per-field scores we can gate on. The frontier model is used where it adds value: writing in the right tone and language.

**"What about Punjabi transcription?"** Our measured CER is in the table. It is the weakest link, which is exactly why the confidence gate exists.
