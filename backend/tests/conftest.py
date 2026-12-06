"""Tests never touch the network or a real phone, whatever .env says."""
import pytest

from munshi.core import config


@pytest.fixture(autouse=True)
def _offline(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "SEND_MODE", "simulate")
    monkeypatch.setattr(config, "MODE", "fixture")
    monkeypatch.setattr(config, "DEMO_PHONE", "")
    monkeypatch.setattr(config, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(config, "DATA", config.DATA)  # outbox stays under data/, DB is per-test
