"""CLI simulator: seed, then push messages through the pipeline and print a one-line summary each.

python -m scripts.replay                 # all messages
python -m scripts.replay --upto M11      # stop after M11 (demo staging)
python -m scripts.replay --no-seed       # continue on current DB
"""
import argparse
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")  # Windows console + Devanagari

from munshi.core import config
from munshi.adapters import database as db
from munshi import pipeline  # noqa: E402
from munshi.channels import intake  # noqa: E402
from scripts.seed import seed  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default="data/seed/messages.json")
    ap.add_argument("--upto")
    ap.add_argument("--no-seed", action="store_true")
    a = ap.parse_args()
    if not a.no_seed:
        seed()
    print(f"mode={config.MODE}")
    for d in json.loads((config.ROOT / a.file).read_text(encoding="utf-8")):
        if db.result(d["id"]):
            continue
        r = pipeline.process(intake.from_simulator(d))
        acts = ", ".join(f"{x.type}[{x.confidence:.2f}{'!' if x.gate_reasons else ''}]" for x in r.actions)
        print(f"{d['id']} {r.classification.msg_type:<18} trip={r.match.trip_id or '-':<4} "
              f"conf={r.match.confidence:.2f}  -> {acts}" + (f"  ERR {r.errors}" if r.errors else ""))
        if a.upto and d["id"] == a.upto:
            break


if __name__ == "__main__":
    main()
