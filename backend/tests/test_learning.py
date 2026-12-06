"""Phase 3 gate: corrections improve held-out accuracy and the same mistake does not repeat."""
import pytest
from fastapi.testclient import TestClient

from eval import learning_eval
from munshi.app import app
from munshi.core import config
from scripts.seed import seed


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "l.db")
    seed()
    with TestClient(app) as c:
        yield c


def test_held_out_accuracy_improves(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "e.db")
    res = learning_eval.run(10)
    assert res["after_pct"] > res["before_pct"]


def _msg(i, text="Bhai Dhule cross kar liya, aage jaa rahe hai"):
    return {"id": i, "sender_phone": "+919700000077", "received_at": "2026-12-05T10:00:00+05:30", "kind": "text", "text": text}


def test_same_mistake_does_not_repeat(client):
    first = client.post("/api/messages", json=_msg("L1")).json()
    assert first["match"]["trip_id"] is None            # unknown phone, three trips on the road to Dhule
    act = first["actions"][0]
    r = client.post(f"/api/actions/{act['id']}/decision", json={"decision": "reject", "correct_trip_id": "T4"}).json()
    assert "phone" in r["learned"]
    second = client.post("/api/messages", json=_msg("L2", "Sahab Malegaon ke paas hai, sab theek")).json()
    assert second["match"]["trip_id"] == "T4"
    assert any("learned" in x for c in second["match"]["candidates"] for x in c["reasons"])


def test_rejecting_a_wrong_match_penalises_it(client):
    text = "Dhule ke paas gaadi khadi hai, brake fail"
    first = client.post("/api/messages", json={**_msg("W1", text), "sender_phone": "+919000000033"}).json()
    assert first["match"]["trip_id"] == "T3"
    a = next(x for x in first["actions"] if x["type"] == "consignee_warning")
    client.post(f"/api/actions/{a['id']}/decision", json={"decision": "reject"})
    again = client.post("/api/messages", json={**_msg("W2", text), "sender_phone": "+919000000033"}).json()
    t3 = next(c for c in again["match"]["candidates"] if c["trip_id"] == "T3")
    assert any("rejected" in r for r in t3["reasons"])


def test_edit_remembers_wording(client):
    first = client.post("/api/messages", json={**_msg("E1", "Dhule ke paas brake fail ho gaya"), "sender_phone": "+919000000033"}).json()
    a = next(x for x in first["actions"] if x["type"] == "consignee_warning")
    r = client.post(f"/api/actions/{a['id']}/decision", json={"decision": "edit", "edited_text": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ, ਗੱਡੀ ਲੇਟ ਹੈ"}).json()
    assert "wording" in r["learned"]
    from munshi.brain import learning
    assert learning.preferred_wording(a["to_party_id"], "consignee_warning") == "ਸਤ ਸ੍ਰੀ ਅਕਾਲ, ਗੱਡੀ ਲੇਟ ਹੈ"
