"""Held-out accuracy before / after N munshi corrections.   python -m eval.learning_eval [--n 10]

Scenario: drivers of T1, T3, T4 (same highway, overlapping routes) start texting from NEW phone numbers.
With no history the matcher cannot tell the trips apart, so it asks a human or guesses. The munshi corrects N
messages (reject + "this was trip X"); we then re-score a HELD-OUT set (different wording, never corrected).
"""
import argparse
import json
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from munshi import pipeline  # noqa: E402
from munshi.adapters import database as db  # noqa: E402
from munshi.brain import learning  # noqa: E402
from munshi.channels import intake  # noqa: E402
from scripts.seed import seed  # noqa: E402

NEW_PHONES = {"T1": "+919700000001", "T3": "+919700000002", "T4": "+919700000003"}
PLACES = ["Malegaon", "Dhule"]
STEMS = ["Bhai {p} cross kar liya, aage jaa rahe hai", "{p} se nikal gaye, sab theek hai", "{p} pahunch gaye bhai, chai pi ke nikalte hai",
         "Sahab {p} ke paas hai abhi, traffic kam hai", "{p} ho gaya, ab agla sheher aayega", "Gaadi {p} par hai, koi dikkat nahi"]
T0 = datetime(2026, 12, 5, 9, 0, tzinfo=timezone(timedelta(hours=5, minutes=30)))


def make(i: int, trip: str, phrase: str) -> dict:
    return {"id": f"L{i:03d}", "sender_phone": NEW_PHONES[trip], "received_at": (T0 + timedelta(minutes=i)).isoformat(),
            "kind": "text", "text": phrase}


def build(seed_: int = 3):
    rnd = random.Random(seed_)
    pool = [(t, s.format(p=p)) for t in NEW_PHONES for s in STEMS for p in PLACES]
    rnd.shuffle(pool)
    return pool


def predict(d: dict) -> str | None:
    r = pipeline.process(intake.from_simulator(d))
    return r.match.trip_id, r


def run(n: int = 10) -> dict:
    seed()
    pool = build()
    # train: n messages round-robin over trips; held-out: the rest, wording never seen in training
    train, held, per = [], [], {t: 0 for t in NEW_PHONES}
    for t, ph in pool:
        if len(train) < n and per[t] < -(-n // len(NEW_PHONES)):
            train.append((t, ph)); per[t] += 1
        else:
            held.append((t, ph))
    train_texts = {ph for _, ph in train}
    held = [(t, ph) for t, ph in held if ph not in train_texts]

    def score(tag: str, offset: int) -> float:
        hit = 0
        for i, (t, ph) in enumerate(held):
            d = make(offset + i, t, ph)
            d["id"] = f"{tag}{i:03d}"
            got, _ = predict(d)
            hit += got == t
        return 100 * hit / len(held)

    before = score("B", 500)
    for i, (t, ph) in enumerate(train):
        got, r = predict(make(i, t, ph))
        a = next((x for x in r.actions if x.status != "superseded"), r.actions[0])
        db.save_action(a)
        learning.record(a, "reject", correct_trip_id=t)
    after = score("A", 900)
    return {"corrections": len(train), "held_out": len(held), "before_pct": round(before, 1), "after_pct": round(after, 1)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=10)
    res = run(ap.parse_args().n)
    print(json.dumps(res, indent=1))
    out = Path(__file__).parent / "results" / "learning.json"
    out.write_text(json.dumps(res, indent=1), encoding="utf-8")
