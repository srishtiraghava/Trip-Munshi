"""Wake every SIE model (serverless cold start can take a minute) in parallel + Claude.

    python -m scripts.warmup          # run ~2 min before the demo
Uses live mode but bypasses the cache so the models really get hit.
"""
import os
import time
from concurrent.futures import ThreadPoolExecutor

os.environ["MUNSHI_MODE"] = "live"
from munshi.adapters import llm, sie  # noqa: E402
from munshi.core import config  # noqa: E402

config.MODE = "live"
IMG = next(iter(sorted(config.MEDIA.rglob("*.jpg"))), None)
AUD = next(iter(sorted((config.MEDIA / "audio").glob("*.ogg"))), None)
LABELS = ["breakdown_delay", "status_update"]
from sie_sdk.types import Item  # noqa: E402

M = config.SIE_MODELS
c = sie.client
CALLS = {
    "classify": lambda: c().extract(M["classify"], Item(text="warmup"), labels=LABELS),
    "ner": lambda: c().extract(M["ner"], Item(text="warmup Dhule"), labels=["location"]),
    "translate": lambda: c().generate(M["translate"], "<2en> नमस्ते", max_new_tokens=8, temperature=0.0),
    "embed": lambda: c().encode(M["embed"], [Item(text="warmup")]),
    "rerank": lambda: c().score(M["rerank"], Item(text="a"), [Item(id="x", text="b")]),
    "ocr": lambda: c().extract(M["ocr"], Item(images=[{"data": IMG.read_bytes(), "format": "jpeg"}]), labels=[]) if IMG else None,
    "stt": lambda: c().extract(M["stt"], Item(audio=str(AUD)), options={"language": "hi"}) if AUD else None,
    "claude": lambda: llm.client().messages.create(model=config.ANTHROPIC_MODEL, max_tokens=8,
                                                  messages=[{"role": "user", "content": "hi"}]),
}


def run(name, fn):
    t = time.perf_counter()
    try:
        fn()
        return name, "ok", time.perf_counter() - t
    except Exception as e:
        return name, f"FAIL {type(e).__name__}: {str(e)[:80]}", time.perf_counter() - t


if __name__ == "__main__":
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=len(CALLS)) as ex:
        for name, status, dt in ex.map(lambda kv: run(*kv), CALLS.items()):
            print(f"{name:<10} {dt:5.1f}s  {status}")
    print(f"total {time.perf_counter() - t0:.1f}s")
