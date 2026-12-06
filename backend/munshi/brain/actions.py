"""Evidence + contract -> proposed Actions. Owner: Member B.

Rules are deliberately explicit (a judge can read them). The LLM only writes the words.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta

from munshi.adapters import database as db
from munshi.brain import contracts, drafting, gate
from munshi.core.schemas import (Action, Classification, Evidence, ExtractedFields, MatchResult, Message,
                            PipelineResult, Trip, TripEvent)


def _new(msg: Message, trip: Trip | None, type_: str, **kw) -> Action:
    return Action(id=f"A-{uuid.uuid4().hex[:8]}", trip_id=trip.id if trip else None, message_id=msg.id,
                  type=type_, created_at=msg.received_at, **kw)


def _value(a: Action, trip: Trip, facts: dict) -> float | None:
    """INR at stake: detention amount, shortage kg x cargo rate/kg, overdue balance."""
    if a.type in ("detention_invoice", "payment_followup"):
        return a.amount_inr
    if a.type == "shortage_dispute" and trip.loaded_net_kg:
        return round(facts.get("claimed", 0) * trip.freight_inr / trip.loaded_net_kg)
    return None


def _evidence_kind(msg: Message, cls: Classification) -> str:
    if msg.kind == "audio":
        return "voice_note"
    if msg.kind == "image":
        return "slip" if cls.msg_type == "weighbridge_slip" else "receipt"
    return "text"


def _find_slip(trip: Trip) -> PipelineResult | None:
    """Most recent weighbridge slip we already read for this trip (hero scenario b)."""
    best = None
    for r in db.results():
        if r.match and r.match.trip_id == trip.id and r.classification and \
                r.classification.msg_type == "weighbridge_slip" and r.fields and "net_weight_kg" in r.fields.fields:
            best = r
    return best


def _new_eta(trip: Trip, text: str, at: datetime) -> datetime:
    low = (text or "").lower()
    if any(w in low for w in ["kal", "tomorrow", "उद्या", "कल"]):
        return trip.eta + timedelta(hours=24)
    return trip.eta + timedelta(hours=8)  # default breakdown delay; munshi can edit


def propose(msg: Message, text: str, cls: Classification, fields: ExtractedFields, match: MatchResult,
            input_conf: float) -> list[Action]:
    trip = db.trip(match.trip_id) if match.trip_id else None
    ev = Evidence(message_id=msg.id, kind=_evidence_kind(msg, cls), summary=(text or "")[:160],
                  media_path=msg.media_path)

    if trip is None:
        return [_new(msg, None, "ask_human", draft_text="Could not match this message to a trip.",
                     evidence=[ev], confidence=0.0, gate_reasons=["no trip matched"])]

    k = db.contract(trip.contract_id)
    now = msg.received_at
    out: list[tuple[Action, dict]] = []
    mt = cls.msg_type
    loc = fields.fields.get("location")
    loc_s = str(loc.value) if loc else "—"

    if mt == "breakdown_delay":
        new_eta = _new_eta(trip, text, now)
        exp = contracts.delay_exposure(trip, k, new_eta)
        cons = db.party(trip.consignee_id)
        issue = fields.fields.get("issue")
        facts = {"truck": trip.truck_no, "cargo": trip.cargo, "location": loc_s,
                 "issue": str(issue.value) if issue else "vehicle breakdown",
                 "new_eta": f"{new_eta:%d %b %I:%M %p}", "exposure": exp}
        trip.events.append(TripEvent(at=now, kind="breakdown", detail=f"{facts['issue']} near {loc_s}",
                                     source_message_id=msg.id))
        out.append((_new(msg, trip, "consignee_warning", to_party_id=cons.id, to_phone=cons.phone,
                         language=cons.language, evidence=[ev, Evidence(message_id=msg.id, kind="computed",
                         summary=f"ETA {exp['old_eta'][:16]} -> {exp['new_eta'][:16]}, "
                                 f"{exp['hours_late']}h late, penalty exposure INR {exp['penalty_inr']}")]), facts))

    elif mt == "arrival_unloading" and loc and loc_s.lower() != trip.destination.lower() \
            and trip.status == "in_transit":
        # "Dhule pahunch gaye" = waypoint, not destination arrival
        trip.events.append(TripEvent(at=now, kind="location", detail=loc_s, source_message_id=msg.id))
        out.append((_new(msg, trip, "record_evidence", evidence=[ev], draft_text=f"location update @ {loc_s}"), {}))

    elif mt == "arrival_unloading":
        if not contracts.event_time(trip, "arrived"):
            trip.events.append(TripEvent(at=now, kind="arrived", detail=loc_s, source_message_id=msg.id))
            trip.status = "at_unloading"
        if any(w in (text or "").lower() for w in ["khali ho gaya", "unloaded", "खाली झाली", "खाली हो गया", "unload done"]):
            trip.events.append(TripEvent(at=now, kind="unloaded", source_message_id=msg.id))
            trip.status = "delivered"
        det = contracts.detention(trip, k, now)
        if det["applies"]:
            # a newer detention calc replaces any still-pending one for this trip
            for old in db.actions("pending_approval"):
                if old.trip_id == trip.id and old.type == "detention_invoice":
                    old.status = "superseded"
                    db.save_action(old)
            cust = db.party(trip.customer_id)
            facts = {"truck": trip.truck_no, "arrived": det["arrived_at"][:16].replace("T", " "),
                     "free": det["free_hours"], "billable": det["billable_hours"], "amount": det["amount_inr"],
                     "rate": det["rate_per_day"]}
            out.append((_new(msg, trip, "detention_invoice", to_party_id=cust.id, to_phone=cust.phone,
                             language=cust.language, amount_inr=det["amount_inr"],
                             evidence=[ev, Evidence(message_id=msg.id, kind="computed",
                                       summary=f"waited {det['waited_hours']}h, free {det['free_hours']}h, "
                                               f"billable {det['billable_hours']}h x INR {det['rate_per_day']}/day")]), facts))
        else:
            out.append((_new(msg, trip, "record_evidence", evidence=[ev], draft_text="Arrival recorded."), {}))

    elif mt == "shortage_claim":
        claimed = fields.fields.get("shortage_kg")
        claimed_kg = float(claimed.value) if claimed else 0.0
        slip = _find_slip(trip)
        slip_net = float(slip.fields.fields["net_weight_kg"].value) if slip else None
        chk = contracts.shortage_check(trip, k, claimed_kg, slip_net)
        to = db.party_by_phone(msg.sender_phone) or db.party(trip.consignee_id)
        evs = [ev]
        if slip:
            evs.append(Evidence(message_id=slip.message.id, kind="slip", media_path=slip.message.media_path,
                                summary=f"weighbridge slip: net {slip_net:.0f} kg"))
        facts = {"truck": trip.truck_no, "claimed": int(claimed_kg), "loaded": int(trip.loaded_net_kg or 0),
                 "slip_net": int(slip_net or 0),
                 "slip": slip.fields.fields.get("slip_no").value if slip and "slip_no" in slip.fields.fields else "—",
                 "check": chk}
        if chk["verdict"] == "dispute":
            out.append((_new(msg, trip, "shortage_dispute", to_party_id=to.id, to_phone=to.phone,
                             language=to.language, evidence=evs), facts))
        else:
            out.append((_new(msg, trip, "ask_human", evidence=evs,
                             draft_text=f"Shortage claim of {int(claimed_kg)} kg: {chk['verdict']} - please review.",
                             gate_reasons=[f"shortage verdict: {chk['verdict']}"]), {}))

    elif mt == "payment_query":
        pay = contracts.payment_status(trip, k, now)
        cust = db.party(trip.customer_id)
        if pay["overdue"]:
            facts = {"trip": trip.id, "truck": trip.truck_no, "balance": int(pay["balance_inr"]),
                     "due": pay["due_date"], "overdue": pay["overdue_days"]}
            out.append((_new(msg, trip, "payment_followup", to_party_id=cust.id, to_phone=cust.phone,
                             language=cust.language, amount_inr=pay["balance_inr"], evidence=[ev]), facts))
        else:
            out.append((_new(msg, trip, "record_evidence", evidence=[ev],
                             draft_text=f"Payment not overdue ({pay.get('reason') or 'due ' + pay.get('due_date', '')})."), {}))

    elif mt == "weighbridge_slip":
        net = fields.fields.get("net_weight_kg")
        if net and trip.loaded_net_kg is None:
            trip.loaded_net_kg = float(net.value)
        out.append((_new(msg, trip, "record_evidence", evidence=[ev],
                         draft_text=f"Slip filed: net {net.value if net else '?'} kg"), {}))

    else:  # status_update, expense_receipt, other
        if mt == "status_update" and loc:
            trip.events.append(TripEvent(at=now, kind="location", detail=loc_s, source_message_id=msg.id))
        amt = fields.fields.get("amount_inr")
        out.append((_new(msg, trip, "record_evidence", evidence=[ev],
                         draft_text=f"{mt.replace('_', ' ')}" + (f" @ {loc_s}" if loc else "") +
                                    (f", INR {amt.value}" if amt else "")), {}))

    db.upsert_trip(trip)

    actions = []
    for a, facts in out:
        if a.type not in ("record_evidence", "ask_human"):
            to = db.party(a.to_party_id) if a.to_party_id else None
            a.draft_text, engine = drafting.draft(a.type, to, {k_: v for k_, v in facts.items()
                                                               if not isinstance(v, dict)})
        a.value_inr = _value(a, trip, facts)
        conf, reasons = gate.score(cls, fields, match, a.type, input_conf)
        a.confidence = conf
        a.gate_reasons = list(dict.fromkeys(a.gate_reasons + reasons + gate.guardrails(a, facts)))
        if a.type == "record_evidence":
            a.status = "recorded" if not a.gate_reasons else "pending_approval"
        actions.append(a)
    return actions
