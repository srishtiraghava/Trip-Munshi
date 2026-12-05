"""Transport-level tests: the app factory and all resource routers stay wired."""
import pytest
from fastapi.testclient import TestClient

from munshi.app import app
from munshi.core import config
from scripts.seed import seed


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "api.db")
    seed()
    with TestClient(app) as c:
        yield c


def test_health_and_openapi(client):
    assert client.get("/api/health").json()["trips"] == 6
    paths = client.get("/openapi.json").json()["paths"]
    for p in ("/api/health", "/api/messages", "/webhook/twilio", "/api/simulate/next",
              "/api/trips", "/api/actions", "/api/actions/{action_id}/decision"):
        assert p in paths


def test_inject_message_then_approve(client):
    msg = {"id": "SM-API-1", "sender_phone": "+919000000099", "received_at": "2026-12-05T11:30:00+05:30",
           "kind": "text",
           "text": "धुले के पास गणेश की गाड़ी का ब्रेक फेल हो गया है, जलगांव वाला अनार का माल है, मिस्त्री बुलाया है, कल तक पहुंचेगी।"}
    injected = client.post("/api/messages", json=msg)
    assert injected.status_code == 200
    assert injected.json()["match"]["trip_id"] is not None
    pending = [a for a in client.get("/api/actions").json() if a["status"] == "pending_approval"]
    assert pending
    aid = next(a["id"] for a in pending if a["type"] == "consignee_warning")
    decision = client.post(f"/api/actions/{aid}/decision", json={"decision": "approve"})
    assert decision.status_code == 200
    assert decision.json()["event"]["send_result"] == "simulated"


def test_twilio_webhook_returns_empty_twiml(client):
    form = {"MessageSid": "SM-API-2", "From": "whatsapp:+919812345678",
            "Body": "brake fail near Dhule", "NumMedia": "0"}
    r = client.post("/webhook/twilio", data=form)
    assert r.status_code == 200 and "<Response></Response>" in r.text
    assert any(x["message"]["id"] == "SM-API-2" for x in client.get("/api/feed").json())
