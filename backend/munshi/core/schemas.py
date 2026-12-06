"""Shared data contracts. Single source of truth - mirrors docs/CONTRACTS.md.

Change a field here => update docs/CONTRACTS.md in the same commit and tell the team.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

Lang = Literal["hi", "pa", "hinglish", "en", "unknown"]
MsgKind = Literal["text", "audio", "image"]
MsgType = Literal[
    "status_update",      # "left Nashik", "reached Dhule"
    "breakdown_delay",    # brake fail, puncture, jam, police
    "arrival_unloading",  # reached consignee / waiting / unloaded
    "weighbridge_slip",   # photo of kaanta parchi
    "expense_receipt",    # diesel / toll / repair bill
    "shortage_claim",     # consignee says goods short / damaged
    "payment_query",      # "paisa kab milega", payment promise
    "other",
]
ActionType = Literal[
    "consignee_warning",   # delay / ETA change notice
    "detention_invoice",   # waiting beyond free hours
    "shortage_dispute",    # reply to shortage claim with evidence
    "payment_followup",    # credit days exceeded
    "record_evidence",     # store slip/receipt against trip (internal, no send)
    "ask_human",           # couldn't decide - munshi must look
    "silent_truck_check",  # proactive: no update from truck for N hours (to owner, internal)
    "morning_brief",       # proactive: owner's daily summary (to owner, internal)
]
ActionStatus = Literal["pending_approval", "approved", "edited", "rejected", "sent", "recorded", "failed", "superseded"]


# ---------- Master data ----------
class Party(BaseModel):
    id: str
    name: str
    role: Literal["customer", "consignee", "driver", "owner"]
    phone: str                      # E.164, e.g. +919812345678
    language: Lang = "hi"
    tone: Literal["formal", "warm"] = "formal"
    city: Optional[str] = None


class Contract(BaseModel):
    id: str
    customer_id: str                # party who pays freight
    free_waiting_hours: float = 24  # at loading/unloading before detention starts
    detention_rate_per_day: float = 1500  # INR per 24h, pro-rated hourly
    credit_days: int = 30
    shortage_tolerance_pct: float = 0.5   # % of loaded net weight
    late_grace_hours: float = 12
    late_penalty_per_day: float = 0       # INR per 24h late beyond grace
    notes: str = ""


class TripEvent(BaseModel):
    at: datetime
    kind: str                       # loaded | departed | location | breakdown | arrived | unloaded | delivered | paid
    detail: str = ""
    source_message_id: Optional[str] = None


class Trip(BaseModel):
    id: str
    truck_no: str
    driver_id: str
    customer_id: str
    consignee_id: str
    contract_id: str
    origin: str
    destination: str
    route: list[str]                # ordered waypoints incl. origin/destination
    cargo: str
    loaded_net_kg: Optional[float] = None
    freight_inr: float
    advance_inr: float = 0
    loaded_at: datetime
    eta: datetime
    status: Literal["loading", "in_transit", "at_unloading", "delivered", "closed"] = "in_transit"
    invoice_date: Optional[datetime] = None
    events: list[TripEvent] = Field(default_factory=list)


# ---------- Pipeline objects ----------
class Message(BaseModel):
    id: str
    channel: Literal["whatsapp", "simulator"] = "simulator"
    source: Literal["simulator", "whatsapp_live"] = "simulator"   # whatsapp_live => UI shows a LIVE badge
    sender_phone: str
    received_at: datetime
    kind: MsgKind
    text: Optional[str] = None          # body / caption
    media_path: Optional[str] = None    # local path under data/media
    media_content_type: Optional[str] = None


class Transcript(BaseModel):
    message_id: str
    text: str                           # original-script transcript
    text_en: Optional[str] = None       # English translation (for classifiers)
    language: Lang = "unknown"
    confidence: float = 0.0
    engine: str = "fixture"             # e.g. sie:openai/whisper-large-v3-turbo


class OCRResult(BaseModel):
    message_id: str
    text: str                           # markdown / raw text from OCR
    confidence: float = 0.0
    engine: str = "fixture"


class Classification(BaseModel):
    message_id: str
    msg_type: MsgType
    language: Lang
    scores: dict[str, float] = Field(default_factory=dict)  # label -> score
    confidence: float = 0.0
    engine: str = "fixture"


class FieldValue(BaseModel):
    value: str | float | None
    score: float = 0.0                  # 0..1 from extractor
    span: Optional[str] = None          # source text


class ExtractedFields(BaseModel):
    message_id: str
    fields: dict[str, FieldValue] = Field(default_factory=dict)
    # canonical keys: location, truck_no, net_weight_kg, gross_weight_kg, tare_weight_kg,
    # slip_no, amount_inr, expense_kind, shortage_kg, party_name, cargo, eta_hint, issue
    confidence: float = 0.0
    engine: str = "fixture"


class MatchCandidate(BaseModel):
    trip_id: str
    score: float                        # 0..1 after calibration
    reasons: list[str] = Field(default_factory=list)


class MatchResult(BaseModel):
    message_id: str
    trip_id: Optional[str]              # None => unmatched
    confidence: float
    candidates: list[MatchCandidate] = Field(default_factory=list)  # sorted desc
    method: str = "heuristic"           # heuristic | sie_rerank | llm


class Evidence(BaseModel):
    message_id: str
    kind: Literal["slip", "receipt", "voice_note", "text", "computed"]
    summary: str
    media_path: Optional[str] = None


class Action(BaseModel):
    id: str
    trip_id: Optional[str]
    message_id: str                     # triggering message
    type: ActionType
    to_party_id: Optional[str] = None
    to_phone: Optional[str] = None
    language: Lang = "hi"
    draft_text: str = ""
    amount_inr: Optional[float] = None
    value_inr: Optional[float] = None   # INR at stake / recovered if approved (money counter)
    proactive: bool = False             # created by the clock tick, not by an incoming message
    dedupe_key: Optional[str] = None    # proactive actions: type + trip + day
    evidence: list[Evidence] = Field(default_factory=list)
    confidence: float = 0.0
    gate_reasons: list[str] = Field(default_factory=list)   # why it needs a human
    status: ActionStatus = "pending_approval"
    created_at: datetime


class ApprovalEvent(BaseModel):
    action_id: str
    decision: Literal["approve", "edit", "reject"]
    edited_text: Optional[str] = None
    by: str = "munshi"
    at: datetime
    send_result: Optional[str] = None   # twilio SID / "simulated" / error


class PipelineResult(BaseModel):
    """Everything we learned from one message. Stored per message; drives dashboard + eval."""
    message: Message
    transcript: Optional[Transcript] = None
    ocr: Optional[OCRResult] = None
    classification: Optional[Classification] = None
    fields: Optional[ExtractedFields] = None
    match: Optional[MatchResult] = None
    actions: list[Action] = Field(default_factory=list)
    timings_ms: dict[str, float] = Field(default_factory=dict)
    cost_usd: dict[str, float] = Field(default_factory=dict)
    errors: list[str] = Field(default_factory=list)
