"""Disk cache for every external call. live mode writes, replay mode reads.

Key = sha1(namespace + json(args)). Commit data/cache/ before the demo => fully offline demo.
"""
from __future__ import annotations

import hashlib
import json
import time
from typing import Any, Callable

from munshi.core import config


def _key(namespace: str, payload: Any) -> str:
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha1(f"{namespace}|{raw}".encode()).hexdigest()


SECONDS = {"total": 0.0}  # latency of every call made/replayed this process (stored at live time, re-read on replay)
COUNTS: dict[str, int] = {}  # calls per namespace this process, counting cache hits (cost is priced from this)


def cached(namespace: str, payload: Any, fn: Callable[[], Any]) -> Any | None:
    """Return cached value (replay), or call fn and store (live). None in fixture mode / replay-miss."""
    path = config.CACHE / namespace.replace("/", "_") / f"{_key(namespace, payload)}.json"
    lat = path.with_suffix(".ms")
    if config.MODE in ("replay", "live") and path.exists():
        COUNTS[namespace] = COUNTS.get(namespace, 0) + 1
        if lat.exists():
            SECONDS["total"] += float(lat.read_text())
        return json.loads(path.read_text(encoding="utf-8"))
    if config.MODE != "live":
        return None
    t0 = time.perf_counter()
    value = fn()
    dt = time.perf_counter() - t0
    SECONDS["total"] += dt
    COUNTS[namespace] = COUNTS.get(namespace, 0) + 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, default=str, indent=1), encoding="utf-8")
    lat.write_text(f"{dt:.3f}")
    return value
