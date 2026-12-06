# Member A — Detailed phase plan: Understanding & Channels

Scope: `munshi/channels/*`, `munshi/understanding/*`, `munshi/adapters/sie.py`,
`munshi/app.py` + `munshi/api/` (transport), `munshi/channels/sender.py`,
`scripts/warmup.py`, `scripts/sie_smoke.py`, `scripts/cer_eval.py`, `data/cache/`.
Source docs: `docs/PLAN_V2.md` (hours/checkpoints), `docs/CONTRACTS.md` (schemas + signatures),
`docs/STATUS.md` (what is stubbed). Times: H0 kickoff → H36 submit; sleep H16–H21.

---

## 0. Rules before you type anything

1. `git checkout -b a-channels` from clean `main`. `make install && make test` green before starting.
2. **Never edit** `munshi/brain/*`, `munshi/api/brain.py` (B), `munshi/api/product.py` (C),
   `data/seed/*`, `data/labels/*` (C), `munshi/core/schemas.py` + `docs/CONTRACTS.md` (shared — ping first).
3. `make test` must be green on `main` at every checkpoint. Fixture mode works with **no network**.
4. Every external call goes through `munshi/adapters/cache.py::cached()` so replay is offline.
   Never call `sie_sdk` directly from a stage module.
5. Every stage degrades: `try/except → fixture/keyword fallback`, `pipeline.process` never raises.
6. Habit: start each task *"Read docs/CONTRACTS.md and my files. Then …"*, end with *"add a test and run make test"*.
7. Commit `data/cache/` at CP3 — that is the offline demo insurance.

---

## 1. Hour map

| Phase | Hours | Mission | Primary files | Hard gate |
|---|---|---|---|---|
| 0 | H0–2 | SIE key, smoke every model, fix parsing | `.env`, `munshi/adapters/sie.py`, `scripts/sie_smoke.py` | all 9 SIE ops return real output, cached |
| 1 | H2–5 | Real Hindi/Marathi voice notes + CER + language hint | `munshi/channels/transcribe.py`, `scripts/cer_eval.py` | CER table posted; Marathi decision made |
| 2 | H5–8 | Real slip/receipt photos, field regex | `munshi/channels/ocr.py`, `munshi/understanding/extract.py` | ≥90% slip fields right → **CP1 (H8)** |
| 3 | H8–12 | Twilio inbound via background task | `munshi/api/webhook.py`, `munshi/channels/intake.py` | phone voice note on board in <15 s |
| 4 | H12–14 | Warm-up all models in parallel | `scripts/warmup.py` | first on-stage message <15 s |
| 5 | H14–16 | Classification on real text (translate→classify+merge) | `munshi/understanding/classify.py` | ≥85% msg_type on stress set → **CP2 (H20)** |
| 6 | H21–24 | Twilio outbound + judge join QR | `munshi/channels/sender.py`, `scripts/join_qr.py` | Marathi warning lands on second phone |
| 7 | H24–28 | Full live run of 150+, commit cache, wifi-off replay | `data/cache/`, `scripts/warmup.py` | `MUNSHI_MODE=replay` reproduces all → **CP3** |
| 8 | H26–27 | Architecture diagram (SVG + PNG) | `docs/architecture.svg` | PNG exists, handed to C |
| S | H31+ | Voice reply (Kokoro Hindi?) — stretch only | `munshi/channels/sender.py` | skip unless everything above is green |

---

## 2. `.env` required for Member A

Copy `backend/.env.example` → `backend/.env` (gitignored). `dotenv` is loaded by `munshi/core/config.py`.

