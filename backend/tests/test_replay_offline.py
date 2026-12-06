"""Gate 4: replay mode reproduces the live run from the committed data/cache/ with every endpoint dead."""
import json

import pytest

from munshi.adapters import sie
from munshi.core import config
from scripts.seed import seed

REAL_CACHE = config.ROOT / "data" / "cache"


@pytest.fixture
def replay(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "MODE", "replay")
    monkeypatch.setattr(config, "CACHE", REAL_CACHE)
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "r.db")
    monkeypatch.setattr(config, "SIE_BASE_URL", "http://127.0.0.1:9")
    monkeypatch.setattr(sie, "_client", None)
    seed()


def test_heroes_replay_from_cache(replay):
    from munshi import pipeline
    from munshi.channels import intake
    msgs = {m["id"]: m for m in json.loads((config.SEED / "messages.json").read_text(encoding="utf-8"))}
    for mid in ("M01", "M02", "M03", "M07", "M10"):          # build state the heroes depend on
        pipeline.process(intake.from_simulator(msgs[mid]))
    a = pipeline.process(intake.from_simulator(msgs["M11"]))
    assert a.transcript.engine.startswith("sie:"), "must come from cached live STT, not the fixture"
    assert a.match.trip_id == "T3"
    assert any(x.type == "consignee_warning" and x.language == "pa" for x in a.actions)
    assert not a.errors
