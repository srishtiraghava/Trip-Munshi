"""Learning from the munshi's corrections. Owner: Member B.

Every edit / reject (optionally with the *correct trip*) is stored in the `corrections` table:
  phone  : this phone belongs to driver D        (key = phone)      -> boost D's trips
  phrase : this wording means trip T / not trip T (key = text hash)  -> boost / penalise T, by similarity
  wording: preferred final text for (party, action type)             -> fed to the drafter
At match time `adjust()` returns per-trip score deltas + reasons. Similarity uses SIE bge-m3 embeddings,
falling back to token overlap when SIE is unavailable (fixture mode), so it works offline.
"""
from __future__ import annotations

import hashlib
import math
import re

from munshi.adapters import database as db
from munshi.adapters import sie
from munshi.core.schemas import Action, Message

PHONE_BOOST = 0.5
PHRASE_WEIGHT = 0.5
MIN_SIM = 0.6


def _tokens(t: str) -> set[str]:
    return set(re.findall(r"\w+", (t or "").lower()))


def _embed(text: str):
    try:
        v = sie.embed([text])
        return v[0] if v else None
    except Exception:
        return None


def _cos(a, b) -> float:
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(x * x for x in b))
    return sum(x * y for x, y in zip(a, b)) / (na * nb) if na and nb else 0.0


def similarity(text: str, emb, other: dict) -> float:
    if emb is not None and other.get("embedding"):
        return _cos(emb, other["embedding"])
    a, b = _tokens(text), _tokens(other.get("text", ""))
    return len(a & b) / len(a | b) if a | b else 0.0


def message_text(a: Action) -> tuple[str, str | None]:
    r = db.result(a.message_id)
    if not r:
        return "", None
    t = " ".join(x for x in [r.message.text, r.transcript.text if r.transcript else None, r.ocr.text if r.ocr else None] if x)
    return t, r.message.sender_phone


def record(a: Action, decision: str, edited_text: str | None = None, correct_trip_id: str | None = None) -> list[str]:
    """Call after a human decision. Returns what was learned (for the UI / tests)."""
    learned: list[str] = []
    text, phone = message_text(a)
    if decision == "edit" and edited_text and a.to_party_id:
        db.save_correction("wording", f"{a.to_party_id}:{a.type}", {"text": edited_text})
        learned.append("wording")
    if decision == "approve" or not text:
        return learned
    emb = _embed(text) if text else None
    wrong = a.trip_id if a.trip_id and a.trip_id != correct_trip_id else None
    if decision == "reject" and not correct_trip_id and a.trip_id:
        wrong = a.trip_id
    if correct_trip_id:
        trip = db.trip(correct_trip_id)
        if trip and phone:
            db.save_correction("phone", phone, {"driver_id": trip.driver_id, "trip_id": correct_trip_id})
            learned.append("phone")
        db.save_correction("phrase", hashlib.sha1(text.encode()).hexdigest(),
                           {"text": text, "embedding": emb, "trip_id": correct_trip_id, "sign": 1})
        learned.append("phrase+")
    if wrong:
        db.save_correction("phrase", hashlib.sha1(text.encode()).hexdigest() + "-",
                           {"text": text, "embedding": emb, "trip_id": wrong, "sign": -1})
        learned.append("phrase-")
    return learned


def adjust(msg: Message, text: str) -> dict[str, tuple[float, list[str]]]:
    """trip_id -> (score delta, reasons). Empty when nothing was learned."""
    out: dict[str, tuple[float, list[str]]] = {}

    def add(tid, d, why):
        cur = out.get(tid, (0.0, []))
        out[tid] = (cur[0] + d, cur[1] + [why])

    for c in db.corrections("phone", msg.sender_phone)[-1:]:   # latest correction wins
        for t in db.trips(active_only=True):
            if t.driver_id == c["driver_id"]:
                add(t.id, PHONE_BOOST, "learned: this phone belongs to the trip's driver")
    phrases = db.corrections("phrase")
    if phrases and text:
        emb = _embed(text)
        for c in phrases:
            sim = similarity(text, emb, c)
            if sim >= MIN_SIM:
                add(c["trip_id"], c["sign"] * PHRASE_WEIGHT * sim,
                    f"learned: similar to a message you {'assigned to' if c['sign'] > 0 else 'rejected for'} this trip ({sim:.2f})")
    return out


def preferred_wording(party_id: str | None, action_type: str) -> str | None:
    if not party_id:
        return None
    rows = db.corrections("wording", f"{party_id}:{action_type}")
    return rows[-1]["text"] if rows else None
