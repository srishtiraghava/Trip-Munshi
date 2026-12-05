"""Disk cache for every external call. live mode writes, replay mode reads.

Key = sha1(namespace + json(args)). Commit data/cache/ before the demo => fully offline demo.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Callable

from munshi.core import config


def _key(namespace: str, payload: Any) -> str:
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha1(f"{namespace}|{raw}".encode()).hexdigest()


def cached(namespace: str, payload: Any, fn: Callable[[], Any]) -> Any | None:
    """Return cached value (replay), or call fn and store (live). None in fixture mode / replay-miss."""
    path = config.CACHE / namespace.replace("/", "_") / f"{_key(namespace, payload)}.json"
    if config.MODE in ("replay", "live") and path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    if config.MODE != "live":
        return None
    value = fn()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, default=str, indent=1), encoding="utf-8")
    return value
