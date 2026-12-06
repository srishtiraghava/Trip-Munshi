"""Phase 2 gate: clock jumps create cards, ticks are idempotent, money moves only on approve."""
import pytest
from fastapi.testclient import TestClient

from munshi import clock
from munshi.app import app
from munshi.core import config
from scripts.seed import seed


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "p.db")
    monkeypatch.setattr(config, "DATA", tmp_path)
    seed()
    clock.reset()
    with TestClient(app) as c:
        yield c
    clock.reset()


def test_clock_jump_creates_cards(client):
    r = client.post("/api/tick", params={"to": "2026-12-05T20:00:00+05:30"}).json()
    types = {a["type"] for a in r["new_actions"]}
    assert "detention_invoice" in types          # T6 arrived 4 Dec 08:00, free 24h
    assert "silent_truck_check" in types
    assert "morning_brief" in types
    assert all(a["proactive"] and a["status"] == "pending_approval" for a in r["new_actions"])
    det = next(a for a in r["new_actions"] if a["type"] == "detention_invoice")
    assert det["value_inr"] == det["amount_inr"] > 0
    assert client.get("/api/clock").json()["simulated"] is True


def test_tick_idempotent(client):
    t = {"to": "2026-12-05T20:00:00+05:30"}
    assert client.post("/api/tick", params=t).json()["new_actions"]
    assert client.post("/api/tick", params=t).json()["new_actions"] == []
    n = len(client.get("/api/actions").json())
    client.post("/api/tick", params=t)
    assert len(client.get("/api/actions").json()) == n


def test_money_changes_only_on_approve(client):
    new = client.post("/api/tick", params={"to": "2026-12-05T20:00:00+05:30"}).json()["new_actions"]
    det = next(a for a in new if a["type"] == "detention_invoice")
    assert client.get("/api/money").json()["total_inr"] == 0
    client.post(f"/api/actions/{det['id']}/decision", json={"decision": "reject"})
    assert client.get("/api/money").json()["total_inr"] == 0
    client.post("/api/tick", params={"to": "2026-12-06T20:00:00+05:30"})
    det2 = next(a for a in client.get("/api/actions", params={"status": "pending_approval"}).json()
                if a["type"] == "detention_invoice")
    client.post(f"/api/actions/{det2['id']}/decision", json={"decision": "approve"})
    assert client.get("/api/money").json()["total_inr"] == det2["value_inr"] > 0


def test_bad_tick_param(client):
    assert client.post("/api/tick", params={"to": "garbage"}).status_code == 422
