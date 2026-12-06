"""Message type + language. Owner: Member A.

SIE: zero-shot GLiClass (knowledgator/gliclass-instruct-large-v1.0) on the English text
(translation first, because no multilingual GLiClass is on serverless). Language: script detection
(Devanagari => hi, Gurmukhi => pa) - cheap and reliable; SIE not needed.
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
                        "बंद", "खराब", "ब्रेक", "पंक्चर", "ਬ੍ਰੇਕ", "ਪੰਕਚਰ", "ਜਾਮ", "जाम", "पुलिस", "ਪੁਲਿਸ", "stuck"],
    "arrival_unloading": ["pahunch", "pohoch", "reached", "unload", "khali", "पहुंच", "पोहोचलो", "खाली", "waiting", "khadi", "खड़ी", "खड़ा", "उतरा", "since yesterday", "labour", "emptied", "उभा", "ਖੜ੍ਹ", "ਖਾਲੀ", "standing", "unloading"],
    "shortage_claim": ["short", "kam aaya", "kami", "quintal", "damage", "deduct", "कमी", "कम आया", "कम निकला", "कटौती", "ਘੱਟ", "ਘਾਟ", "ਕੰਡੇ"],
    "payment_query": ["payment", "paisa", "paise", "balance", "due", "transfer", "पैसे", "पेमेंट", "ਪੈਸੇ", "ਭੁਗਤਾਨ"],
    "expense_receipt": ["diesel", "toll", "bill", "receipt", "डीजल"],
    "weighbridge_slip": ["weighbridge", "kanta", "kaanta", "gross", "tare", "net wt", "dharm kanta"],
    "status_update": ["nikal", "nikla", "cross", "chal", "on the way", "nikle", "निकल", "निघालो", "ਜਾ ਰਿਹਾ", "ਛੱਡ", "पार कर", "ਲੰਘ", "ਨਿਕਲ", "crossed", "left ", "moving"],
}

PUNJABI_MARKERS = ["tusi", "sanu", "assi", "kithe", "haige", "hega", "paaji", "veer", "ki haal", "pahunch gaye ae"]


def detect_language(text: str) -> str:
    if not text:
        return "unknown"
    if re.search(r"[਀-੿]", text):
        return "pa"
    if re.search(r"[ऀ-ॿ]", text):
        return "hi"
    lower = text.lower()
    if any(re.search(rf"\b{m}\b", lower) for m in PUNJABI_MARKERS):
        return "pa"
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
        t = (text or "").strip()
        # emoji / one-word acks / greetings are confidently "other"; longer unknown text stays low-confidence
        scores["other"] = 0.95 if (len(t) <= 14 or not re.search(r"[^\W\d_]{3,}", t) or
                                   re.search(r"good morning|namaste|ram ram|jai hind", t, re.I)) else 0.4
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
    kw = keyword_classify(f"{text or ''} {text_en or ''}", msg.kind)
    if not scores:
        scores = kw
    else:  # merge: model carries the meaning, keywords catch domain terms the model misses
        scores = {k: round(0.3 * scores.get(k, 0.0) + 0.7 * kw.get(k, 0.0), 4) for k in LABELS}
        if msg.kind != "image":  # a weighbridge slip / receipt is a photo; chat text that mentions it is not
            scores["weighbridge_slip"] *= 0.3
            scores["expense_receipt"] *= 0.5
    best = max(scores, key=scores.get)
    ranked = sorted(scores.values(), reverse=True)
    margin = ranked[0] - (ranked[1] if len(ranked) > 1 else 0)
    conf = round(min(1.0, ranked[0] * 0.7 + margin * 1.2), 3)  # clear winner over runner-up => confident
    return Classification(message_id=msg.id, msg_type=best, language=lang, scores=scores,
                          confidence=conf, engine=engine)
