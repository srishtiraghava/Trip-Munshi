import pytest
from fastapi.testclient import TestClient

from munshi.app import app
from munshi.core import config
from scripts.seed import seed


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "k.db")
    seed()
    with TestClient(app) as c:
        yield c


def test_shortage_pack_has_slip_clause_calc_draft(client):
    import json
    msgs = {m["id"]: m for m in json.loads((config.SEED / "messages.json").read_text(encoding="utf-8"))}
    for mid in ("M01", "M08"):
        client.post("/api/messages", json=msgs[mid])
    acts = client.get("/api/actions").json()
    a = next(x for x in acts if x["type"] == "shortage_dispute")
    p = client.get(f"/api/actions/{a['id']}/pack").json()
    assert p["slip_media"] and p["clause"]["title"] == "Shortage tolerance"
    assert any("tolerance" in r["label"].lower() for r in p["calculation"])
    assert p["draft"] and p["to"]["language"] == "hi"


def test_detention_pack_matches_amount(client):
    new = client.post("/api/tick", params={"to": "2026-12-05T20:00:00+05:30"}).json()["new_actions"]
    d = next(x for x in new if x["type"] == "detention_invoice")
    p = client.get(f"/api/actions/{d['id']}/pack").json()
    total = next(r for r in p["calculation"] if r.get("total"))
    assert f"{d['amount_inr']:,.0f}" in total["value"]
    assert p["timeline"]


def test_pack_404_and_whatsapp_info(client):
    assert client.get("/api/actions/nope/pack").status_code == 404
    w = client.get("/api/product/whatsapp").json()
    assert w["number"].startswith("+") and "++" not in w["link"]


def test_twilio_failure_falls_back_to_outbox(client, monkeypatch):
    from munshi.channels import sender
    monkeypatch.setattr(config, "SEND_MODE", "twilio")
    monkeypatch.setattr(config, "DATA", client_tmp := config.DB_PATH.parent)
    import twilio.rest
    monkeypatch.setattr(twilio.rest, "Client", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("down")))
    new = client.post("/api/tick", params={"to": "2026-12-05T20:00:00+05:30"}).json()["new_actions"]
    d = next(x for x in new if x["type"] == "detention_invoice")
    r = client.post(f"/api/actions/{d['id']}/decision", json={"decision": "approve"}).json()
    assert r["action"]["status"] == "sent" and "twilio failed" in r["event"]["send_result"]
    assert (config.DATA / "outbox.jsonl").exists()


def test_qr_svg(client):
    r = client.get("/api/product/whatsapp/qr.svg")
    assert r.status_code == 200 and b"<svg" in r.content


def test_gate_flags_weight_written_as_rupees():
    from munshi.brain import gate
    from munshi.core.schemas import Action
    from datetime import datetime
    a = Action(id="x", trip_id="T4", message_id="m", type="shortage_dispute", to_phone="+91", draft_text="net ₹24,850 per slip",
               created_at=datetime.now())
    assert any("unit mix-up" in i for i in gate.guardrails(a, {"slip_net": 24850, "claimed": 200}))
