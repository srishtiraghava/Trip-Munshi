"""Read-only views consumed by the dashboard."""
from fastapi import APIRouter

from munshi.adapters import database as db

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/trips")
def trips():
    return [t.model_dump(mode="json") for t in db.trips()]


@router.get("/parties")
def parties():
    return [p.model_dump(mode="json") for p in db.parties()]


@router.get("/feed")
def feed():
    return [r.model_dump(mode="json") for r in db.results()]
