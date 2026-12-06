"""Confidence gate + guardrails. Owner: Member B.

Every action is pending_approval no matter what (nothing auto-sends). The gate decides whether it is
flagged "needs review" (red, top of queue) vs "looks right" (green, one-tap approve), and records why.
"""
from __future__ import annotations

import re

from munshi.core import config
from munshi.adapters import sie
from munshi.core.schemas import Action, Classification, ExtractedFields, MatchResult

MONEY_TYPES = {"detention_invoice", "shortage_dispute", "payment_followup"}


def score(cls: Classification | None, fields: ExtractedFields | None, match: MatchResult | None,
          action_type: str, input_conf: float = 1.0) -> tuple[float, list[str]]:
    """Combined confidence = weakest link (min), with reasons for anything below threshold."""
    parts = {"input": input_conf,
             "type": cls.confidence if cls else 0.0,
             "trip": match.confidence if match else 0.0}
    if action_type == "shortage_dispute" and fields:
        parts["fields"] = fields.confidence
    conf = round(min(parts.values()), 3)
    reasons = [f"low {k} confidence ({v:.2f})" for k, v in parts.items() if v < config.CONFIDENCE_THRESHOLD]
    if match and len(match.candidates) > 1 and match.candidates[0].score - match.candidates[1].score < 0.1:
        reasons.append(f"two trips look similar ({match.candidates[0].trip_id} vs {match.candidates[1].trip_id})")
    return conf, reasons


def guardrails(a: Action, facts: dict) -> list[str]:
    """Deterministic checks on the draft + optional SIE guard model."""
    issues = []
    if a.type in ("record_evidence", "ask_human"):
        return issues
    if a.amount_inr is not None and a.type in MONEY_TYPES:
        amt = f"{int(a.amount_inr):,}"
        if str(int(a.amount_inr)) not in a.draft_text.replace(",", "") and amt not in a.draft_text:
            issues.append("draft amount does not match computed amount")
    nums = set(re.findall(r"\d[\d,]{3,}", a.draft_text))
    allowed = {str(v).replace(",", "") for v in _flatten(facts)}
    stray = [n for n in nums if n.replace(",", "") not in allowed and not any(n.replace(",", "") in x for x in allowed)]
    if stray:
        issues.append(f"draft contains numbers not in facts: {stray[:3]}")
    # unit mix-up: a weight figure written as money (an LLM once turned "24,850 kg" into "₹24,850")
    for w in ("slip_net", "claimed", "loaded"):
        v = facts.get(w)
        if isinstance(v, (int, float)) and v and re.search(rf"(?:₹|Rs\.?|INR)\s*{int(v):,}|(?:₹|Rs\.?|INR)\s*{int(v)}\b",
                                                          a.draft_text):
            issues.append("draft shows a weight as money (unit mix-up)")
            break
    if not a.to_phone and a.type not in ("record_evidence", "ask_human"):
        issues.append("no recipient phone")
    try:
        g = sie.guard(a.draft_text) if a.draft_text else None
        if g and not g["safe"]:
            issues.append(f"guard model flagged draft ({g['raw']})")
    except Exception:
        pass
    return issues


def _flatten(d) -> list:
    if isinstance(d, dict):
        return [x for v in d.values() for x in _flatten(v)]
    if isinstance(d, (list, tuple)):
        return [x for v in d for x in _flatten(v)]
    if isinstance(d, float) and d.is_integer():
        return [int(d)]
    return [d]
