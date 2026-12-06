"""Thin wrapper over the Superlinked SIE Python SDK (`pip install sie-sdk`).

Every call here is documented at superlinked.com/docs (checked 2026-12-05):
  client.encode(model, items, output_types=..., is_query=...)       -> {"dense": ...}
  client.score(model, query: Item, items: list[Item], instruction=) -> {"scores": [{item_id, score, rank}]}
  client.extract(model, items, labels=, output_schema=, instruction=, options=)
        -> {"entities": [{text,label,score,start,end}], "classifications": [{label,score}], "data": {...}}
  client.generate(model, prompt, max_new_tokens=, temperature=)     -> {"text": ...}
OCR: extract("zai-org/GLM-OCR", Item(images=[{"data": bytes, "format": "png"}])) -> entities[0].text = markdown

Audio: Item has an `audio` slot ({data, format, sample_rate}); SDK extract() converts it (checked in source).
Whisper results land in ExtractResult["data"] (docs). Exact "data" keys TO VERIFY with one real call. The server also exposes an
OpenAI-compatible POST /v1/audio/transcriptions, used as fallback.

All functions return plain dicts/lists and go through clients.cache so replay mode is offline.
Owner: Member A.
"""
from __future__ import annotations

import base64
import time
from pathlib import Path
from typing import Any

from munshi.core import config
from munshi.adapters.cache import cached

_client = None
USAGE: list[dict] = []  # appended per real call: {"op", "model", "ms"} - eval harness reads this


def client():
    global _client
    if _client is None:
        from sie_sdk import SIEClient  # imported lazily so fixture mode needs no SDK
        kw = {"api_key": config.SIE_API_KEY} if config.SIE_API_KEY else {}
        _client = SIEClient(config.SIE_BASE_URL or None, **kw)
    return _client


def _item(**kw):
    from sie_sdk.types import Item
    return Item(**kw)


def _plain(x: Any) -> Any:
    """Make SDK results JSON-safe (numpy arrays -> lists)."""
    if hasattr(x, "tolist"):
        return x.tolist()
    if isinstance(x, dict):
        return {k: _plain(v) for k, v in x.items() if k not in ("request", "timing")}
    if isinstance(x, (list, tuple)):
        return [_plain(v) for v in x]
    return x


def _timed(op: str, model: str, fn):
    t = time.perf_counter()
    out = _plain(fn())
    USAGE.append({"op": op, "model": model, "ms": (time.perf_counter() - t) * 1000})
    return out


# ---------------- public API ----------------
def classify(text: str, labels: list[str], model: str | None = None) -> dict[str, float] | None:
    """Zero-shot classification. Returns {label: score} or None if unavailable."""
    model = model or config.SIE_MODELS["classify"]
    res = cached("sie_classify", [model, text, labels], lambda: _timed(
        "classify", model, lambda: client().extract(
            model, _item(text=text), labels=labels, options={"overflow_policy": "truncate_text"})))
    if not res:
        return None
    return {c["label"]: float(c["score"]) for c in res.get("classifications", [])}


def extract_entities(text: str, labels: list[str], model: str | None = None) -> list[dict] | None:
    """Zero-shot NER (GLiNER). Returns [{text,label,score,start,end}]."""
    model = model or config.SIE_MODELS["ner"]
    res = cached("sie_ner", [model, text, labels], lambda: _timed(
        "extract", model, lambda: client().extract(model, _item(text=text), labels=labels)))
    return None if res is None else res.get("entities", [])


def extract_schema(text: str, output_schema: dict, model: str | None = None) -> dict | None:
    """GLiNER2 schema mode -> ExtractResult['data']. Schema must be {"type":"object","properties":{name:{"type":"string"}}} (verified live)."""
    model = model or config.SIE_MODELS["schema_extract"]
    res = cached("sie_schema", [model, text, output_schema], lambda: _timed(
        "extract", model, lambda: client().extract(model, _item(text=text), output_schema=output_schema)))
    return None if res is None else res.get("data") or res


