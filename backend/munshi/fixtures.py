"""Fixture outputs so every stage works with zero network.

data/seed/stub_outputs.json maps message_id -> {"transcript": ..., "language": ..., "ocr": ...}.
Member C writes these alongside the labels (they are the "perfect STT/OCR" stand-in).
"""
import json
from functools import lru_cache

from munshi.core import config


@lru_cache(maxsize=1)
def stub_outputs() -> dict:
    p = config.SEED / "stub_outputs.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def for_message(mid: str) -> dict:
    return stub_outputs().get(mid, {})
