"""Outbound send - ONLY called after a human approval. Owner: Member A.

simulate: write to data/outbox.jsonl (default; demo-safe).
twilio  : Twilio REST client.messages.create(from_='whatsapp:+1415...', to='whatsapp:+91...', body=...).
Sandbox: recipients must have joined the sandbox ("join <code>"); free-form messages only within the
24h window after the recipient last messaged the sandbox. -> verify in Twilio console on day 1.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

from munshi.core import config
from munshi.core.schemas import Action


def _outbox(a: Action, text: str, note: str = "") -> str:
    out = config.DATA / "outbox.jsonl"
    with out.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"at": datetime.now(timezone.utc).isoformat(), "action_id": a.id,
                            "to": a.to_phone, "text": text, "note": note}, ensure_ascii=False) + "\n")
    return "simulated" + (f" ({note})" if note else "")


def send(a: Action, text: str) -> str:
    """Twilio when MUNSHI_SEND_MODE=twilio; any Twilio failure falls back to the outbox so the demo never blocks
    (the result string says so, and the UI shows it). Called only after a human decision."""
    if config.SEND_MODE == "twilio" and a.to_phone:
        to = config.DEMO_PHONE or a.to_phone
        if config.DEMO_PHONE:
            text = f"[demo -> {a.to_phone}]\n{text}"
        try:
            from twilio.rest import Client
            c = Client(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN)
            m = c.messages.create(from_=config.TWILIO_WHATSAPP_FROM, to=f"whatsapp:{to}", body=text)
            return m.sid
        except Exception as e:
            return _outbox(a, text, f"twilio failed: {type(e).__name__}: {str(e)[:80]}")
    return _outbox(a, text)
