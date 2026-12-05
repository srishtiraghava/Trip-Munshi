"""Inject a single message (simulator / tests)."""
from fastapi import APIRouter

from munshi import pipeline
from munshi.core.schemas import Message

router = APIRouter(tags=["messages"])


@router.post("/api/messages")
def post_message(m: Message):
    return pipeline.process(m).model_dump(mode="json")
