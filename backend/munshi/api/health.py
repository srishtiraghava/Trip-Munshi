"""Service health and mode introspection."""
from fastapi import APIRouter

from munshi.adapters import database as db
from munshi.core import config

router = APIRouter(tags=["system"])


@router.get("/api/health")
def health():
    return {"ok": True, "mode": config.MODE, "send_mode": config.SEND_MODE,
            "trips": len(db.trips()), "messages": len(db.results())}
