"""Message type + language. Owner: Member A.

SIE: zero-shot GLiClass (knowledgator/gliclass-instruct-large-v1.0) on the English text
(translation first, because no multilingual GLiClass is on serverless). Language: script detection
(Devanagari => hi/mr, disambiguated by Marathi marker words) - cheap and reliable; SIE not needed.
Fallback: keyword rules below (also our "no-model" floor in the eval).
"""
from __future__ import annotations

import re

from munshi.core import config
from munshi.adapters import sie
from munshi.core.schemas import Classification, Message, MsgType

# Label descriptions sent to the zero-shot classifier (descriptions beat bare labels).
LABELS: dict[MsgType, str] = {
    "status_update": "driver reports truck location or progress on the road",
    "breakdown_delay": "truck breakdown, accident, puncture, brake failure, traffic jam or police delay",
    "arrival_unloading": "truck reached destination, waiting to unload, or unloading done",
    "weighbridge_slip": "weighbridge slip showing gross, tare and net weight",
    "expense_receipt": "bill or receipt for diesel, toll, repair or food",
    "shortage_claim": "receiver complains goods are short, missing or damaged",
    "payment_query": "asking about payment, freight balance, due amount or promising to pay",
    "other": "greeting or unrelated chat",
}

KEYWORDS: dict[MsgType, list[str]] = {
    "breakdown_delay": ["brake", "break fail", "puncture", "breakdown", "kharab", "accident", "jam", "police",
                        "बंद", "खराब", "ब्रेक", "पंक्चर"],
    "arrival_unloading": ["pahunch", "pohoch", "reached", "unload", "khali", "पहुंच", "पोहोचलो", "खाली", "waiting", "khadi", "खड़ी", "उतरा", "उभा", "standing", "unloading"],
    "shortage_claim": ["short", "kam aaya", "kami", "quintal", "missing", "damage", "कमी", "कम"],
    "payment_query": ["payment", "paisa", "paise", "balance", "due", "transfer", "पैसे", "पेमेंट"],
    "expense_receipt": ["diesel", "toll", "bill", "receipt", "डीजल"],
    "weighbridge_slip": ["weighbridge", "kanta", "kaanta", "gross", "tare", "net wt", "dharm kanta"],
    "status_update": ["nikal", "nikla", "cross", "chal", "on the way", "nikle", "निकल", "निघालो"],
}

MARATHI_MARKERS = ["आहे", "आहोत", "झाला", "झाली", "निघालो", "पोहोचलो", "नाही", "उद्या", "आम्ही", "ahe", "zala", "nighalo"]


def detect_language(text: str) -> str:
    if not text:
        return "unknown"
    if re.search(r"[ऀ-ॿ]", text):
        return "mr" if any(m in text for m in MARATHI_MARKERS) else "hi"
    lower = text.lower()
    if any(m in lower for m in MARATHI_MARKERS):
        return "mr"
    hinglish = ["hai", "nahi", "kal", "gaadi", "bhai", "kya", "mein", "ho gaya", "raha", "aaya"]
    return "hinglish" if any(re.search(rf"\b{w}\b", lower) for w in hinglish) else "en"


def keyword_classify(text: str, kind: str) -> dict[str, float]:
    lower = (text or "").lower()
    scores = {k: 0.0 for k in LABELS}
    for label, kws in KEYWORDS.items():
        hits = sum(1 for k in kws if k in lower)
        scores[label] = min(1.0, 0.45 + 0.2 * hits) if hits else 0.0
    if kind == "image" and max(scores.values()) == 0:
        scores["weighbridge_slip"] = 0.5
    if max(scores.values()) == 0:
        scores["other"] = 0.4
    return scores


def classify(msg: Message, text: str, text_en: str | None = None) -> Classification:
    lang = detect_language(text or msg.text or "")
    scores, engine = None, "keywords"
    try:
        scores = sie.classify(text_en or text, list(LABELS.values()))
        if scores:
            inv = {v: k for k, v in LABELS.items()}
            scores = {inv.get(k, k): v for k, v in scores.items()}
            engine = f"sie:{config.SIE_MODELS['classify']}"
    except Exception:
        scores = None
    if not scores:
        scores = keyword_classify(f"{text or ''} {text_en or ''}", msg.kind)
    best = max(scores, key=scores.get)
    ranked = sorted(scores.values(), reverse=True)
    margin = ranked[0] - (ranked[1] if len(ranked) > 1 else 0)
    conf = round(min(1.0, ranked[0] * 0.8 + margin * 0.5), 3)
    return Classification(message_id=msg.id, msg_type=best, language=lang, scores=scores,
                          confidence=conf, engine=engine)
