/** Mirror of backend/munshi/core/schemas.py — the FastAPI JSON contracts. */

export type Lang = "hi" | "pa" | "hinglish" | "en" | "unknown";
export type MessageKind = "text" | "audio" | "image";
export type MsgType =
  | "status_update"
  | "breakdown_delay"
  | "arrival_unloading"
  | "weighbridge_slip"
  | "expense_receipt"
  | "shortage_claim"
  | "payment_query"
  | "other";
export type ActionType =
  | "consignee_warning"
  | "detention_invoice"
  | "shortage_dispute"
  | "payment_followup"
  | "record_evidence"
  | "ask_human"
  | "silent_truck_check"
  | "morning_brief";
export type ActionStatus =
  | "pending_approval"
  | "approved"
  | "edited"
  | "rejected"
  | "sent"
  | "recorded"
  | "failed"
  | "superseded";
export type TripStatus = "loading" | "in_transit" | "at_unloading" | "delivered" | "closed";

export interface Party {
  id: string;
  name: string;
  role: "customer" | "consignee" | "driver" | "owner";
  phone: string;
  language: Lang;
  tone: "formal" | "warm";
  city: string | null;
}

export interface TripEvent {
  at: string;
  kind: string;
  detail: string;
  source_message_id: string | null;
}

export interface Trip {
  id: string;
  truck_no: string;
  driver_id: string;
  customer_id: string;
  consignee_id: string;
  contract_id: string;
  origin: string;
  destination: string;
  route: string[];
  cargo: string;
  loaded_net_kg: number | null;
  freight_inr: number;
  advance_inr: number;
  loaded_at: string;
  eta: string;
  status: TripStatus;
  invoice_date: string | null;
  events: TripEvent[];
}

export interface Message {
  id: string;
  channel: "whatsapp" | "simulator";
  source: "simulator" | "whatsapp_live";
  sender_phone: string;
  received_at: string;
  kind: MessageKind;
  text: string | null;
  media_path: string | null;
  media_content_type: string | null;
}

export interface Transcript {
  message_id: string;
  text: string;
  text_en: string | null;
  language: Lang;
  confidence: number;
  engine: string;
}

export interface OCRResult {
  message_id: string;
  text: string;
  confidence: number;
  engine: string;
}

export interface Classification {
  message_id: string;
  msg_type: MsgType;
  language: Lang;
  scores: Record<string, number>;
  confidence: number;
  engine: string;
}

export interface FieldValue {
  value: string | number | null;
  score: number;
  span: string | null;
}

export interface ExtractedFields {
  message_id: string;
  fields: Record<string, FieldValue>;
  confidence: number;
  engine: string;
}

export interface MatchCandidate {
  trip_id: string;
  score: number;
  reasons: string[];
}

export interface MatchResult {
  message_id: string;
  trip_id: string | null;
  confidence: number;
  candidates: MatchCandidate[];
  method: string;
}

export interface Evidence {
  message_id: string;
  kind: "slip" | "receipt" | "voice_note" | "text" | "computed";
  summary: string;
  media_path: string | null;
}

export interface Action {
  id: string;
  trip_id: string | null;
  message_id: string;
  type: ActionType;
  to_party_id: string | null;
  to_phone: string | null;
  language: Lang;
  draft_text: string;
  amount_inr: number | null;
  value_inr: number | null;
  proactive: boolean;
  dedupe_key: string | null;
  evidence: Evidence[];
  confidence: number;
  gate_reasons: string[];
  status: ActionStatus;
  created_at: string;
}

export interface PipelineResult {
  message: Message;
  transcript: Transcript | null;
  ocr: OCRResult | null;
  classification: Classification | null;
  fields: ExtractedFields | null;
  match: MatchResult | null;
  actions: Action[];
  timings_ms: Record<string, number>;
  cost_usd: Record<string, number>;
  errors: string[];
}

export interface Health {
  ok: boolean;
  mode: string;
  send_mode: string;
  trips: number;
  messages: number;
}

export type DecisionKind = "approve" | "edit" | "reject";

export interface DecisionRequest {
  decision: DecisionKind;
  edited_text?: string | null;
}

export interface DecisionResponse {
  action: Action;
  event: {
    action_id: string;
    decision: DecisionKind;
    edited_text: string | null;
    by: string;
    at: string;
    send_result: string | null;
  };
}

export interface Money {
  total_inr: number;
  count: number;
  by_type: Record<string, number>;
}

export interface ClockState {
  now: string;
  simulated: boolean;
}

export interface TickResult {
  now: string;
  new_actions: Action[];
}

export interface PackRow {
  label: string;
  value: string;
  total?: boolean;
}

export interface EvidencePack {
  action: Action;
  trip: Trip | null;
  to: Party | null;
  customer: Party | null;
  slip_media: string | null;
  timeline: { at: string; kind: string; detail: string }[];
  clause: { title: string; text: string } | null;
  calculation: PackRow[];
  draft: string;
  reported_by: string | null;
  disclaimer: string;
}

export interface WhatsAppInfo {
  number: string;
  join_text: string;
  configured: boolean;
  link: string;
}
