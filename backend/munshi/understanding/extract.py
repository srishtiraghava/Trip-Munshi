"""Field extraction from transcripts / OCR text. Owner: Member A.

SIE: GLiNER multilingual NER (urchade/gliner_multi-v2.1) with our label set, each entity carries a
0..1 score we keep. Numbers on slips (gross/tare/net) are parsed by regex from OCR markdown - regex is
more reliable than NER for "Net Wt: 24,850 kg"; NER finds place names, party names, issues.
Optional upgrade (should-have): GLiNER2 schema mode (fastino/gliner2-large-v1) for slips.
"""
from __future__ import annotations

import re

from munshi.core import config
from munshi.adapters import sie
from munshi.core.schemas import Classification, ExtractedFields, FieldValue, Message

NER_LABELS = ["location", "city", "truck number", "vehicle problem", "person", "company",
              "money amount", "weight", "goods"]
LABEL_TO_FIELD = {"location": "location", "city": "location", "truck number": "truck_no",
                  "vehicle problem": "issue", "company": "party_name", "person": "person",
                  "money amount": "amount_inr", "weight": "weight_text", "goods": "cargo"}

KNOWN_PLACES = ["Nashik", "Dhule", "Malegaon", "Pune", "Mumbai", "Bhiwandi", "Nagpur", "Aurangabad",
                "Indore", "Surat", "Jalgaon", "Ahmednagar", "Solapur", "Kolhapur", "Shirpur", "Sendhwa",
                "Chalisgaon", "Thane", "Amravati", "Akola", "Jalna", "Lonavala", "Panvel", "Saputara",
                "Lasalgaon", "Pimpalgaon",
                "नाशिक", "धुळे", "धुले", "मालेगाव", "पुणे", "मुंबई", "भिवंडी", "नागपूर", "इंदौर", "सूरत", "जळगाव"]
DEV_TO_LATIN = {"नाशिक": "Nashik", "धुळे": "Dhule", "धुले": "Dhule", "मालेगाव": "Malegaon", "पुणे": "Pune",
                "मुंबई": "Mumbai", "भिवंडी": "Bhiwandi", "नागपूर": "Nagpur", "इंदौर": "Indore", "सूरत": "Surat",
                "जळगाव": "Jalgaon"}

ISSUES = [(r"brake\s*fail|ब्रेक\s*फेल", "brake failure"), (r"puncture|पंक्चर", "tyre puncture"),
          (r"\bjam\b|जाम|कोंडी", "traffic jam"), (r"police|पुलिस|पोलीस", "police checking"),
          (r"accident|एक्सीडेंट|अपघात", "accident"), (r"kharab|खराब|बिघाड|breakdown", "vehicle breakdown")]

TRUCK_RE = re.compile(r"\b(MH|GJ|MP|RJ|KA)[\s-]?(\d{1,2})[\s-]?([A-Z]{1,3})[\s-]?(\d{3,4})\b", re.I)
NUM = r"([\d,]+(?:\.\d+)?)"


def _num(s: str) -> float:
    return float(s.replace(",", ""))


def regex_fields(text: str) -> dict[str, FieldValue]:
    f: dict[str, FieldValue] = {}
    trucks = list(dict.fromkeys("".join(m.groups()).upper() for m in TRUCK_RE.finditer(text or "")))
    if trucks:
        m = TRUCK_RE.search(text)
        f["truck_no"] = FieldValue(value=trucks[0], score=0.95, span=m.group(0))
        if len(trucks) > 1:  # two trucks in one message: matcher must not guess
            f["extra_truck_no"] = FieldValue(value=",".join(trucks[1:]), score=0.95, span=None)
    for key, pat in [("gross_weight_kg", rf"gross[^\d]{{0,20}}{NUM}"), ("tare_weight_kg", rf"tare[^\d]{{0,20}}{NUM}"),
                     ("net_weight_kg", rf"net[^\d]{{0,20}}{NUM}"), ("slip_no", r"slip\s*(?:no\.?|#)\s*[:\-]?\s*(\w+)"),
                     ("amount_inr", rf"(?:rs\.?|₹|inr|amount|total)\s*[:\-]?\s*{NUM}")]:
        if m := re.search(pat, text or "", re.I):
            v = m.group(1)
            f[key] = FieldValue(value=v if key == "slip_no" else _num(v), score=0.9, span=m.group(0))
    if m := re.search(rf"{NUM}\s*(quintal|qtl|क्विंटल)", text or "", re.I):
        f["shortage_kg"] = FieldValue(value=_num(m.group(1)) * 100, score=0.85, span=m.group(0))
    elif m := re.search(rf"{NUM}\s*(kg|किलो|ਕਿੱਲੋ|ਕਿਲੋ)\s*(?:\S+\s+){{0,2}}?(short|kam|कम|कमी|ਘੱਟ|ਘਾਟ)", text or "", re.I):
        f["shortage_kg"] = FieldValue(value=_num(m.group(1)), score=0.85, span=m.group(0))
    for pat, issue in ISSUES:
        if re.search(pat, text or "", re.I):
            f["issue"] = FieldValue(value=issue, score=0.85, span=pat)
            break
    for place in KNOWN_PLACES:
        if place.lower() in (text or "").lower():
            f.setdefault("location", FieldValue(value=DEV_TO_LATIN.get(place, place), score=0.7, span=place))
    return f


def extract(msg: Message, text: str, cls: Classification) -> ExtractedFields:
    fields = regex_fields(text)
    engine = "regex"
    try:
        ents = sie.extract_entities(text, NER_LABELS) if text else None
    except Exception:
        ents = None
    if ents:
        engine = f"regex+sie:{config.SIE_MODELS['ner']}"
        for e in ents:
            key = LABEL_TO_FIELD.get(e["label"])
            if not key:
                continue
            val = DEV_TO_LATIN.get(e["text"], e["text"])
            if key not in fields or fields[key].score < e["score"]:
                fields[key] = FieldValue(value=val, score=round(float(e["score"]), 3), span=e["text"])
    conf = round(sum(v.score for v in fields.values()) / len(fields), 3) if fields else 0.0
    return ExtractedFields(message_id=msg.id, fields=fields, confidence=conf, engine=engine)
