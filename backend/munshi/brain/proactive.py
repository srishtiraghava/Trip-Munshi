"""Proactive agent: `run_tick(now)` inspects trips and returns NEW pending Actions.

Cases: detention started, payment due tomorrow / overdue, truck silent >= 6h, owner morning brief.
Idempotent: each action carries a dedupe key (type + trip + day); an existing key is never recreated.
Owner: Member B.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta

from munshi.adapters import database as db
from munshi.brain import contracts, drafting
from munshi.core.schemas import Action, Evidence, Trip

SILENT_HOURS = 6
BRIEF_HOUR = 8  # local-to-`now` hour after which the brief is due


def _key(type_: str, trip_id: str | None, now: datetime) -> str:
    return f"{type_}:{trip_id or '-'}:{now.date().isoformat()}"


def _last_seen(t: Trip) -> datetime:
    return max([e.at for e in t.events] + [t.loaded_at])


def _mk(type_, trip, now, key, party, text, value=None, amount=None, ev="") -> Action:
    return Action(id=f"A-p-{uuid.uuid4().hex[:8]}", trip_id=trip.id if trip else None, message_id=f"tick:{key}",
                  type=type_, to_party_id=party.id if party else None, to_phone=party.phone if party else None,
                  language=party.language if party else "en", draft_text=text, amount_inr=amount, value_inr=value,
                  evidence=[Evidence(message_id=f"tick:{key}", kind="computed", summary=ev)] if ev else [],
                  confidence=1.0, proactive=True, dedupe_key=key, created_at=now)


def run_tick(now: datetime) -> list[Action]:
    existing = {a.dedupe_key for a in db.actions() if a.dedupe_key}
    new: list[Action] = []

    def add(a: Action):
        if a.dedupe_key not in existing:
            existing.add(a.dedupe_key)
            new.append(a)

    owner = next((p for p in db.parties() if p.role == "owner"), None)
    active = db.trips(active_only=True)
    for t in active:
        k = db.contract(t.contract_id)
        if k is None:
            continue
        # 1. detention started
        if t.status == "at_unloading":
            det = contracts.detention(t, k, now)
            if det["applies"]:
                cust = db.party(t.customer_id)
                text, _ = drafting.draft("detention_invoice", cust, {
                    "truck": t.truck_no, "arrived": det["arrived_at"][:16].replace("T", " "),
                    "free": det["free_hours"], "billable": det["billable_hours"], "amount": det["amount_inr"],
                     "rate": det["rate_per_day"]})
                add(_mk("detention_invoice", t, now, _key("detention_invoice", t.id, now), cust, text,
                        value=det["amount_inr"], amount=det["amount_inr"],
                        ev=f"waited {det['waited_hours']}h, billable {det['billable_hours']}h"))
        # 2. payment due tomorrow / overdue
        pay = contracts.payment_status(t, k, now)
        if t.invoice_date:
            due = t.invoice_date + timedelta(days=k.credit_days)
            if pay["overdue"] or timedelta(0) <= due - now <= timedelta(days=1):
                cust = db.party(t.customer_id)
                text, _ = drafting.draft("payment_followup", cust, {
                    "trip": t.id, "truck": t.truck_no, "balance": int(pay["balance_inr"]),
                    "due": pay["due_date"], "overdue": pay["overdue_days"]})
                add(_mk("payment_followup", t, now, _key("payment_followup", t.id, now), cust, text,
                        value=pay["balance_inr"], amount=pay["balance_inr"],
                        ev=f"due {pay['due_date']}, overdue {pay['overdue_days']}d"))
        # 3. truck silent
        if t.status == "in_transit":
            silent = contracts.hours(_last_seen(t), now)
            if silent >= SILENT_HOURS:
                add(_mk("silent_truck_check", t, now, _key("silent_truck_check", t.id, now), owner,
                        f"No update from {t.truck_no} ({t.id}) for {int(silent)}h. Please call the driver.",
                        ev=f"last update {int(silent)}h ago"))

    # 4. owner's morning brief (once per day)
    if owner and now.hour >= BRIEF_HOUR:
        pending = db.actions("pending_approval")
        lines = [f"{len(active)} active trips", f"{len(pending)} actions awaiting approval",
                 f"INR {int(sum(a.value_inr or 0 for a in pending)):,} at stake"]
        add(_mk("morning_brief", None, now, _key("morning_brief", None, now), owner,
                "Good morning. " + "; ".join(lines) + ".", ev="; ".join(lines)))

    for a in new:
        db.save_action(a)
    return new
