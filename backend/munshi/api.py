"""FastAPI backend: webhook + simulator + dashboard API.

Run from backend/:  python -m uvicorn munshi.api:app --reload --port 8000   (or `make run`)
The Next.js frontend lives in ../frontend and calls this app at /api and /media.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from munshi import config, db, pipeline, sender
from munshi.ingest import intake
from munshi.schemas import ApprovalEvent, Message

app = FastAPI(title="Trip Munshi API")

# The UI is a separate Next.js app (default http://localhost:3000). Set CORS_ORIGINS
# to a comma-separated list when the frontend is hosted elsewhere.
_origins = [o.strip() for o in os.getenv(
    "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
).split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Slips/receipts live in backend/data/media and are displayed by the frontend.
app.mount("/media", StaticFiles(directory=config.MEDIA, check_dir=False), name="media")


@app.get("/api/health")
def health():
    return {"ok": True, "mode": config.MODE, "send_mode": config.SEND_MODE,
            "trips": len(db.trips()), "messages": len(db.results())}


# ---------- intake ----------
@app.post("/webhook/twilio")
async def twilio_webhook(request: Request):
    form = dict(await request.form())
    msg = intake.from_twilio(form)
    pipeline.process(msg)
    # Empty TwiML: we never auto-reply to the driver. (Optional ack is a should-have.)
    return PlainTextResponse("<Response></Response>", media_type="application/xml")


@app.post("/api/messages")
def post_message(m: Message):
    """Simulator / tests: inject one message (Message schema)."""
    return pipeline.process(m).model_dump(mode="json")


class ReplayReq(BaseModel):
    file: str = "data/seed/messages.json"
    upto: str | None = None  # message id to stop after (inclusive)


@app.post("/api/simulate/replay")
def replay(req: ReplayReq):
    msgs = json.loads((config.ROOT / req.file).read_text(encoding="utf-8"))
    done = []
    for d in msgs:
        if db.result(d["id"]):
            continue
        pipeline.process(intake.from_simulator(d))
        done.append(d["id"])
        if req.upto and d["id"] == req.upto:
            break
    return {"processed": done}


@app.post("/api/simulate/next")
def replay_next(file: str = "data/seed/messages.json"):
    msgs = json.loads((config.ROOT / file).read_text(encoding="utf-8"))
    for d in msgs:
        if not db.result(d["id"]):
            r = pipeline.process(intake.from_simulator(d))
            return r.model_dump(mode="json")
    return {"done": True}


# ---------- dashboard reads ----------
@app.get("/api/trips")
def trips():
    return [t.model_dump(mode="json") for t in db.trips()]


@app.get("/api/parties")
def parties():
    return [p.model_dump(mode="json") for p in db.parties()]


@app.get("/api/feed")
def feed():
    return [r.model_dump(mode="json") for r in db.results()]


@app.get("/api/actions")
def actions(status: str | None = None):
    return [a.model_dump(mode="json") for a in db.actions(status)]


# ---------- approval ----------
class Decision(BaseModel):
    decision: str  # approve | edit | reject
    edited_text: str | None = None
    by: str = "munshi"


@app.post("/api/actions/{action_id}/decision")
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
    return {"action": a.model_dump(mode="json"), "event": ev.model_dump(mode="json")}


@app.post("/api/reset")
def reset():
    from scripts.seed import seed
    seed()
    return {"ok": True}
