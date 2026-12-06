"""Tiny SQLite store. Each table keeps the pydantic JSON in `body` + a few indexed columns.

Owner: Member B (schema changes need a heads-up to A and C).
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from typing import Iterable, Type, TypeVar

from pydantic import BaseModel

from munshi.core import config
from munshi.core.schemas import Action, ApprovalEvent, Contract, Party, PipelineResult, Trip

T = TypeVar("T", bound=BaseModel)

SCHEMA = """
CREATE TABLE IF NOT EXISTS parties   (id TEXT PRIMARY KEY, phone TEXT, body TEXT);
CREATE TABLE IF NOT EXISTS contracts (id TEXT PRIMARY KEY, customer_id TEXT, body TEXT);
CREATE TABLE IF NOT EXISTS trips     (id TEXT PRIMARY KEY, status TEXT, body TEXT);
CREATE TABLE IF NOT EXISTS results   (message_id TEXT PRIMARY KEY, received_at TEXT, body TEXT);
CREATE TABLE IF NOT EXISTS actions   (id TEXT PRIMARY KEY, status TEXT, trip_id TEXT, created_at TEXT, body TEXT);
CREATE TABLE IF NOT EXISTS corrections (id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT, key TEXT, body TEXT);
CREATE TABLE IF NOT EXISTS approvals (id INTEGER PRIMARY KEY AUTOINCREMENT, action_id TEXT, body TEXT);
"""


@contextmanager
def conn():
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(config.DB_PATH)
    try:
        c.executescript(SCHEMA)
        yield c
        c.commit()
    finally:
        c.close()


def reset() -> None:
    with conn() as c:
        for t in ("parties", "contracts", "trips", "results", "actions", "approvals", "corrections"):
            c.execute(f"DELETE FROM {t}")


def _rows(sql: str, args: Iterable = (), model: Type[T] = None) -> list[T]:
    with conn() as c:
        return [model.model_validate_json(r[0]) for r in c.execute(sql, tuple(args))]


# ---- master data ----
def upsert_party(p: Party):
    with conn() as c:
        c.execute("REPLACE INTO parties VALUES (?,?,?)", (p.id, p.phone, p.model_dump_json()))


def upsert_contract(k: Contract):
    with conn() as c:
        c.execute("REPLACE INTO contracts VALUES (?,?,?)", (k.id, k.customer_id, k.model_dump_json()))


def upsert_trip(t: Trip):
    with conn() as c:
        c.execute("REPLACE INTO trips VALUES (?,?,?)", (t.id, t.status, t.model_dump_json()))


def parties() -> list[Party]:
    return _rows("SELECT body FROM parties", model=Party)


def party(pid: str) -> Party | None:
    r = _rows("SELECT body FROM parties WHERE id=?", (pid,), Party)
    return r[0] if r else None


def party_by_phone(phone: str) -> Party | None:
    r = _rows("SELECT body FROM parties WHERE phone=?", (phone,), Party)
    return r[0] if r else None


def contract(cid: str) -> Contract | None:
    r = _rows("SELECT body FROM contracts WHERE id=?", (cid,), Contract)
    return r[0] if r else None


def trips(active_only: bool = False) -> list[Trip]:
    sql = "SELECT body FROM trips" + (" WHERE status != 'closed'" if active_only else "")
    return _rows(sql + " ORDER BY id", model=Trip)


def trip(tid: str) -> Trip | None:
    r = _rows("SELECT body FROM trips WHERE id=?", (tid,), Trip)
    return r[0] if r else None


# ---- pipeline ----
def save_result(r: PipelineResult):
    with conn() as c:
        c.execute("REPLACE INTO results VALUES (?,?,?)",
                  (r.message.id, r.message.received_at.isoformat(), r.model_dump_json()))


def results() -> list[PipelineResult]:
    return _rows("SELECT body FROM results ORDER BY received_at", model=PipelineResult)


def result(mid: str) -> PipelineResult | None:
    r = _rows("SELECT body FROM results WHERE message_id=?", (mid,), PipelineResult)
    return r[0] if r else None


def save_action(a: Action):
    with conn() as c:
        c.execute("REPLACE INTO actions VALUES (?,?,?,?,?)",
                  (a.id, a.status, a.trip_id, a.created_at.isoformat(), a.model_dump_json()))


def actions(status: str | None = None) -> list[Action]:
    if status:
        return _rows("SELECT body FROM actions WHERE status=? ORDER BY created_at", (status,), Action)
    return _rows("SELECT body FROM actions ORDER BY created_at", model=Action)


def action(aid: str) -> Action | None:
    r = _rows("SELECT body FROM actions WHERE id=?", (aid,), Action)
    return r[0] if r else None


def save_approval(e: ApprovalEvent):
    with conn() as c:
        c.execute("INSERT INTO approvals (action_id, body) VALUES (?,?)", (e.action_id, e.model_dump_json()))


def approvals() -> list[ApprovalEvent]:
    return _rows("SELECT body FROM approvals ORDER BY id", model=ApprovalEvent)


# ---- learning (brain/learning.py owns the meaning of `body`) ----
def save_correction(kind: str, key: str, body: dict):
    with conn() as c:
        c.execute("INSERT INTO corrections (kind, key, body) VALUES (?,?,?)", (kind, key, json.dumps(body, ensure_ascii=False)))


def corrections(kind: str | None = None, key: str | None = None) -> list[dict]:
    sql, args = "SELECT id, kind, key, body FROM corrections WHERE 1=1", []
    if kind:
        sql += " AND kind=?"; args.append(kind)
    if key:
        sql += " AND key=?"; args.append(key)
    with conn() as c:
        return [{"id": r[0], "kind": r[1], "key": r[2], **json.loads(r[3])} for r in c.execute(sql + " ORDER BY id", args)]


def dump_json(models: list[BaseModel]) -> str:
    return json.dumps([m.model_dump(mode="json") for m in models], ensure_ascii=False, indent=2)
