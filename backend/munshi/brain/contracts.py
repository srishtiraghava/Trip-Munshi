"""Contract engine: pure functions, no I/O, no LLM. Unit-test these (tests/test_contracts.py).
Owner: Member B.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from munshi.core.schemas import Contract, Trip


def hours(a: datetime, b: datetime) -> float:
    return (b - a).total_seconds() / 3600


def event_time(t: Trip, kind: str) -> datetime | None:
    ts = [e.at for e in t.events if e.kind == kind]
    return max(ts) if ts else None


def detention(t: Trip, k: Contract, now: datetime) -> dict:
    """Waiting at unloading beyond free hours. Returns hours + INR (pro-rated hourly)."""
    arrived = event_time(t, "arrived")
    if not arrived:
        return {"applies": False, "reason": "no arrival recorded", "billable_hours": 0, "amount_inr": 0}
    end = event_time(t, "unloaded") or now
    waited = max(0.0, hours(arrived, end))
    billable = max(0.0, waited - k.free_waiting_hours)
    amount = round(billable / 24 * k.detention_rate_per_day)
    return {"applies": billable > 0, "arrived_at": arrived.isoformat(), "waited_hours": round(waited, 1),
            "free_hours": k.free_waiting_hours, "billable_hours": round(billable, 1),
            "rate_per_day": k.detention_rate_per_day, "amount_inr": amount}


def delay_exposure(t: Trip, k: Contract, new_eta: datetime) -> dict:
    """If a breakdown pushes ETA past grace, what penalty could the consignee/customer claim?"""
    late = max(0.0, hours(t.eta, new_eta) - k.late_grace_hours)
    return {"old_eta": t.eta.isoformat(), "new_eta": new_eta.isoformat(),
            "hours_late": round(max(0.0, hours(t.eta, new_eta)), 1), "grace_hours": k.late_grace_hours,
            "penalty_inr": round(late / 24 * k.late_penalty_per_day)}


def shortage_check(t: Trip, k: Contract, claimed_kg: float, slip_net_kg: float | None) -> dict:
    """Is the consignee's shortage claim supported by the weighbridge slip?"""
    if slip_net_kg is None or t.loaded_net_kg is None:
        return {"verdict": "no_evidence", "claimed_kg": claimed_kg}
    tolerance = t.loaded_net_kg * k.shortage_tolerance_pct / 100
    diff = t.loaded_net_kg - slip_net_kg
    verdict = "dispute" if diff <= tolerance and claimed_kg > tolerance else "accept"
    return {"verdict": verdict, "claimed_kg": claimed_kg, "loaded_net_kg": t.loaded_net_kg,
            "slip_net_kg": slip_net_kg, "weighbridge_diff_kg": diff, "tolerance_kg": round(tolerance)}


def payment_status(t: Trip, k: Contract, now: datetime) -> dict:
    if not t.invoice_date:
        return {"overdue": False, "reason": "not invoiced"}
    due = t.invoice_date + timedelta(days=k.credit_days)
    overdue_days = (now - due).days
    balance = t.freight_inr - t.advance_inr
    return {"overdue": overdue_days > 0, "due_date": due.date().isoformat(), "overdue_days": max(0, overdue_days),
            "balance_inr": balance, "credit_days": k.credit_days}