| Var | Where to get it | Value / example | Needed in phase | Consumed by |
|---|---|---|---|---|
| `MUNSHI_MODE` | you | `fixture` (default, tests) → `live` (Phases 0–7) → `replay` (demo/CP3) | all | `config.MODE`, `adapters/cache.py` |
| `SIE_API_KEY` | console.superlinked.com → API keys, **US region** (EU can't infer) | `sk-sie-…` | 0–7 | `sie.client()`, `config.SIE_API_KEY` |
| `SIE_BASE_URL` | console (serverless) | leave **empty**; `http://localhost:8080` only for local server | 0 | `sie.client()` |
| `SIE_STT_MODEL` / `SIE_OCR_MODEL` / `SIE_RERANK_MODEL` | `docs/PLAN.md` catalog | defaults already in `config.py` (whisper-large-v3-turbo / GLM-OCR / Qwen3-Reranker-0.6B) | 0–2 | `SIE_MODELS[...]` |
| `MUNSHI_SEND_MODE` | you | `simulate` until Phase 6, then `twilio` for the live-out test, back to `simulate` for rehearsals | 6 | `sender.send()` |
| `TWILIO_ACCOUNT_SID` | console.twilio.com | `AC…` | 3, 6 | `intake._download_twilio_media`, `sender.send` |
| `TWILIO_AUTH_TOKEN` | console.twilio.com | `…` | 3, 6 | same |
| `TWILIO_WHATSAPP_FROM` | Console → Messaging → Try it out → WhatsApp | `whatsapp:+14155238886` — **verify sandbox number** | 3, 6 | `sender.send` |
| `CORS_ORIGINS` | frontend URL | `http://localhost:3000` (already in `.env.example`) | 3 | `munshi/app.py` |
| `MUNSHI_CONFIDENCE_THRESHOLD` | shared | `0.75` (leave default) | 5 | B's gate, A's classify |
| `ANTHROPIC_API_KEY` | B's concern | B handles (`ant auth login` preferred) | — | not A |

Model overrides are optional; only touch `config.SIE_MODELS` after testing a substitute in smoke.

**Twilio one-time setup (start in background at H0):** console → Messaging → Try it out → WhatsApp, note
the sandbox number and join code, set the webhook URL to `https://<ngrok>/webhook/twilio` (make tunnel:
`make tunnel` → `ngrok http 8000`). Trial rule: a recipient must send `join <code>` first, and free-form
replies only work within a 24 h window after their last message. Bake `join <code>` into the QR (Phase 6).

---

## 3. Phase 0 (H0–2) — SIE smoke test

**Goal:** replace "wired but never called" with real responses and fix parsing in `munshi/adapters/sie.py`.

**Steps**
1. US-region key in `.env`; confirm `MUNSHI_MODE=live`.
2. Confirm `munshi/api/brain.py` and `product.py` exist and are imported in `munshi/api/__init__.py`
   (already true — verify, then let B/C push `main`; don't edit their routers).
3. Write `scripts/sie_smoke.py` (below). Run it. It prints raw result per op and writes to `data/cache/`.
4. Fix `sie.py` response parsing for each mismatch (the "TO VERIFY" comments in the file mark them):
   - `transcribe` — `ExtractResult["data"]` keys and `language` option; if SDK shape fails, fallback is
     `POST /v1/audio/transcriptions` with `Authorization: Bearer <SIE_API_KEY>`, multipart `file`, `model`.
   - `ocr` — `entities[0].text` markdown vs `data.text`; `format` must be `jpeg` for `.jpg`.
   - `classify` — `classifications[].label/score`; the SDK may return labels verbatim as our descriptions.
   - `extract_entities` — `entities[]` fields (`text,label,score,start,end`).
   - `extract_schema` — GLiNER2 `output_schema` dialect; keep result even if it returns `data` or the whole result.
   - `translate` — MADLAD `<2en>` prefix may need to be a prompt vs `instruction`; check output.
   - `embed` / `rerank` — `encode()[i]["dense"]`, `score()["scores"][i]["item_id"/"score"]` (logits: order only).
   - `guard` — granite-guardian prompt format; current code assumes `Yes`=risky / `No`=safe — verify.
5. `git add data/cache/` and commit the first real results. Smoke is repeatable offline after this.

**Code — `scripts/sie_smoke.py`**

```python
"""Call every model in munshi/adapters/sie.py once in live mode; print raw output.

    MUNSHI_MODE=live python -m scripts.sie_smoke
    MUNSHI_MODE=live python -m scripts.sie_smoke --audio data/media/audio/M11.ogg \
        --image data/media/slips/M01.jpg
"""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from munshi.core import config
from munshi.adapters import sie

SAMPLE = "धुले के पास गणेश की गाड़ी का ब्रेक फेल हो गया है, जलगांव वाला अनार का माल है।"
LABELS = ["location", "truck number", "person", "company", "weight", "money amount"]

def show(name, fn):
    try:
        out = fn()
        print(f"[OK]   {name}: {json.dumps(out, ensure_ascii=False, default=str)[:500]}")
    except Exception as e:
        print(f"[FAIL] {name}: {type(e).__name__}: {e}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--audio", default="data/media/audio/M11.ogg")
    ap.add_argument("--image", default="data/media/slips/M01.jpg")
    a = ap.parse_args()
    root, audio, image = config.ROOT, config.ROOT / a.audio, config.ROOT / a.image
    checks = {
        "stt (hi hint)":   lambda: sie.transcribe(audio, language="hi") if audio.exists() else "NO AUDIO YET",
        "translate":       lambda: sie.translate(SAMPLE, "en"),
        "classify":        lambda: sie.classify(SAMPLE, list(sie.__dict__.get("LABELS", [])) or LABELS),
        "ner":             lambda: sie.extract_entities(SAMPLE, LABELS),
        "schema_extract":  lambda: sie.extract_schema(SAMPLE, {"fields": [{"name": "location"}]}),
        "ocr":             lambda: sie.ocr(image) if image.exists() else "NO IMAGE YET",
        "embed":           lambda: sie.embed([SAMPLE]),
        "rerank":          lambda: sie.rerank(SAMPLE, {"T3": "brake failure near Dhule", "T4": "soybean slip"}),
        "guard":           lambda: sie.guard("नमस्कार, गाड़ी ठीक है।"),
    }
    print(f"mode={config.MODE} key={'set' if config.SIE_API_KEY else 'MISSING'}")
    for name, fn in checks.items():
        show(name, fn)
    print(f"saved calls: {len(sie.USAGE)} -> {config.CACHE}")

if __name__ == "__main__":
    main()
```

If C's recordings/photos are not ready yet, use text from `data/seed/stub_outputs.json` for the
text ops and `python -m scripts.make_media` images for OCR — the point is to exercise every op once
and commit the cache, then re-run with real media in Phases 1–2.

**Test gates**
- `MUNSHI_MODE=live python -m scripts.sie_smoke` → 0 `[FAIL]` lines; `data/cache/sie_*/` non-empty.
- `MUNSHI_MODE=fixture make test` → still 6/6 green (no SDK/network needed).
- `MUNSHI_MODE=replay python -m scripts.sie_smoke` → all ops return cached values.
- Add `tests/test_sie_parsing.py` with captured raw payloads (no network) asserting each wrapper's
  normalisation; run `make test`.

**Done when:** each SIE call returns real output and is saved in `data/cache/`. Post raw outputs in team chat.

---

## 4. Phase 1 (H2–5) — Real voice notes, CER, language hint

**Goal:** Hindi/Marathi `.ogg` from C → usable text; measure error rate; decide what to do about Marathi.

**Steps**
1. C drops `data/media/audio/*.ogg` and updates `labels.json` transcripts to what was **actually said**.
   Ground truth = `labels.json[].transcript`, fallback `stub_outputs.json[].transcript`.
2. Write `scripts/cer_eval.py` (below). Run with and without language hint; report CER per language.
3. Wire the hint into `munshi/channels/transcribe.py`: read language from `fixtures.for_message(msg.id)`
   (seed/recorded messages) or `msg` metadata, and pass `language=` to `sie.transcribe`.
   For a real Twilio voice note there is no label → leave hint `None` (Whisper auto-detect).
   Compare `hi` vs `mr` hints on the Marathi samples; try both and keep the higher-confidence result
   only if it also lowers CER (otherwise auto-detect).
4. `_safe_translate` still translates non-English to `en` via MADLAD; keep it behind try/except.
5. Post the CER table in chat with the Marathi decision (e.g. accept X% and rely on confidence + human gate).

**Code — `scripts/cer_eval.py`**

```python
"""Character error rate of SIE STT vs hand-checked transcripts, per language.

    MUNSHI_MODE=live python -m scripts.cer_eval --hint          # use language hint
    MUNSHI_MODE=replay python -m scripts.cer_eval --hint        # cached run
"""
import argparse, json, re, sys, unicodedata
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from munshi.core import config
from munshi.adapters import sie
from munshi import fixtures

def norm(s: str) -> str:
    s = unicodedata.normalize("NFC", s or "").lower()
    s = re.sub(r"[^\w\s]", "", s)          # keeps Devanagari letters
    return re.sub(r"\s+", " ", s).strip()

def cer(ref: str, hyp: str) -> float:
    r, h = norm(ref), norm(hyp)
    if not r:
        return 0.0 if not h else 1.0
    prev = list(range(len(h) + 1))
    for i, rc in enumerate(r, 1):
        cur = [i]
        for j, hc in enumerate(h, 1):
            cur.append(min(cur[j-1] + 1, prev[j] + 1, prev[j-1] + (rc != hc)))
        prev = cur
    return prev[-1] / len(r)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hint", action="store_true", help="pass language code to Whisper")
    a = ap.parse_args()
    msgs = json.loads((config.SEED / "messages.json").read_text(encoding="utf-8"))
    labels = {x["message_id"]: x for x in json.loads(
        (config.DATA / "labels" / "labels.json").read_text(encoding="utf-8"))}
    rows = defaultdict(list)
    for m in msgs:
        if m.get("kind") != "audio":
            continue
        ref = labels.get(m["id"], {}).get("transcript") or fixtures.for_message(m["id"]).get("transcript")
        path = config.ROOT / m["media_path"]
        if not ref or not path.exists():
            print(f"SKIP {m['id']}: no transcript or no audio file")
            continue
        lang = labels.get(m["id"], {}).get("language") or fixtures.for_message(m["id"]).get("language")
        res = sie.transcribe(path, language=lang if a.hint else None)
        got = (res or {}).get("text", "")
        c = cer(ref, got)
        rows[lang].append(c)
        print(f"{m['id']} [{lang}] CER={c:.3f}  {got[:90]}")
    print("\n=== CER per language ===")
    for lang, vals in sorted(rows.items()):
        print(f"{lang:>4}  n={len(vals)}  mean={sum(vals)/len(vals):.3f}  max={max(vals):.3f}")

if __name__ == "__main__":
    main()
```

**Test gates**
- `MUNSHI_MODE=live python -m scripts.cer_eval --hint` and without `--hint` → table printed,
  each result cached under `data/cache/sie_stt/`.
- `MUNSHI_MODE=replay python -m scripts.cer_eval --hint` → identical numbers, no network.
- `make test` still green; add a unit test for `norm()`/`cer()` (known Hindi/Marathi strings, incl. punctuation).
- `python -m scripts.replay --upto M11` uses real transcripts for audio messages once files exist.

**Done when:** CER table posted with a decision on Marathi; transcripts reach `understand.classify`.

---

## 5. Phase 2 (H5–8) — Real slip/receipt photos → CP1

**Goal:** photos from C → gross/tare/net/slip fields ≥90% right.

**Steps**
1. C photographs slips/receipts into `data/media/`; update `stub_outputs.json`/labels ground truth.
2. `munshi/channels/ocr.py` already calls `sie.ocr`; keep the fallback. In live mode verify markdown from
   real (crumpled/angled) photos. If GLM-OCR fails on a photo, try the documented fallback
   `lightonai/LightOnOCR-2-1B` via `SIE_OCR_MODEL` override in `.env` and re-run.
3. Harden `munshi/understanding/extract.py::regex_fields` for OCR variants — it currently handles
   `gross…<num>`, `tare…`, `net…`, `slip no`. Add:
   - labels `Gross Weight`, `Wt.`, `净`? no — Devanagari slips: `नेट वजन`, `एकूण`, `खाल्ली`;
   - `Vehicle No`, `Vehicle:` as aliases for `truck_no`;
   - `Bill No` / `Receipt No` → `slip_no` for receipts;
   - validate `net ≈ gross - tare` (tolerance ~1%) and attach low score/flag if inconsistent.
   Keep every `FieldValue` score and span (contract requirement).
4. Optional GLiNER2 schema mode (`sie.extract_schema`) for slips — only if regex <90%; it is a
   "should-have", not a gate.
5. Write `scripts/field_eval.py`: for each image message, compare extracted `fields` to `labels.json.fields`,
   print per-key accuracy. Gate on gross/tare/net/slip_no only.

**Code — add to `regex_fields` (sketch)**

```python
SLIP_ALIASES = {
    "gross_weight_kg": [r"gross(?:\s+wt\.?|\s+weight)?", r"एकूण\s*वजन"],
    "tare_weight_kg": [r"tare(?:\s+wt\.?|\s+weight)?", r"खाल्ली"],
    "net_weight_kg":  [r"net(?:\s+wt\.?|\s+weight)?", r"नेट\s*वजन"],
}
for key, pats in SLIP_ALIASES.items():
    for pat in pats:
        if m := re.search(rf"{pat}[^\d]{{0,20}}{NUM}", text or "", re.I):
            f[key] = FieldValue(value=_num(m.group(1)), score=0.9, span=m.group(0))
            break
# consistency guard: never let a wrong net silently reach the money counter
if all(k in f for k in ("gross_weight_kg", "tare_weight_kg", "net_weight_kg")):
    g, t, n = (f[k].value for k in ("gross_weight_kg", "tare_weight_kg", "net_weight_kg"))
    if abs((g - t) - n) > max(1.0, 0.01 * g):
        f["net_weight_kg"] = FieldValue(value=n, score=0.25, span=f["net_weight_kg"].span)
```

**Test gates**
- `MUNSHI_MODE=live python -m scripts.field_eval` → ≥90% on gross/tare/net/slip_no over C's photos.
- `MUNSHI_MODE=replay python -m scripts.field_eval` → same numbers from cache.
- `tests/test_ocr_fields.py`: unit-test CRUMLED/synthetic OCR strings (commas, `₹`, `Wt.`, missing tare,
  inconsistent net) → expected fields + lowered score. Run `make test`.

**Done when:** slip fields ≥90% right → **CP1 (H8)**, with the three heroes still green.

---

## 6. Phase 3 (H8–12) — Live WhatsApp in, <15 s to board

**Goal:** a real phone sends a voice note/photo; the board shows it in <15 s; Twilio gets a fast reply.

**Why change the webhook:** current `webhook.py` calls `pipeline.process(msg)` inline. Media download
(`intake._download_twilio_media`, up to 60 s) + SIE cold start happen before Twilio's 15 s timeout.
Move **all** of it into a FastAPI `BackgroundTasks` job so we return empty TwiML immediately.

**Code — `munshi/api/webhook.py`**

```python
"""Inbound WhatsApp webhook (Member A)."""
from fastapi import APIRouter, BackgroundTasks, Request
from fastapi.responses import PlainTextResponse

from munshi import pipeline
from munshi.channels import intake
from munshi.core.logging import get_logger  # or module-level logging.getLogger(__name__)

router = APIRouter(tags=["channels"])
log = get_logger(__name__)

def _process_form(form: dict) -> None:
    try:
        msg = intake.from_twilio(form)          # download media here, not in the request path
        r = pipeline.process(msg)
        log.info("whatsapp processed id=%s kind=%s trip=%s", msg.id, msg.kind,
                 r.match.trip_id if r.match else None)
    except Exception:
        log.exception("whatsapp background processing failed sid=%s", form.get("MessageSid"))

@router.post("/webhook/twilio")
async def twilio_webhook(request: Request, background_tasks: BackgroundTasks):
    form = dict(await request.form())
    background_tasks.add_task(_process_form, form)
    return PlainTextResponse("<Response></Response>", media_type="application/xml")
```

Notes:
- `pipeline.process` opens its own SQLite connections per save (see `adapters/database.py`), so it is
  safe to run in a worker thread. No shared session to protect.
- `TestClient` executes background tasks before returning, so `tests/test_api.py::test_twilio_webhook…`
  stays green without changes.
- `intake.from_twilio` uses HTTP basic auth `(AccountSid, AuthToken)` — verify the media URL accepts it;
  if Twilio returns 302 to a signed URL, `follow_redirects=True` is already set.
- For dev, `ngrok http 8000` (`make tunnel`) gives the public URL; set it as the sandbox webhook.

**Test gates**
- `make test` → webhook test green (feed contains the injected message).
- Manual: send a voice note from your phone to the sandbox → empty TwiML response in <2 s, board row
  (poll every 4 s) with transcript + action in <15 s. Record the measured time in chat.
- `MUNSHI_MODE=replay` with a captured Twilio form → same result offline.

**Done when:** a voice note sent from your phone appears on the board.

---

## 7. Phase 4 (H12–14) — Warm-up and speed

**Goal:** no cold-start on stage. Warm every SIE model (and Claude, B's part) before going live.

**Code — `scripts/warmup.py`**

```python
"""Prime every external model so the first demo message is fast.

    MUNSHI_MODE=live python -m scripts.warmup
"""
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from munshi.core import config
from munshi.adapters import sie

SAMPLE = "धुले के पास गणेश की गाड़ी का ब्रेक फेल हो गया है।"

def jobs():
    root = config.ROOT
    audio = root / "data/media/audio/M11.ogg"
    image = next((root / "data/media").rglob("*.jpg"), None)
    return {
        "stt":      lambda: sie.transcribe(audio, language="hi") if audio.exists() else "no audio",
        "translate":lambda: sie.translate(SAMPLE, "en"),
        "classify": lambda: sie.classify(SAMPLE, ["status_update", "breakdown_delay", "other"]),
        "ner":      lambda: sie.extract_entities(SAMPLE, ["location", "truck number"]),
        "schema":   lambda: sie.extract_schema(SAMPLE, {"fields": [{"name": "location"}]}),
        "ocr":      lambda: sie.ocr(image) if image else "no image",
        "embed":    lambda: sie.embed([SAMPLE]),
        "rerank":   lambda: sie.rerank(SAMPLE, {"T3": "brake fail near Dhule"}),
        "guard":    lambda: sie.guard(SAMPLE),
    }

def main():
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(fn): name for name, fn in jobs().items()}
        for f in as_completed(futs):
            try:
                f.result()
                print(f"[warm] {futs[f]}")
            except Exception as e:
                print(f"[FAIL] {futs[f]}: {e}")
    print(f"cache={config.CACHE}  committed results={len(sie.USAGE)}")

if __name__ == "__main__":
    main()
```

The `SIEClient` is module-level, and `cached()` writes distinct files per key, so parallel calls are
fine. Keep `max_workers` modest (6) to avoid rate limits. Add these warm payloads to the same
`data/cache/` that `make replay` reads. Coordinate with B: their Claude warm-up can run in the same
script or separately — don't edit B's files.

**Test gates**
- `MUNSHI_MODE=live python -m scripts.warmup` → all `[warm]`, no `[FAIL]`, cache files created.
- `MUNSHI_MODE=replay python -m scripts.warmup` → instant, everything from cache.
- Time a fresh `python -m scripts.replay --upto M11` process → end-to-end first message <15 s.

**Done when:** first live message on stage <15 s.

---

## 8. Phase 5 (H14–16) — Classification on real text → CP2

**Goal:** ≥85% msg_type on C's stress set; keep keyword floor and confidence.

**Steps (all in `munshi/understanding/classify.py`)**
1. Pipeline already joins `msg.text + transcript + ocr` and passes `text_en` (translated) — keep.
2. Prefer SIE zero-shot on **English** text: `sie.classify(text_en or text, list(LABELS))`. Current code
   already does this; verify in live mode it actually returns scores (Phase 0 fix) and that label
   descriptions are mapped back to `MsgType` keys (it inverts `LABELS`).
3. Merge with keyword fallback instead of either/or: `final = 0.7*sie + 0.3*keyword` when both exist,
   pure SIE if only SIE, pure keyword if SIE failed. Guard against a keyword-only spike on sarcasm.
4. Language: keep script detection (`detect_language`) — it is cheap and reliable; don't send to SIE.
   Marathi markers must stay in `MARATHI_MARKERS`; add any that C's real notes contain.
5. Confidence formula: `min(1, top*0.8 + margin*0.5)` — keep, but clamp keyword-only confidence lower
   (e.g. ≤0.6) so B's gate flags uncertain class into the human queue.
6. Write `scripts/classify_eval.py` over `data/seed/messages.json` + `labels.json.msg_type`, grouped by
   `category` (C adds this field to labels). Print accuracy overall and per hard category.

**Code — merge sketch**

```python
    kw = keyword_classify(f"{text or ''} {text_en or ''}", msg.kind)
    try:
        scores = sie.classify(text_en or text, list(LABELS.values()))
        if scores:
            inv = {v: k for k, v in LABELS.items()}
            sie_scores = {inv.get(k, k): v for k, v in scores.items()}
            scores = {k: round(0.7 * sie_scores.get(k, 0) + 0.3 * kw.get(k, 0), 3) for k in LABELS}
            engine = f"sie+keywords:{config.SIE_MODELS['classify']}"
        else:
            scores, engine = kw, "keywords"
    except Exception:
        scores, engine = kw, "keywords"
```

**Test gates**
- `MUNSHI_MODE=live python -m scripts.classify_eval` → ≥85% overall on the stress set.
- `MUNSHI_MODE=replay python -m scripts.classify_eval` → same score from cache.
- `tests/test_classify.py`: mixed script, sarcasm, two trucks in one note → expected `msg_type` and
  `engine` field; `make test` green.

**Done when:** message-type accuracy ≥85% on stress set → **CP2 (H20)** (with B/C's work).

---

## 9. Phase 6 (H21–24) — Live WhatsApp out + judge join QR

**Goal:** an approved message arrives on a real phone; judges can self-join with a QR.

**Steps**
1. `sender.py` already branches on `MUNSHI_SEND_MODE`. Set `.env` to `twilio` for the live-out test;
   verify `TWILIO_WHATSAPP_FROM` is the sandbox number, and that recipient sent `join <code>`.
   Remember: only `POST /api/actions/{id}/decision` may call `send()` — keep that invariant.
2. Send a Marathi warning to the second phone after approving in the dashboard; confirm delivery SID.
3. Generate a join QR as PNG (`scripts/join_qr.py`) and hand it to C for the slide/dashboard.
   Sandbox join is usually a keyword (e.g. `join <code>`), so encode that text in the QR:
   judges scan → message the sandbox → joined.

**Code — `scripts/join_qr.py`**

```python
"""Make a QR judges scan to join the Twilio WhatsApp sandbox.

    python -m scripts.join_qr "join your-code" docs/join_sandbox.png
"""
import sys
import qrcode  # pip install qrcode[pil]  (add to dev group with a heads-up, or use an online-free generator)
def main():
    text = sys.argv[1] if len(sys.argv) > 1 else "join <code>"
    out = sys.argv[2] if len(sys.argv) > 2 else "docs/join_sandbox.png"
    img = qrcode.make(text)
    img.save(out)
    print(f"wrote {out} for {text!r}")

if __name__ == "__main__":
    main()
```

If adding `qrcode` to dependencies needs a shared `pyproject.toml` change, ping the team, or generate the
PNG with any QR tool and commit the image only.

**Test gates**
- Live: approve a `consignee_warning` in `mr`, see it on phone 2; send_result is a Twilio SID.
- `tests/test_sender.py`: patch `twilio.rest.Client` → assert `from_`/`to`/`body` and that `simulate`
  writes `outbox.jsonl` and never calls Twilio. `make test` green.
- Switch back to `MUNSHI_SEND_MODE=simulate` for rehearsals so nothing goes out on stage by accident.

**Done when:** the Marathi warning arrives on a second phone.

---

## 10. Phase 7 (H24–28) — Full live run, cache, offline replay → CP3

**Goal:** all 150+ messages processed once in live mode, cached; wifi-off demo reproduces everything.

**Steps**
1. `MUNSHI_MODE=live MUNSHI_SEND_MODE=simulate python -m scripts.replay` over the full stress set
   (C's `messages.json`). Every SIE/Claude call writes to `data/cache/`.
2. `git add data/cache/` and commit. Verify cache size and that no secrets are committed.
3. Wifi off, `MUNSHI_MODE=replay make replay` → every result identical (diff saved JSON).
4. Re-run `make test` and `make eval` on fixture — untouched.
5. Hand B the `USAGE`/timings for the comparison table; hand C the timing numbers.

**Test gates**
- `MUNSHI_MODE=replay python -m scripts.replay` with network disabled → 0 errors, all actions produced.
- `MUNSHI_MODE=replay python -m scripts.cer_eval` → same CER as live →
  `MUNSHI_MODE=replay python -m scripts.field_eval` → same fields.
- `make test` + `make eval` green.

**Done when:** `MUNSHI_MODE=replay` reproduces everything offline → **CP3 (H30)**. Code freeze H31.

---

## 11. Phase 8 (H26–27) — Architecture diagram

**Goal:** SVG + PNG for the deck; A owns the drawing because they know the real call graph.

**Source flow to draw:** phone (Twilio) → `/webhook/twilio` (BackgroundTasks) → `intake` →
`channels/{transcribe,ocr}` → `understanding/{classify,extract}` → `pipeline.process` →
`brain/{matcher,actions,contracts,drafting,gate}` → `/api/actions/{id}/decision` → `sender.send` → phone.
Side boxes: SIE models (whisper, GLM-OCR, MADLAD, GLiClass, GLiNER, bge-m3, reranker, guardian),
Claude (draft/baseline), `data/cache` (offline replay), SQLite, Next.js dashboard.
Write `docs/architecture.svg` by hand or via the prompt *"Draw an SVG architecture diagram from README.md"*
then export PNG (`rsvg-convert`/Inkscape/Chrome screenshot) and hand to C.

---

## 12. Stretch (after CP3 only) — voice reply

Check whether SIE's `Kokoro-82M` speaks Hindi (`generate` with Hindi text) and whether Twilio can play a
public audio URL (`<Response><Play>URL</Play></Response>`). If Hindi is bad or Marathi absent → skip.
Do not let this touch the approved-flow invariant.

---

## 13. Testing gate cheat sheet

```bash
cd backend
make test                                    # 6+ tests, always green, fixture mode
MUNSHI_MODE=live python -m scripts.sie_smoke     # every SIE op real, cache written
MUNSHI_MODE=live python -m scripts.cer_eval --hint
MUNSHI_MODE=live python -m scripts.field_eval
MUNSHI_MODE=live python -m scripts.warmup
MUNSHI_MODE=live python -m scripts.classify_eval
MUNSHI_MODE=live python -m scripts.replay      # full 150+, cache committed
MUNSHI_MODE=replay <same commands>             # identical output, wifi off
make eval                                     # B's scoring, must stay green
```

Rule for every change: add a test, run `make test`, then run the mode-specific script above.

---

## 14. Handoffs

- **→ B (H0–2):** confirm live SIE `rerank` and `embed` work (matching + learning depend on them); send
  the `sie.USAGE` timing format and cache paths; B can turn on rerank/learning once smoke is green.
- **→ C (H2–8):** request `data/media/audio/*.ogg` + `labels.json` real transcripts, slip photos,
  stress set with `category`; return CER table, ≥90% field accuracy, join QR PNG, architecture PNG.
- **→ all (H24–30):** commit `data/cache/`, demo timing numbers, replay-with-wifi-off proof.

---

## 15. Risks and mitigations

| Risk | Mitigation |
|---|---|
| SIE cold start / rate limit on stage | `scripts/warmup.py` before demo; `replay` fallback cached |
| SIE response shape differs from guesses | smoke prints raw output; fix wrappers in `sie.py` only; never change stage signatures |
| Marathi Whisper poor | language hint `mr` vs `hi` measured by CER; confidence + human gate catches errors; disclose error rate on slide |
| Twilio media download blocks webhook | `BackgroundTasks`; Twilio gets empty TwiML in <2 s |
| Trial sandbox 24 h window / join required | QR with `join <code>`; fresh join right before the demo; send-mode back to `simulate` for rehearsal |
| wifi / Twilio / Claude down mid-demo | `MUNSHI_MODE=replay`; dashboard "Next" button; outbox instead of phone; pre-recorded video as last resort |
| Cache keys drift when model IDs change | keep `SIE_MODELS` pinned in `config.py`; changing them invalidates cache — only do it before Phase 7 |
