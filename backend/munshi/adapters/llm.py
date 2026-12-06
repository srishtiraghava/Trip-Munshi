"""Claude client (frontier LLM). Used for: final message drafting, trip-match tie-breaks, and the
Claude-only baseline in eval/. Cached like SIE so replay mode is offline.

Auth: `ant auth login` or ANTHROPIC_API_KEY. Owner: Member B.
"""
from __future__ import annotations

import time

from munshi.core import config
from munshi.adapters.cache import cached

EST: list[dict] = []  # per call, cached or live: prompt/answer sizes (cost estimate uses these)
USAGE: list[dict] = []  # {"op","input_tokens","output_tokens","ms"}
_client = None


def client():
    global _client
    if _client is None:
        import anthropic
        _client = anthropic.Anthropic()
    return _client


def _parse_json(text: str) -> dict:
    """Gateway may wrap JSON in code fences / prose: decode the first JSON object found."""
    import json
    a = text.find("{")
    obj, _ = json.JSONDecoder().raw_decode(text[a:] if a >= 0 else text)
    return obj


def _valid(out: dict, schema: dict) -> bool:
    return all(k in out for k in schema.get("required", [])) and out.get("type") != "object"


def complete_json(system: str, user: str, schema: dict, op: str = "llm", effort: str = "low") -> dict | None:
    """One structured-output call. Returns parsed JSON dict, or None (fixture mode / replay miss)."""
    def call():
        import json
        t = time.perf_counter()
        system_json = (system + "\n\nRespond with ONLY a JSON object matching this JSON schema, no prose, no code fences:\n"
                       + json.dumps(schema))
        resp = client().messages.create(
            model=config.ANTHROPIC_MODEL,
            max_tokens=4096,
            system=system_json,
            messages=[{"role": "user", "content": user}],
        )
        if resp.stop_reason == "refusal":
            return {"_error": "refusal"}
        text = next(b.text for b in resp.content if b.type == "text")
        USAGE.append({"op": op, "input_tokens": resp.usage.input_tokens,
                      "output_tokens": resp.usage.output_tokens, "ms": (time.perf_counter() - t) * 1000})
        out = _parse_json(text)
        if not _valid(out, schema):  # gateway sometimes echoes the schema instead of answering: retry once
            resp = client().messages.create(model=config.ANTHROPIC_MODEL, max_tokens=4096, system=system_json,
                                            messages=[{"role": "user", "content": user + "\n\nAnswer with the JSON values, not the schema."}])
            out = _parse_json(next(b.text for b in resp.content if b.type == "text"))
            if not _valid(out, schema):
                raise ValueError("LLM did not return the requested JSON")
        return out

    out = cached(f"claude_{op}", [config.ANTHROPIC_MODEL, system, user, schema], call)
    if out is not None:
        import json as _j
        EST.append({"op": op, "in_chars": len(system) + len(user) + len(_j.dumps(schema)),
                    "out_chars": len(_j.dumps(out, ensure_ascii=False))})
    return out
