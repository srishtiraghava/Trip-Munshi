"""Request bodies for the API layer (transport DTOs, not domain contracts)."""
from pydantic import BaseModel


class ReplayReq(BaseModel):
    file: str = "data/seed/messages.json"
    upto: str | None = None  # message id to stop after (inclusive)


class Decision(BaseModel):
    decision: str  # approve | edit | reject
    edited_text: str | None = None
    by: str = "munshi"
    correct_trip_id: str | None = None  # munshi says: this message was really about this trip
