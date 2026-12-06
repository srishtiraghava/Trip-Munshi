"""One message in -> PipelineResult out. The ONLY place stages are wired together.

Member A owns stages 1-3 (transcribe/ocr, classify, extract); Member B owns 4-5 (match, actions).
Each stage is wrapped so a failure degrades to an ask_human action instead of crashing the demo.
"""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor

from munshi.adapters import database as db
from munshi import fixtures
from munshi.brain import actions, matcher
from munshi.channels import ocr, transcribe
from munshi.core.schemas import (Action, Classification, ExtractedFields, MatchResult, Message, PipelineResult)
from munshi.understanding import classify, extract


def process(msg: Message) -> PipelineResult:
    r = PipelineResult(message=msg)

    def stage(name, fn):
        t = time.perf_counter()
        try:
            return fn()
        except Exception as e:
            r.errors.append(f"{name}: {type(e).__name__}: {e}")
            return None
        finally:
            r.timings_ms[name] = round((time.perf_counter() - t) * 1000, 1)

    # 1. media -> text
    r.transcript = stage("transcribe", lambda: transcribe.transcribe(msg))
    r.ocr = stage("ocr", lambda: ocr.read_image(msg))
    text = " ".join(x for x in [msg.text, r.transcript.text if r.transcript else None,
                                r.ocr.text if r.ocr else None] if x)
    text_en = r.transcript.text_en if r.transcript else fixtures.for_message(msg.id).get("text_en")
    if not text_en and msg.text and not msg.text.isascii():
        text_en = transcribe._safe_translate(msg.text)  # live/replay only; None offline
    # Original + English: Devanagari names (गणेश, जलगांव) and their English forms both get a chance to match.
    text_all = " ".join(x for x in [text, text_en] if x)
    input_conf = min([x.confidence for x in (r.transcript, r.ocr) if x] or [1.0])

    # 2-3. understand (rerank is independent of classification: run it concurrently, it only warms the cache)
    pool = ThreadPoolExecutor(max_workers=1)
    pool.submit(matcher.prefetch, text_all)
    r.classification = stage("classify", lambda: classify.classify(msg, text, text_en)) or \
        Classification(message_id=msg.id, msg_type="other", language="unknown", confidence=0.0)
    r.fields = stage("extract", lambda: extract.extract(msg, text_all, r.classification)) or \
        ExtractedFields(message_id=msg.id)

    # 4. match
    r.match = stage("match", lambda: matcher.match(msg, text_all, r.fields, r.classification)) or \
        MatchResult(message_id=msg.id, trip_id=None, confidence=0.0)
    pool.shutdown(wait=False)

    # save before actions so _find_slip etc. can see earlier results consistently
    db.save_result(r)

    # 5. actions
    r.actions = stage("actions", lambda: actions.propose(msg, text, r.classification, r.fields, r.match,
                                                          input_conf)) or []
    if not r.actions:
        r.actions = [Action(id=f"A-err-{msg.id}", trip_id=r.match.trip_id, message_id=msg.id, type="ask_human",
                            draft_text="Pipeline error - please review.", gate_reasons=r.errors[:3],
                            created_at=msg.received_at)]
    for a in r.actions:
        db.save_action(a)
    db.save_result(r)
    return r
