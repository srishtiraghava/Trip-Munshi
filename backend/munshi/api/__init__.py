"""HTTP transport layer. One module per resource; routers carry no business logic."""
from fastapi import APIRouter

from . import actions, brain, health, messages, product, replay, resources, webhook

api_router = APIRouter()
for _router in (health.router, webhook.router, messages.router, replay.router,
                resources.router, actions.router, brain.router, product.router):
    api_router.include_router(_router)

__all__ = ["api_router"]
