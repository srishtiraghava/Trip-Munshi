"""Webhook acks immediately, processes in the background, and tags the message as live WhatsApp."""
import pytest
from fastapi.testclient import TestClient

from munshi.app import app
from munshi.core import config
from scripts.seed import seed


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "w.db")
    seed()
    with TestClient(app) as c:
        yield c


def test_webhook_acks_and_processes(client):
    form = {"MessageSid": "SMlive1", "From": "whatsapp:+919000000033", "NumMedia": "0",
            "Body": "Dhule ke paas brake fail ho gaya, mistri bulaya hai"}
    r = client.post("/webhook/twilio", data=form)
    assert r.status_code == 200 and "<Response>" in r.text
    feed = client.get("/api/feed").json()   # TestClient runs background tasks before returning
    msg = next(x for x in feed if x["message"]["id"] == "SMlive1")
    assert msg["message"]["source"] == "whatsapp_live"
    assert msg["match"]["trip_id"] == "T3"


def test_webhook_failure_still_acks(client, monkeypatch):
    from munshi.api import webhook
    monkeypatch.setattr(webhook.pipeline, "process", lambda m: (_ for _ in ()).throw(RuntimeError("boom")))
    r = client.post("/webhook/twilio", data={"MessageSid": "SMx", "From": "whatsapp:+919000000033", "Body": "hi"})
    assert r.status_code == 200
