"""Claude-only baseline: same messages, same world, NO SIE, NO rules engine.

One Claude call per message gets: the world (trips, parties, contracts) as JSON + the message
(text, or the fixture transcript/OCR for media - Claude reads images natively in live mode, audio it cannot,
so we give it the SAME transcript text our pipeline had; this isolates the "understand + match + act" part).
It must return language, msg_type, trip_id, fields, action type, amount, confidence, draft.
Owner: Member B.
"""
import base64
import json
import time
from pathlib import Path

from munshi.core import config
from munshi import fixtures
from munshi.adapters import cache, llm
from munshi.core.schemas import ActionType, MsgType  # noqa: F401  (keeps enums in sync)

SCHEMA = {
    "type": "object",
    "properties": {
        "language": {"type": "string", "enum": ["hi", "pa", "hinglish", "en", "unknown"]},
        "msg_type": {"type": "string", "enum": ["status_update", "breakdown_delay", "arrival_unloading",
                                                 "weighbridge_slip", "expense_receipt", "shortage_claim",
                                                 "payment_query", "other"]},
        "trip_id": {"type": ["string", "null"]},
        "fields": {"type": "object", "additionalProperties": {"type": ["string", "number", "null"]}},
        "action_type": {"type": "string", "enum": ["consignee_warning", "detention_invoice", "shortage_dispute",
                                                    "payment_followup", "record_evidence", "ask_human"]},
        "amount_inr": {"type": ["number", "null"]},
        "confidence": {"type": "number"},
        "draft_text": {"type": "string"},
    },
    "required": ["language", "msg_type", "trip_id", "fields", "action_type", "amount_inr", "confidence", "draft_text"],
    "additionalProperties": False,
}

SYSTEM = """You are the back-office clerk ("munshi") of a small Indian trucking company.
You receive one WhatsApp message (from a driver, customer or consignee) plus the company's current
trips, parties and contract terms. Decide which trip it is about (or null if you cannot tell),
what kind of message it is, which fields it contains, and what single action to propose:
consignee_warning (delay notice), detention_invoice (waiting beyond free hours, amount = billable_hours/24*rate),
shortage_dispute (shortage claim contradicted by our weighbridge slip), payment_followup (credit days exceeded),
record_evidence (just file it), ask_human (unsure). Field keys: location, truck_no, net_weight_kg,
gross_weight_kg, tare_weight_kg, slip_no, amount_inr, shortage_kg, issue. Give a 0-1 confidence.
If action sends a message, draft it in the recipient's language. Never invent facts."""


def run(labels: list[dict]) -> tuple[dict, dict]:
    world = json.loads((config.SEED / "world.json").read_text(encoding="utf-8"))
    msgs = json.loads((config.SEED / "messages.json").read_text(encoding="utf-8"))
    history: list[str] = []  # earlier messages, so it can "remember" slips like our DB does
    preds, t0 = {}, time.perf_counter()
    llm.USAGE.clear(); llm.EST.clear(); cache.COUNTS.clear(); cache.SECONDS["total"] = 0.0
    for m in msgs:
        stub = fixtures.for_message(m["id"])
        content = m.get("text") or ""
        if stub.get("transcript"):
            content += f"\n[voice note transcript] {stub['transcript']}"
        if stub.get("ocr"):
            content += f"\n[photo text] {stub['ocr']}"
        user = (f"WORLD:\n{json.dumps(world, ensure_ascii=False)}\n\nEARLIER MESSAGES TODAY:\n" +
                "\n".join(history[-15:]) +
                f"\n\nNEW MESSAGE {m['id']} from {m['sender_phone']} at {m['received_at']}:\n{content}")
        try:
            out = llm.complete_json(SYSTEM, user, SCHEMA, op="baseline", effort="medium") or {}
        except Exception as e:  # a failed call counts as a miss, not a crash
            out = {"_error": str(e)[:80]}
        history.append(f"{m['id']} {m['sender_phone']} {m['received_at']}: {content[:300]}")
        preds[m["id"]] = {
            "language": out.get("language"), "msg_type": out.get("msg_type"), "trip_id": out.get("trip_id"),
            "fields": out.get("fields") or {}, "transcript": None,
            "action": {"type": out.get("action_type"), "amount_inr": out.get("amount_inr"),
                       "confidence": out.get("confidence"), "status": "pending_approval",
                       "gate_reasons": ["low confidence"] if (out.get("confidence") or 0) < config.CONFIDENCE_THRESHOLD else []},
        }
    from eval import costs
    n = max(1, len(msgs))
    usd = costs.claude_cost(llm.EST)
    meta = {"wall_s": round(time.perf_counter() - t0, 1), "sie_calls": 0, "llm_calls": len(llm.EST),
            "usd_per_100": round(usd / n * 100, 4), "inr_per_100": round(usd / n * 100 * costs.USD_INR, 2),
            "s_per_msg": round(cache.SECONDS["total"] / n, 2), "call_counts": dict(cache.COUNTS)}
    return preds, meta
