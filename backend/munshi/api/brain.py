"""Reserved for Member B's brain endpoints (proactive tick, money counter, eval).

Add routes to this router; it is already included in :data:`munshi.api.api_router`.
Example::

    @router.post("/api/tick")
    def tick(to: str | None = None): ...
"""
from fastapi import APIRouter

router = APIRouter(prefix="/api/brain", tags=["brain"])
