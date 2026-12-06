"""Evidence pack for one action: slip photo, trip timeline, contract clause, calculation, draft. Owner: Member C."""
from __future__ import annotations

from munshi.adapters import database as db
from munshi.brain import contracts
from munshi.core.schemas import Action


def _clause(a: Action, k) -> dict | None:
    if k is None:
        return None
    return {
        "detention_invoice": {"title": "Detention", "text": f"{k.free_waiting_hours:g} free waiting hours, then INR {k.detention_rate_per_day:g} per 24 h, pro-rated hourly."},
        "shortage_dispute": {"title": "Shortage tolerance", "text": f"Claims within {k.shortage_tolerance_pct:g}% of the loaded net weight are not payable."},
        "payment_followup": {"title": "Payment terms", "text": f"Payment due {k.credit_days} days after invoice."},
        "consignee_warning": {"title": "Late delivery", "text": f"Grace {k.late_grace_hours:g} h; penalty INR {k.late_penalty_per_day:g} per 24 h beyond grace."},
    }.get(a.type)


def _calc(a: Action, trip, k) -> list[dict]:
    """Human-readable calculation rows; numbers come from contracts.py, same as the draft."""
    now = a.created_at
    if a.type == "detention_invoice":
        d = contracts.detention(trip, k, now)
        return [{"label": "Arrived", "value": d.get("arrived_at", "—")[:16].replace("T", " ")},
                {"label": "Waited", "value": f"{d.get('waited_hours', 0)} h"},
                {"label": "Free hours", "value": f"{d.get('free_hours', 0):g} h"},
                {"label": "Billable", "value": f"{d.get('billable_hours', 0)} h"},
                {"label": "Rate", "value": f"INR {d.get('rate_per_day', 0):g} / day"},
                {"label": "Amount", "value": f"INR {d.get('amount_inr', 0):,.0f}", "total": True}]
    if a.type == "payment_followup":
        p = contracts.payment_status(trip, k, now)
        return [{"label": "Freight", "value": f"INR {trip.freight_inr:,.0f}"}, {"label": "Advance", "value": f"INR {trip.advance_inr:,.0f}"},
                {"label": "Due date", "value": p.get("due_date", "—")}, {"label": "Days overdue", "value": str(p.get("overdue_days", 0))},
                {"label": "Balance", "value": f"INR {p.get('balance_inr', 0):,.0f}", "total": True}]
    if a.type == "shortage_dispute":
        rows = [{"label": "Loaded net (slip)", "value": f"{trip.loaded_net_kg or 0:,.0f} kg"}]
        for e in a.evidence:
            if e.kind == "slip":
                rows.append({"label": "Weighbridge slip", "value": e.summary})
        rows.append({"label": "Tolerance", "value": f"{k.shortage_tolerance_pct:g}% = {(trip.loaded_net_kg or 0) * k.shortage_tolerance_pct / 100:,.0f} kg"})
        return rows
    return [{"label": e.kind, "value": e.summary, "total": e.kind == "computed"} for e in a.evidence if e.kind == "computed"]


def build(action_id: str) -> dict | None:
    a = db.action(action_id)
    if not a:
        return None
    trip = db.trip(a.trip_id) if a.trip_id else None
    k = db.contract(trip.contract_id) if trip else None
    to = db.party(a.to_party_id) if a.to_party_id else None
    sender = db.party(db.party_by_phone(db.result(a.message_id).message.sender_phone).id) if db.result(a.message_id) and db.party_by_phone(db.result(a.message_id).message.sender_phone) else None
    return {
        "action": a.model_dump(mode="json"),
        "trip": trip.model_dump(mode="json") if trip else None,
        "to": to.model_dump(mode="json") if to else None,
        "customer": (db.party(trip.customer_id).model_dump(mode="json") if trip and db.party(trip.customer_id) else None),
        "slip_media": next((e.media_path for e in a.evidence if e.kind == "slip" and e.media_path), None),
        "timeline": sorted([e.model_dump(mode="json") for e in trip.events], key=lambda e: e["at"]) if trip else [],
        "clause": _clause(a, k),
        "calculation": _calc(a, trip, k) if trip and k else [],
        "draft": a.draft_text,
        "reported_by": sender.name if sender else None,
        "disclaimer": "Prepared by Trip Munshi for the operator's review. Figures come from the signed contract terms and recorded documents.",
    }
