"""Call every adapters/sie.py function once (live) and print raw results.  python -m scripts.sie_smoke"""
import os
os.environ["MUNSHI_MODE"] = "live"
import time, traceback
from munshi.adapters import sie, llm
from munshi.core import config

config.MODE = "live"
TXT = "धुले के पास गणेश की गाड़ी का ब्रेक फेल हो गया है"
IMG = next(iter(sorted((config.MEDIA).rglob("*.jpg"))), None)
AUD = next(iter(sorted((config.MEDIA).rglob("*.ogg"))), None)
CALLS = {
    "translate": lambda: sie.translate(TXT),
    "classify": lambda: sie.classify("brake failed near Dhule", ["breakdown_delay", "status_update", "payment_query"]),
    "ner": lambda: sie.extract_entities("Truck MH15JK9034 reached Dhule", ["truck_no", "location"]),
    "schema": lambda: sie.extract_schema("Net weight 14500 kg slip 4412", {"type": "object", "properties": {"net_weight_kg": {"type": "string"}, "slip_no": {"type": "string"}}}),
    "embed": lambda: [len(v) for v in sie.embed([TXT])],
    "rerank": lambda: sie.rerank("brake fail Dhule", {"T3": "Nashik to Jalgaon via Dhule", "T1": "Pune to Delhi"}),
    "guard": lambda: sie.guard("Please pay the overdue balance."),
    "ocr": lambda: sie.ocr(IMG) if IMG else "no image",
    "stt": lambda: sie.transcribe(AUD, "hi") if AUD else "no audio",
    "claude": lambda: llm.complete_json("Reply JSON", "say hi", {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"], "additionalProperties": False}),
}
for name, fn in CALLS.items():
    t = time.time()
    try:
        print(f"[{name}] {time.time()-t:.1f}s", repr(fn())[:400], flush=True)
    except Exception as e:
        print(f"[{name}] FAIL {type(e).__name__}: {str(e)[:300]}", flush=True)
