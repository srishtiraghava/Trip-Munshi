from datetime import datetime, timedelta, timezone

from munshi.brain import contracts
from munshi.core.schemas import Contract, Trip, TripEvent

IST = timezone(timedelta(hours=5, minutes=30))
T0 = datetime(2026, 12, 4, 8, 0, tzinfo=IST)


def _trip(**kw):
    base = dict(id="T", truck_no="MH12RS6677", driver_id="d", customer_id="c", consignee_id="k", contract_id="K",
                origin="Pune", destination="Bhiwandi", route=["Pune", "Bhiwandi"], cargo="steel", freight_inr=30000,
                advance_inr=10000, loaded_net_kg=24000, loaded_at=T0 - timedelta(hours=14), eta=T0)
    base.update(kw)
    return Trip(**base)


K = Contract(id="K", customer_id="c", free_waiting_hours=12, detention_rate_per_day=2400, credit_days=45,
             shortage_tolerance_pct=0.2)


def test_detention_prorated():
    t = _trip(events=[TripEvent(at=T0, kind="arrived")])
    d = contracts.detention(t, K, T0 + timedelta(hours=30))
    assert d["billable_hours"] == 18 and d["amount_inr"] == 1800


def test_no_detention_within_free_hours():
    t = _trip(events=[TripEvent(at=T0, kind="arrived")])
    assert not contracts.detention(t, K, T0 + timedelta(hours=10))["applies"]


def test_shortage_dispute_when_slip_matches():
    assert contracts.shortage_check(_trip(), K, 200, 24000)["verdict"] == "dispute"


def test_shortage_accept_when_slip_shows_loss():
    assert contracts.shortage_check(_trip(), K, 200, 23700)["verdict"] == "accept"


def test_payment_overdue():
    t = _trip(invoice_date=T0)
    p = contracts.payment_status(t, K, T0 + timedelta(days=50))
    assert p["overdue"] and p["overdue_days"] == 5 and p["balance_inr"] == 20000
