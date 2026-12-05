"""Replay controls used by the dashboard's Next / Replay-day buttons."""
import json

from fastapi import APIRouter

from munshi import pipeline
from munshi.adapters import database as db
from munshi.channels import intake
from munshi.core import config

from .schemas import ReplayReq

router = APIRouter(prefix="/api/simulate", tags=["replay"])


@router.post("/replay")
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


@router.post("/next")
def replay_next(file: str = "data/seed/messages.json"):
    msgs = json.loads((config.ROOT / file).read_text(encoding="utf-8"))
    for d in msgs:
        if not db.result(d["id"]):
            r = pipeline.process(intake.from_simulator(d))
            return r.model_dump(mode="json")
    return {"done": True}
