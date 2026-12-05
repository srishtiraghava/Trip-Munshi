"""Reserved for Member C's product endpoints (evidence pack, submission helpers).

Add routes to this router; it is already included in :data:`munshi.api.api_router`.
"""
from fastapi import APIRouter

router = APIRouter(prefix="/api/product", tags=["product"])
