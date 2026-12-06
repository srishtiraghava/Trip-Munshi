"""Gate 1 guard: 150+ labelled rows with categories; no silent wrong trips; heroes pass (fixture mode)."""
import json

import pytest

from eval import run_eval
from munshi.core import config


def test_stress_set_shape():
    labels = json.loads((config.DATA / "labels" / "labels.json").read_text(encoding="utf-8"))
    msgs = json.loads((config.SEED / "messages.json").read_text(encoding="utf-8"))
    assert len(labels) >= 150 and len(msgs) == len(labels)
    assert all("category" in l for l in labels)
    assert len({l["category"] for l in labels}) >= 8



def test_no_silent_wrong_trips_and_heroes(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "s.db")
    labels = json.loads((config.DATA / "labels" / "labels.json").read_text(encoding="utf-8"))
    preds, _ = run_eval.run_munshi()
    s = run_eval.score(preds, labels)
    assert s["silent_wrong_trip"] == 0
    assert s["trip_acc"] >= 95 and s["human_recall"] == 100
    for l in labels:
        if l.get("hero"):
            assert preds[l["message_id"]]["trip_id"] == l["trip_id"]
