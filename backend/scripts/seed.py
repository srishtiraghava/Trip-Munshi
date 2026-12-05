"""Reset the DB and load data/seed/world.json.   python -m scripts.seed"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from munshi.core import config
from munshi.adapters import database as db  # noqa: E402
from munshi.core.schemas import Contract, Party, Trip  # noqa: E402


def seed(world: str = "data/seed/world.json") -> None:
    w = json.loads((config.ROOT / world).read_text(encoding="utf-8"))
    db.reset()
    for p in w["parties"]:
        db.upsert_party(Party.model_validate(p))
    for k in w["contracts"]:
        db.upsert_contract(Contract.model_validate(k))
    for t in w["trips"]:
        db.upsert_trip(Trip.model_validate(t))
    (config.DATA / "outbox.jsonl").unlink(missing_ok=True)
    print(f"seeded {len(w['parties'])} parties, {len(w['contracts'])} contracts, {len(w['trips'])} trips -> {config.DB_PATH}")


if __name__ == "__main__":
    seed()
