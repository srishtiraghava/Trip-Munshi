"""Voice note -> Transcript. Owner: Member A.

live/replay: SIE Whisper (openai/whisper-large-v3-turbo) + MADLAD translation to English.
fixture    : data/seed/stub_outputs.json.
"""
from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor

from munshi.core import config
from munshi import fixtures
from munshi.adapters import sie
from munshi.core.schemas import Message, Transcript


def transcribe(msg: Message) -> Transcript | None:
    if msg.kind != "audio":
        return None
    stub = fixtures.for_message(msg.id)
    try:
        res = sie.transcribe(config.ROOT / msg.media_path, language=_hint(msg)) if msg.media_path else None
    except Exception as e:  # network / API shape -> fall back, never crash the pipeline
        res = None
        stub = {**stub, "_error": f"stt: {e}"}
    if res and res.get("text"):
        text = res["text"].strip()
        lang = _hint(msg) or res.get("language") or stub.get("language") or "unknown"
        if lang == "en":
            text_en = text
        elif _norm(lang) == "pa":  # script rewrite and translation are independent: run together
            with ThreadPoolExecutor(max_workers=2) as ex:
                f_en, f_pa = ex.submit(_safe_translate, text), ex.submit(_to_gurmukhi, text)
                text_en, text = f_en.result(), f_pa.result()
        else:
            text_en = _safe_translate(text)
        return Transcript(message_id=msg.id, text=text, text_en=text_en, language=_norm(lang),
                          confidence=0.8, engine=f"sie:{config.SIE_MODELS['stt']}")
    if "transcript" in stub:
        return Transcript(message_id=msg.id, text=stub["transcript"], text_en=stub.get("transcript_en"),
                          language=stub.get("language", "unknown"), confidence=0.9, engine="fixture")
    return Transcript(message_id=msg.id, text="", language="unknown", confidence=0.0, engine="none")


def _hint(msg: Message) -> str | None:
    """Sender's known language -> Whisper hint (stops Punjabi coming back in Devanagari)."""
    from munshi.adapters import database as db
    p = db.party_by_phone(msg.sender_phone)
    return {"pa": "pa", "hi": "hi"}.get(p.language) if p else None


def _to_gurmukhi(text: str) -> str:
    """Whisper returns Punjabi in Devanagari; rewrite it in Gurmukhi (Claude). Falls back to the original."""
    if not re.search(r"[ऀ-ॿ]", text):
        return text
    try:
        from munshi.adapters import llm
        out = llm.complete_json(
            system="Rewrite the given Punjabi text in Gurmukhi script. Keep the words and meaning; only change the script. "
                   "Return JSON {\"text\": ...}.",
            user=text, schema={"type": "object", "properties": {"text": {"type": "string"}},
                               "required": ["text"], "additionalProperties": False}, op="gurmukhi")
        if out and out.get("text") and re.search(r"[਀-੿]", out["text"]):
            return out["text"].strip()
    except Exception:
        pass
    return text


def _safe_translate(text: str) -> str | None:
    try:
        return sie.translate(text, "en")
    except Exception:
        return None


def _norm(lang: str) -> str:
    lang = lang.lower()
    return {"hindi": "hi", "punjabi": "pa", "english": "en"}.get(lang, lang if lang in ("hi", "pa", "en") else "unknown")
