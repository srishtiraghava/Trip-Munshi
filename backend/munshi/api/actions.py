"""Approval queue and the human decision endpoint (the only send trigger)."""
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from munshi.adapters import database as db
from munshi.brain import learning
from munshi.channels import sender
from munshi.core.schemas import ApprovalEvent

from .schemas import Decision

router = APIRouter(prefix="/api", tags=["approval"])


@router.get("/actions")
def actions(status: str | None = None):
    return [a.model_dump(mode="json") for a in db.actions(status)]


@router.post("/actions/{action_id}/decision")
def decide(action_id: str, d: Decision):
    a = db.action(action_id)
    if not a:
        raise HTTPException(404, "no such action")
    if a.status not in ("pending_approval",):
        raise HTTPException(409, f"action is {a.status}")
    ev = ApprovalEvent(action_id=a.id, decision=d.decision, edited_text=d.edited_text, by=d.by,
                       at=datetime.now(timezone.utc))
    if d.decision == "reject":
        a.status = "rejected"
    else:
        text = d.edited_text if d.decision == "edit" and d.edited_text else a.draft_text
        if d.decision == "edit":
            a.draft_text = text
        if a.type in ("record_evidence", "ask_human"):
            a.status, ev.send_result = "recorded", "no-send"
        else:
            try:
                ev.send_result = sender.send(a, text)
                a.status = "sent"
            except Exception as e:
                ev.send_result, a.status = f"error: {e}", "failed"
    db.save_action(a)
    db.save_approval(ev)
    learned = learning.record(a, d.decision, d.edited_text, d.correct_trip_id)
    return {"action": a.model_dump(mode="json"), "event": ev.model_dump(mode="json"), "learned": learned}


@router.post("/reset")
def reset():
    from scripts.seed import seed
    from munshi import clock
    seed()
    clock.reset()
    return {"ok": True}
