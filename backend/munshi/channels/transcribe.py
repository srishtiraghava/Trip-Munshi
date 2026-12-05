"""Voice note -> Transcript. Owner: Member A.

live/replay: SIE Whisper (openai/whisper-large-v3-turbo) + MADLAD translation to English.
fixture    : data/seed/stub_outputs.json.
"""
from __future__ import annotations

from munshi.core import config
from munshi import fixtures
from munshi.adapters import sie
from munshi.core.schemas import Message, Transcript


def transcribe(msg: Message) -> Transcript | None:
    if msg.kind != "audio":
        return None
    stub = fixtures.for_message(msg.id)
    try:
        res = sie.transcribe(config.ROOT / msg.media_path) if msg.media_path else None
    except Exception as e:  # network / API shape -> fall back, never crash the pipeline
        res = None
        stub = {**stub, "_error": f"stt: {e}"}
    if res and res.get("text"):
        text = res["text"].strip()
        lang = res.get("language") or stub.get("language") or "unknown"
        text_en = _safe_translate(text) if lang != "en" else text
        return Transcript(message_id=msg.id, text=text, text_en=text_en, language=_norm(lang),
                          confidence=0.8, engine=f"sie:{config.SIE_MODELS['stt']}")
    if "transcript" in stub:
        return Transcript(message_id=msg.id, text=stub["transcript"], text_en=stub.get("transcript_en"),
                          language=stub.get("language", "unknown"), confidence=0.9, engine="fixture")
    return Transcript(message_id=msg.id, text="", language="unknown", confidence=0.0, engine="none")


def _safe_translate(text: str) -> str | None:
    try:
        return sie.translate(text, "en")
    except Exception:
        return None


def _norm(lang: str) -> str:
    lang = lang.lower()
    return {"hindi": "hi", "marathi": "mr", "english": "en"}.get(lang, lang if lang in ("hi", "mr", "en") else "unknown")
