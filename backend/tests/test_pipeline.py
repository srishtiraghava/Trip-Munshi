"""End-to-end in fixture mode: the three hero scenarios must hold. Run before every merge."""
import json
import os

os.environ["MUNSHI_MODE"] = "fixture"
os.environ["MUNSHI_DB"] = "data/test.db"

from munshi.core import config
from munshi.adapters import database as db
from munshi import pipeline  # noqa: E402
from munshi.channels import intake  # noqa: E402
from scripts.seed import seed  # noqa: E402


def _run():
    seed()
    for d in json.loads((config.SEED / "messages.json").read_text(encoding="utf-8")):
        pipeline.process(intake.from_simulator(d))
    return {a.message_id: a for a in db.actions() if a.status != "superseded"}


def test_heroes():
    acts = _run()
    a = acts["M11"]
    assert a.type == "consignee_warning" and a.trip_id == "T3" and a.language == "pa"      # hero a
    b = acts["M08"]
    assert b.type == "shortage_dispute" and b.trip_id == "T4" and any(e.kind == "slip" for e in b.evidence)  # hero b
    c = acts["M15"]
    assert c.type == "ask_human"                                                            # hero c
    assert all(x.status in ("pending_approval", "recorded") for x in acts.values())         # nothing auto-sent
