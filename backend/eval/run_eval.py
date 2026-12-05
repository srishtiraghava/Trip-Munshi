"""Score a full replay against data/labels/labels.json.   python -m eval.run_eval [--system munshi|claude_only]

Metrics (see docs/EVAL.md): language acc, msg-type acc, field accuracy (exact after normalisation),
trip-match acc, action-type acc, amount exact, human-routing precision/recall, CER on transcripts,
latency, cost. Writes eval/results/<system>_<mode>.json and prints a markdown row.
Owner: Member B.
"""
import argparse
import io
import json
import sys
import time
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

from munshi.core import config  # noqa: E402

OUTBOUND = {"consignee_warning", "detention_invoice", "shortage_dispute", "payment_followup"}


def norm(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return round(float(v))
    s = unicodedata.normalize("NFC", str(v)).lower().replace(" ", "").replace("-", "")
    try:
        return round(float(s.replace(",", "")))
    except ValueError:
        return s


def cer(ref: str, hyp: str) -> float:
    ref, hyp = ref.replace(" ", ""), (hyp or "").replace(" ", "")
    d = list(range(len(hyp) + 1))
    for i, rc in enumerate(ref, 1):
        prev, d[0] = d[0], i
        for j, hc in enumerate(hyp, 1):
            prev, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, prev + (rc != hc))
    return d[-1] / max(1, len(ref))


def primary_action(actions: list[dict]) -> dict | None:
    live = [a for a in actions if a["status"] != "superseded"] or actions
    out = [a for a in live if a["type"] in OUTBOUND]
    return (out or [a for a in live if a["type"] == "ask_human"] or live or [None])[0]


def score(preds: dict[str, dict], labels: list[dict]) -> dict:
    n = len(labels)
    m = {"n": n, "language": 0, "msg_type": 0, "trip": 0, "action": 0, "fields_hit": 0, "fields_total": 0,
         "amount_hit": 0, "amount_total": 0, "cer": [], "human_tp": 0, "human_fp": 0, "human_fn": 0,
         "wrong_trip_confident": 0, "errors": []}
    for lab in labels:
        p = preds.get(lab["message_id"], {})
        act = p.get("action") or {}
        m["language"] += p.get("language") == lab["language"]
        m["msg_type"] += p.get("msg_type") == lab["msg_type"]
        trip_ok = p.get("trip_id") == lab["trip_id"]
        m["trip"] += trip_ok
        m["action"] += act.get("type") == lab["action_type"]
        for k, v in lab.get("fields", {}).items():
            m["fields_total"] += 1
            m["fields_hit"] += norm((p.get("fields") or {}).get(k)) == norm(v)
        if "expected_amount_inr" in lab:
            m["amount_total"] += 1
            m["amount_hit"] += norm(act.get("amount_inr")) == norm(lab["expected_amount_inr"])
        if "transcript" in lab and p.get("transcript") is not None:
            m["cer"].append(cer(lab["transcript"], p["transcript"]))
        # "flagged for human" = ask_human, or any non-recorded action carrying gate reasons
        flagged = act.get("type") == "ask_human" or bool(act.get("gate_reasons"))
        needs_human = lab["action_type"] == "ask_human" or lab["trip_id"] is None
        should_flag = needs_human or not trip_ok
        m["human_tp"] += flagged and should_flag
        m["human_fp"] += flagged and not should_flag
        m["human_fn"] += should_flag and not flagged
        m["wrong_trip_confident"] += (not trip_ok) and not flagged
        if not trip_ok or act.get("type") != lab["action_type"]:
            m["errors"].append({"id": lab["message_id"], "trip": [p.get("trip_id"), lab["trip_id"]],
                                "action": [act.get("type"), lab["action_type"]]})
    pct = lambda a, b: round(100 * a / b, 1) if b else None  # noqa: E731
    return {
        "n": n, "language_acc": pct(m["language"], n), "msg_type_acc": pct(m["msg_type"], n),
        "field_acc": pct(m["fields_hit"], m["fields_total"]), "trip_acc": pct(m["trip"], n),
        "action_acc": pct(m["action"], n), "amount_exact": pct(m["amount_hit"], m["amount_total"]),
        "mean_cer": round(sum(m["cer"]) / len(m["cer"]), 3) if m["cer"] else None,
        "human_precision": pct(m["human_tp"], m["human_tp"] + m["human_fp"]),
        "human_recall": pct(m["human_tp"], m["human_tp"] + m["human_fn"]),
        "silent_wrong_trip": m["wrong_trip_confident"], "errors": m["errors"],
    }


def run_munshi() -> tuple[dict, dict]:
    from munshi import pipeline
    from munshi.adapters import llm, sie
    from munshi.channels import intake
    from scripts.seed import seed
    seed()
    sie.USAGE.clear(); llm.USAGE.clear()
    preds, t0 = {}, time.perf_counter()
    for d in json.loads((config.SEED / "messages.json").read_text(encoding="utf-8")):
        r = pipeline.process(intake.from_simulator(d))
        preds[d["id"]] = {
            "language": r.classification.language, "msg_type": r.classification.msg_type,
            "trip_id": r.match.trip_id, "transcript": r.transcript.text if r.transcript else None,
            "fields": {k: v.value for k, v in r.fields.fields.items()},
        }
    # re-read actions after the run so supersessions are reflected
    from munshi.adapters import database as db
    for mid in preds:
        preds[mid]["action"] = primary_action([a.model_dump(mode="json") for a in db.actions() if a.message_id == mid])
    meta = {"wall_s": round(time.perf_counter() - t0, 1), "sie_calls": len(sie.USAGE), "llm_calls": len(llm.USAGE),
            "llm_in_tokens": sum(u["input_tokens"] for u in llm.USAGE),
            "llm_out_tokens": sum(u["output_tokens"] for u in llm.USAGE)}
    return preds, meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--system", default="munshi", choices=["munshi", "claude_only"])
    a = ap.parse_args()
    labels = json.loads((config.DATA / "labels" / "labels.json").read_text(encoding="utf-8"))
    if a.system == "munshi":
        preds, meta = run_munshi()
    else:
        from eval.baseline_claude import run
        preds, meta = run(labels)
    res = {"system": a.system, "mode": config.MODE, **meta, **score(preds, labels)}
    out = Path(__file__).parent / "results" / f"{a.system}_{config.MODE}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"summary": res, "preds": preds}, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    cols = ["language_acc", "msg_type_acc", "field_acc", "trip_acc", "action_acc", "amount_exact",
            "human_precision", "human_recall", "silent_wrong_trip", "mean_cer", "wall_s"]
    print("| system | mode | " + " | ".join(cols) + " |")
    print(f"| {a.system} | {config.MODE} | " + " | ".join(str(res.get(c)) for c in cols) + " |")
    for e in res["errors"]:
        print("  miss:", e)


if __name__ == "__main__":
    main()