def ocr(image_path: str | Path, model: str | None = None) -> str | None:
    """Image -> markdown text."""
    model = model or config.SIE_MODELS["ocr"]
    p = Path(image_path)
    fmt = p.suffix.lstrip(".").lower().replace("jpg", "jpeg")
    res = cached("sie_ocr", [model, p.name, p.stat().st_size if p.exists() else 0], lambda: _timed(
        "ocr", model, lambda: client().extract(
            model, _item(images=[{"data": p.read_bytes(), "format": fmt}]), labels=[])))
    if not res:
        return None
    ents = res.get("entities") or []
    return ents[0]["text"] if ents else (res.get("data") or {}).get("text")


def transcribe(audio_path: str | Path, language: str | None = None, model: str | None = None) -> dict | None:
    """Audio -> {"text": ...}.
    Primary: client.extract(whisper, Item(audio=path)) - the SDK's extract() converts `audio` items to wire
    format (verified in sie_sdk/client/sync.py); Whisper output lands in ExtractResult["data"] (docs).
    Fallback: OpenAI-compatible POST /v1/audio/transcriptions (multipart shape TO VERIFY)."""
    model = model or config.SIE_MODELS["stt"]
    p = Path(audio_path)

    def call():
        try:
            opts = {"language": language} if language else None
            res = _plain(client().extract(model, _item(audio=str(p)), options=opts))
            data = res.get("data") or {}
            text = data.get("text") if isinstance(data, dict) else None
            if text:
                return {"text": text, **{k: v for k, v in data.items() if k != "text"}}
        except Exception:
            pass
        import httpx
        base = (config.SIE_BASE_URL or "https://api.superlinked.com").rstrip("/")
        data = {"model": model}
        if language:
            data["language"] = language
        r = httpx.post(f"{base}/v1/audio/transcriptions",
                       headers={"Authorization": f"Bearer {config.SIE_API_KEY}"},
                       data=data, files={"file": (p.name, p.read_bytes())}, timeout=180)
        r.raise_for_status()
        return r.json()

    return cached("sie_stt", [model, p.name, p.stat().st_size if p.exists() else 0, language],
                  lambda: _timed("transcribe", model, call))


def translate(text: str, target: str = "en", model: str | None = None) -> str | None:
    """MADLAD-400 uses a '<2xx>' target-language prefix (model-card convention; TO VERIFY via SIE)."""
    model = model or config.SIE_MODELS["translate"]
    res = cached("sie_translate", [model, text, target], lambda: _timed(
        "generate", model, lambda: client().generate(model, f"<2{target}> {text}", max_new_tokens=256, temperature=0.0)))
    return None if res is None else res.get("text")


def embed(texts: list[str], is_query: bool = False, model: str | None = None) -> list[list[float]] | None:
    model = model or config.SIE_MODELS["embed"]
    res = cached("sie_embed", [model, texts, is_query], lambda: _timed(
        "encode", model, lambda: client().encode(model, [_item(text=t) for t in texts], is_query=is_query)))
    return None if res is None else [r["dense"] for r in res]


def rerank(query: str, docs: dict[str, str], instruction: str | None = None,
           model: str | None = None) -> dict[str, float] | None:
    """Cross-encoder rerank. docs = {doc_id: text}. Returns {doc_id: raw_score} (logits: order only)."""
    model = model or config.SIE_MODELS["rerank"]
    res = cached("sie_rerank", [model, query, docs, instruction], lambda: _timed(
        "score", model, lambda: client().score(
            model, _item(text=query), [_item(id=k, text=v) for k, v in docs.items()], instruction=instruction)))
    return None if res is None else {s["item_id"]: float(s["score"]) for s in res["scores"]}


def guard(text: str, model: str | None = None) -> dict | None:
    """Safety check on an outbound draft via granite-guardian (generate). Prompt format TO VERIFY."""
    model = model or config.SIE_MODELS["guard"]
    def call():
        try:
            return _timed("guard", model, lambda: client().generate(model, text, max_new_tokens=8, temperature=0.0))
        except Exception as e:  # serverless guardian currently rejects free text ("no valid thresholded verdict")
            return {"text": "", "error": str(e)[:120]}

    res = cached("sie_guard", [model, text], call)
    if res is not None and not res.get("text"):
        return None  # unavailable -> deterministic guardrails only
    if res is None:
        return None
    verdict = (res.get("text") or "").strip().lower()
    return {"safe": verdict.startswith("no"), "raw": verdict}  # guardian answers Yes(=risky)/No


def audio_b64(path: str | Path) -> str:
    return base64.b64encode(Path(path).read_bytes()).decode()
