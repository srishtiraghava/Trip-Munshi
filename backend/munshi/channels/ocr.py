"""Photo -> OCRResult. Owner: Member A.

live/replay: SIE GLM-OCR (zai-org/GLM-OCR, serverless). Fallback model: lightonai/LightOnOCR-2-1B.
fixture    : data/seed/stub_outputs.json["ocr"].
"""
from __future__ import annotations

from munshi.core import config
from munshi import fixtures
from munshi.adapters import sie
from munshi.core.schemas import Message, OCRResult


def read_image(msg: Message) -> OCRResult | None:
    if msg.kind != "image":
        return None
    try:
        text = sie.ocr(config.ROOT / msg.media_path) if msg.media_path else None
    except Exception:
        text = None
    if text:
        return OCRResult(message_id=msg.id, text=text, confidence=0.8, engine=f"sie:{config.SIE_MODELS['ocr']}")
    stub = fixtures.for_message(msg.id)
    if "ocr" in stub:
        return OCRResult(message_id=msg.id, text=stub["ocr"], confidence=0.9, engine="fixture")
    return OCRResult(message_id=msg.id, text="", confidence=0.0, engine="none")
