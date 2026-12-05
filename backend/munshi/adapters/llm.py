"""Claude client (frontier LLM). Used for: final message drafting, trip-match tie-breaks, and the
Claude-only baseline in eval/. Cached like SIE so replay mode is offline.

Auth: `ant auth login` or ANTHROPIC_API_KEY. Owner: Member B.
"""
from __future__ import annotations

import time

from munshi.core import config
from munshi.adapters.cache import cached

USAGE: list[dict] = []  # {"op","input_tokens","output_tokens","ms"}
_client = None


def client():
    global _client
    if _client is None:
        import anthropic
        _client = anthropic.Anthropic()
    return _client


def complete_json(system: str, user: str, schema: dict, op: str = "llm", effort: str = "low") -> dict | None:
    """One structured-output call. Returns parsed JSON dict, or None (fixture mode / replay miss)."""
    def call():
        import json
        t = time.perf_counter()
        resp = client().messages.create(
            model=config.ANTHROPIC_MODEL,
            max_tokens=4096,
            system=system,
            output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
            messages=[{"role": "user", "content": user}],
        )
        if resp.stop_reason == "refusal":
            return {"_error": "refusal"}
        text = next(b.text for b in resp.content if b.type == "text")
        USAGE.append({"op": op, "input_tokens": resp.usage.input_tokens,
                      "output_tokens": resp.usage.output_tokens, "ms": (time.perf_counter() - t) * 1000})
        return json.loads(text)

    return cached(f"claude_{op}", [config.ANTHROPIC_MODEL, system, user, schema], call)
