"""Turn inbound traffic (Twilio webhook form / simulator JSON) into a Message.

Twilio inbound webhook form fields used (standard Twilio Messaging webhook):
  MessageSid, From ("whatsapp:+91..."), Body, NumMedia, MediaUrl0, MediaContentType0
Media URLs need HTTP basic auth (AccountSid:AuthToken) to download.  -> verify in sandbox on day 1.
Owner: Member A.
"""
from __future__ import annotations

import mimetypes
from datetime import datetime, timezone

from munshi.core import config
from munshi.core.schemas import Message


def kind_for(content_type: str | None, text: str | None) -> str:
    if content_type and content_type.startswith("audio"):
        return "audio"
    if content_type and content_type.startswith("image"):
        return "image"
    return "text"


def from_simulator(d: dict) -> Message:
    """Simulator / seed JSON already matches the Message schema."""
    return Message.model_validate({**d, "channel": "simulator"})


def from_twilio(form: dict) -> Message:
    sid = form.get("MessageSid") or form.get("SmsMessageSid")
    phone = (form.get("From") or "").replace("whatsapp:", "")
    n = int(form.get("NumMedia") or 0)
    ctype = form.get("MediaContentType0") if n else None
    media_path = None
    if n:
        media_path = _download_twilio_media(form["MediaUrl0"], sid, ctype)
    return Message(
        id=sid, channel="whatsapp", source="whatsapp_live", sender_phone=phone,
        received_at=datetime.now(timezone.utc), kind=kind_for(ctype, form.get("Body")),
        text=form.get("Body") or None, media_path=media_path, media_content_type=ctype,
    )


def _download_twilio_media(url: str, sid: str, ctype: str | None) -> str:
    import httpx
    ext = mimetypes.guess_extension(ctype or "") or ".bin"
    out = config.MEDIA / "inbound" / f"{sid}{ext}"
    out.parent.mkdir(parents=True, exist_ok=True)
    r = httpx.get(url, auth=(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN),
                  follow_redirects=True, timeout=60)
    r.raise_for_status()
    out.write_bytes(r.content)
    return str(out.relative_to(config.ROOT)).replace("\\", "/")
