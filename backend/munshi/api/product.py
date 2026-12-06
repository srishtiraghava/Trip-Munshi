"""Product endpoints (Member C): evidence pack, WhatsApp join info."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from munshi import pack
from munshi.core import config

router = APIRouter(tags=["product"])


@router.get("/api/actions/{action_id}/pack")
def evidence_pack(action_id: str):
    p = pack.build(action_id)
    if p is None:
        raise HTTPException(404, "no such action")
    return p


@router.get("/api/product/whatsapp")
def whatsapp_join():
    """Sandbox number + join text for the judge QR code. The join code is set via TWILIO_SANDBOX_JOIN_CODE."""
    num = config.TWILIO_WHATSAPP_FROM.replace("whatsapp:", "").replace("++", "+")
    code = config.TWILIO_SANDBOX_JOIN_CODE
    text = f"join {code}" if code else "join <your-sandbox-code>"
    digits = num.lstrip("+")
    return {"number": num, "join_text": text, "configured": bool(code),
            "link": f"https://wa.me/{digits}?text={text.replace(' ', '%20')}"}


@router.get("/api/product/whatsapp/qr.svg")
def whatsapp_qr():
    """QR code (SVG) that opens WhatsApp with the sandbox join message pre-filled."""
    import qrcode
    import qrcode.image.svg
    img = qrcode.make(whatsapp_join()["link"], image_factory=qrcode.image.svg.SvgPathImage, box_size=10)
    return Response(img.to_string(), media_type="image/svg+xml")
