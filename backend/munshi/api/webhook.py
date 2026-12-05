"""Inbound WhatsApp webhook (Member A)."""
from fastapi import APIRouter, Request
from fastapi.responses import PlainTextResponse

from munshi import pipeline
from munshi.channels import intake

router = APIRouter(tags=["channels"])


@router.post("/webhook/twilio")
async def twilio_webhook(request: Request):
    form = dict(await request.form())
    msg = intake.from_twilio(form)
    pipeline.process(msg)
    # Empty TwiML: we never auto-reply to the driver.
    return PlainTextResponse("<Response></Response>", media_type="application/xml")
