"""Match a message to an active trip with no trip ID. Owner: Member B.

Stage 1 - candidate features (cheap, explainable): who sent it, truck number, place on route,
          cargo / destination words, time window vs. trip status.
Stage 2 - SIE rerank (Qwen/Qwen3-Reranker-0.6B via client.score): message text vs. a one-paragraph
          "trip card" per candidate. Logits -> softmax over candidates.
Final   - weighted blend -> calibrated confidence = top score, penalised when the margin to #2 is small.
"""
from __future__ import annotations

import math
from datetime import datetime

from munshi.adapters import database as db
from munshi.adapters import sie
from munshi.brain import learning
from munshi.core import config
from munshi.core.schemas import Classification, ExtractedFields, MatchCandidate, MatchResult, Message, Trip

W_FEATURES, W_RERANK = 0.65, 0.35


# Devanagari / Gurmukhi forms of cargo and first names (works offline, before any translation)
ALIASES = {"pomegranate": ["अनार", "ਅਨਾਰ"], "onion": ["प्याज", "कांदा", "ਪਿਆਜ਼"], "soybean": ["सोयाबीन", "ਸੋਇਆਬੀਨ"],
           "steel": ["स्टील", "सरिया", "ਸਟੀਲ"],
           "ramesh": ["रमेश", "ਰਮੇਸ਼"], "sunil": ["सुनील", "ਸੁਨੀਲ"], "ganesh": ["गणेश", "ਗਣੇਸ਼"],
           "mohan": ["मोहन", "ਮੋਹਨ"], "imran": ["इमरान", "ਇਮਰਾਨ"], "balu": ["बालू", "ਬਾਲੂ"]}


def _mentions(low: str, word: str) -> bool:
    return word in low or any(a in low for a in ALIASES.get(word, []))


def trip_card(t: Trip) -> str:
    drv, cons = db.party(t.driver_id), db.party(t.consignee_id)
    return (f"Truck {t.truck_no}, driver {drv.name if drv else '?'}, {t.cargo} from {t.origin} to {t.destination} "
            f"via {', '.join(t.route)}. Consignee {cons.name if cons else '?'}. Status {t.status}. "
            f"Loaded {t.loaded_at:%d %b %H:%M}, ETA {t.eta:%d %b %H:%M}.")


def _features(msg: Message, text: str, fields: ExtractedFields, cls: Classification, t: Trip) -> tuple[float, list[str]]:
    s, why = 0.0, []
    sender = db.party_by_phone(msg.sender_phone)
    low = (text or "").lower()
    if sender and sender.id == t.driver_id:
        s += 0.55; why.append("sender is this trip's driver")
    elif sender and sender.id in (t.consignee_id, t.customer_id):
        s += 0.25; why.append(f"sender is this trip's {sender.role}")
    truck = fields.fields.get("truck_no")
    plain_truck = t.truck_no.replace("-", "").replace(" ", "")
    if truck and str(truck.value).replace("-", "") == plain_truck:
        s += 0.7; why.append("truck number matches")
    elif plain_truck[:4].lower() in low.replace(" ", "").replace("-", ""):
        s += 0.15; why.append(f"mentions {plain_truck[:4]}")
    loc = fields.fields.get("location")
    if loc and any(str(loc.value).lower() == r.lower() for r in t.route):
        s += 0.2; why.append(f"{loc.value} is on route")
    if _mentions(low, t.cargo.lower().split()[0]):
        s += 0.25; why.append(f"mentions cargo ({t.cargo})")
    if t.destination.lower() in low:
        s += 0.1; why.append(f"mentions destination {t.destination}")
    drv = db.party(t.driver_id)
    if drv and _mentions(low, drv.name.split()[0].lower()):
        s += 0.2; why.append(f"names driver {drv.name.split()[0]}")
    if cls.msg_type == "shortage_claim" and any(
            r.match and r.match.trip_id == t.id and r.classification and r.classification.msg_type == "weighbridge_slip"
            for r in db.results()):
        s += 0.3; why.append("weighbridge slip on file for this trip")
    # status compatibility
    mt = cls.msg_type
    if mt in ("breakdown_delay", "status_update") and t.status != "in_transit":
        s -= 0.2; why.append(f"trip is {t.status}, not on road")
    if mt == "shortage_claim" and t.status not in ("delivered", "at_unloading"):
        s -= 0.25; why.append("not delivered yet")
    if mt == "arrival_unloading" and t.status not in ("in_transit", "at_unloading"):
        s -= 0.15
    if msg.received_at < t.loaded_at:
        s -= 0.3; why.append("message before loading")
    return s, why


RERANK_INSTRUCTION = "Which truck trip is this driver/customer WhatsApp message about?"


def _rerank(text: str, trips: list[Trip]):
    return sie.rerank(text, {t.id: trip_card(t) for t in trips}, instruction=RERANK_INSTRUCTION)


def prefetch(text: str) -> None:
    """Warm the rerank cache so the later match() call is instant. Safe to run in a thread."""
    trips = db.trips(active_only=True)
    if config.RERANK_ENABLED and text and len(trips) > 1:
        try:
            _rerank(text, trips)
        except Exception:
            pass


def match(msg: Message, text: str, fields: ExtractedFields, cls: Classification) -> MatchResult:
    trips = db.trips(active_only=True)
    if not trips:
        return MatchResult(message_id=msg.id, trip_id=None, confidence=0.0)
    feats = {t.id: _features(msg, text, fields, cls, t) for t in trips}
    learned = learning.adjust(msg, text) if config.LEARNING_ENABLED else {}  # corrections from the munshi
    for tid, (delta, why) in learned.items():
        if tid in feats:
            feats[tid] = (feats[tid][0] + delta, feats[tid][1] + why)

    rerank, method = None, "heuristic"
    if config.RERANK_ENABLED and text and len(trips) > 1:
        try:
            rerank = _rerank(text, trips)
            if rerank:
                method = "heuristic+sie_rerank"
        except Exception:
            rerank = None
    rr = _softmax(rerank) if rerank else {}

    cands = []
    for t in trips:
        f, why = feats[t.id]
        score = max(0.0, min(1.0, f))
        if rr:
            score = min(1.0, score + W_RERANK * rr.get(t.id, 0.0))  # rerank only adds evidence; it never dilutes a clear feature match
            why = why + [f"rerank p={rr.get(t.id, 0):.2f}"]
        cands.append(MatchCandidate(trip_id=t.id, score=round(score, 3), reasons=why))
    cands.sort(key=lambda c: c.score, reverse=True)

    if "extra_truck_no" in fields.fields:  # message names several trucks -> never pick one silently
        return MatchResult(message_id=msg.id, trip_id=None, confidence=0.0, candidates=cands[:4], method=method)
    top = cands[0]
    margin = top.score - (cands[1].score if len(cands) > 1 else 0)
    conf = round(min(1.0, top.score * 0.5 + margin), 3)  # margin dominates: a clear winner is confident
    trip_id = top.trip_id if top.score >= 0.2 and conf >= 0.15 else None  # weak + ambiguous => human
    return MatchResult(message_id=msg.id, trip_id=trip_id, confidence=conf if trip_id else 0.0,
                       candidates=cands[:4], method=method)


def _softmax(d: dict[str, float]) -> dict[str, float]:
    m = max(d.values())
    e = {k: math.exp(v - m) for k, v in d.items()}
    z = sum(e.values())
    return {k: v / z for k, v in e.items()}
