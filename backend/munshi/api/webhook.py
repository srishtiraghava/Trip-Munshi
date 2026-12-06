"""Inbound WhatsApp webhook (Member A).

Twilio expects a reply within ~15 s, so we ack immediately with empty TwiML and do the work
(media download, STT/OCR, pipeline) in a background task. The dashboard polls and picks it up.
"""
import logging

from fastapi import APIRouter, BackgroundTasks, Request
from fastapi.responses import PlainTextResponse

from munshi import pipeline
from munshi.channels import intake

router = APIRouter(tags=["channels"])
log = logging.getLogger(__name__)


def _handle(form: dict) -> None:
    try:
        pipeline.process(intake.from_twilio(form))
    except Exception:  # never lose the error silently; Twilio already got its 200
        log.exception("twilio message %s failed", form.get("MessageSid"))


@router.post("/webhook/twilio")
async def twilio_webhook(request: Request, background: BackgroundTasks):
    form = dict(await request.form())
    background.add_task(_handle, form)
    # Empty TwiML: we never auto-reply to the driver.
    return PlainTextResponse("<Response></Response>", media_type="application/xml")
