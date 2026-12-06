# The 5 hardest judge questions (numbers from `eval/results/table.md`)

**1. "Your data is synthetic and you tuned on it. Why should we believe 100%?"**
Don't. We disclose it: 18 hand-written seed messages plus 150 templated hard cases, TTS voice, rendered slips, thresholds tuned on the same set. We
use it to compare systems on identical input, not to claim field accuracy. The gap is the finding: on the same 168 messages Claude-only gets the trip
right 78.6% of the time vs 100%, with 2 silent wrong trips vs 0. The next step is held-out real data from one operator; the harness (`eval/compare.py`)
re-runs in minutes.

**2. "Why not just give everything to Claude? It's smarter."**
We did: one Claude call per message with the whole world JSON. Trip 78.6%, right action 53.6%, right rupee amount 18.2%, ~₹167 per 100 messages, ~6 s per
message. It guesses where it should refuse (`two_trucks` trip 40%, `wrong_truck_no` 41.7%) and does contract arithmetic unreliably. Ours: contract maths is
plain code, so amounts are exact; models read and write, rules decide. ~₹11 per 100 messages. Caveat: Claude is priced at an Opus-class rate; a cheaper
model narrows the cost gap (not the accuracy gap on arithmetic).

**3. "Does SIE actually matter, or is it decoration?"**
Be precise. SIE does the reading: Whisper (voice), GLM-OCR (slips), MADLAD (Punjabi/Hindi to English), GLiClass, GLiNER, bge-m3 (learning similarity), rerank.
Without it, there is no voice or photo input at all; the rules-only row only works because we feed it perfect transcripts. Honest limits: removing rerank changes
nothing on this set, and the guard model rejects free text on the serverless endpoint, so only our deterministic guardrails run.

**4. "What happens when it's wrong? An invoice to the wrong customer is a real cost."**
Nothing is ever sent without a human decision. A confidence gate sorts the queue (red on top) and recall of items that need a human is 100% on the set, with
0 silent wrong trips. The price is that 2 of 3 flagged items didn't need it (human precision 33%): we chose over-cautious. Guardrails block drafts with numbers
not in the facts or a weight written as money (an LLM did that once; we caught it and added the check). Corrections feed back: 0% to 100% on the new-phone scenario.

**5. "Punjabi voice from drivers is hard. How good is the speech recognition, really?"**
Measured on 6 synthetic TTS notes only: Whisper returns Punjabi in Devanagari, so we rewrite it to Gurmukhi with Claude; character error rate 0.12 after that.
Real accented, noisy phone audio will be worse and we haven't measured it. Mitigation is structural: an unreadable note becomes `ask_human`, never an action.
**Not claimed:** any WhatsApp Business production approval. Demo uses the Twilio sandbox.
