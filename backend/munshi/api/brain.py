"""Brain endpoints: simulated clock, proactive tick, money counter. Owner: Member B."""
from datetime import datetime, timedelta

from fastapi import APIRouter, HTTPException

from munshi import clock
from munshi.adapters import database as db
from munshi.brain import proactive

router = APIRouter(tags=["brain"])

COUNTED = ("approved", "edited", "sent")  # statuses reached only through a human approve/edit


@router.get("/api/clock")
def get_clock():
    return {"now": clock.get_now().isoformat(), "simulated": clock.is_simulated()}


@router.post("/api/clock/reset")
def reset_clock():
    clock.reset()
    return get_clock()


def _parse_to(to: str | None) -> datetime:
    if not to:
        return clock.get_now()
    to = to.strip()  # a raw "+" in a query string arrives as a space
    rel = to.lstrip("+")
    if rel[:-1].isdigit() and rel[-1:] in ("h", "d"):
        n = int(rel[:-1])
        return clock.get_now() + (timedelta(hours=n) if rel[-1] == "h" else timedelta(days=n))
    try:
        return datetime.fromisoformat(to)
    except ValueError:
        raise HTTPException(422, "to must be ISO datetime or +Nh / +Nd")


@router.post("/api/tick")
def tick(to: str | None = None):
    now = clock.set_now(_parse_to(to)) if to else clock.get_now()
    new = proactive.run_tick(now)
    return {"now": now.isoformat(), "new_actions": [a.model_dump(mode="json") for a in new]}


@router.get("/api/money")
def money():
    acts = [a for a in db.actions() if a.status in COUNTED]
    total = sum(a.value_inr or 0 for a in acts)
    by_type: dict[str, float] = {}
    for a in acts:
        by_type[a.type] = by_type.get(a.type, 0) + (a.value_inr or 0)
    return {"total_inr": total, "count": len(acts), "by_type": by_type}
