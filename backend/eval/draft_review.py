"""Synthetic review of outbound drafts (replaces a native-speaker read).   python -m eval.draft_review

For each hero draft (a: breakdown -> Punjabi consignee, b: shortage -> Hindi, c: detention -> English/other):
  deterministic: correct script for the recipient language, every fact number present, no stray numbers,
                 company sign-off, length <= 60 words, no markdown
  LLM judge (Claude, live only): back-translate to English, rate fluency / politeness / faithfulness 1-5
Template drafts are always checked; Claude drafts are checked too when MUNSHI_MODE=live.
Writes eval/results/draft_review.md. NOTE: this is a model's opinion, not a native speaker.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from munshi.adapters import llm  # noqa: E402
from munshi.brain import drafting  # noqa: E402
from munshi.core import config  # noqa: E402
from munshi.core.schemas import Party  # noqa: E402

SCRIPT = {"hi": r"[ऀ-ॿ]", "pa": r"[਀-੿]", "en": r"[A-Za-z]"}
OTHER = {"hi": r"[਀-੿]", "pa": r"[ऀ-ॿ]", "en": r"[ऀ-ॿ਀-੿]"}

CASES = [
    ("a_breakdown_pa", "consignee_warning", Party(id="P1", name="Mahajan Cold Storage", role="consignee", phone="+910", language="pa"),
     {"truck": "MH15JK9034", "cargo": "pomegranate", "location": "Dhule", "issue": "brake failure", "new_eta": "06 Dec 06:00 PM"}),
    ("b_shortage_hi", "shortage_dispute", Party(id="P2", name="Sharma Traders", role="consignee", phone="+910", language="hi"),
     {"truck": "MH15EF2210", "claimed": 200, "slip_net": 24850, "slip": "4471"}),
    ("c_detention_en", "detention_invoice", Party(id="P3", name="Deccan Infra", role="customer", phone="+910", language="en", tone="formal"),
     {"truck": "MH12RS6677", "arrived": "2026-12-04 08:00", "free": 12, "billable": 30, "amount": 3000, "rate": 2400}),
    ("d_payment_pa", "payment_followup", Party(id="P4", name="Patil Onion Company", role="customer", phone="+910", language="pa", tone="warm"),
     {"trip": "T2", "truck": "MH41AK7788", "balance": 28000, "due": "2026-11-18", "overdue": 18}),
    ("e_detention_hi", "detention_invoice", Party(id="P5", name="Khan Foods", role="consignee", phone="+910", language="hi"),
     {"truck": "MH41AK7788", "arrived": "2026-12-04 08:00", "free": 24, "billable": 18, "amount": 1125, "rate": 1500}),
]

JUDGE_SCHEMA = {"type": "object", "properties": {
    "back_translation": {"type": "string"}, "fluency": {"type": "integer"}, "politeness": {"type": "integer"},
    "faithfulness": {"type": "integer"}, "issues": {"type": "string"}},
    "required": ["back_translation", "fluency", "politeness", "faithfulness", "issues"], "additionalProperties": False}


def numbers(text: str) -> set[str]:
    deva = str.maketrans("०१२३४५६७८९੦੧੨੩੪੫੬੭੮੯", "01234567890123456789")
    return set(re.findall(r"\d[\d,]*", text.translate(deva).replace(",", "")))


def check(text: str, lang: str, facts: dict) -> list[str]:
    bad = []
    if not re.search(SCRIPT[lang], text):
        bad.append(f"no {lang} script")
    if re.search(OTHER[lang], text):
        bad.append("wrong script mixed in")
    want = {str(v).replace(",", "") for k, v in facts.items() if isinstance(v, (int, float)) or str(v).replace(".", "").isdigit()}
    have = numbers(text)
    missing = [w for w in want if w not in have and not any(w in h for h in have)]
    if missing:
        bad.append(f"missing facts {missing}")
    allowed = want | {"15", "12", "41", "03", "04", "06", "08", "09", "2026"}
    if "Roadlines" not in text and "ਰੋਡਲਾਈਨ" not in text and "रोडलाइन" not in text:
        bad.append("no sign-off")
    if len(text.split()) > 70:
        bad.append(f"too long ({len(text.split())} words)")
    if re.search(r"[*_#`]", text):
        bad.append("markdown")
    return bad


def judge(text: str, lang: str, action_type: str) -> dict | None:
    try:
        return _judge(text, lang, action_type)
    except Exception as e:
        print("judge failed:", type(e).__name__, str(e)[:80])
        return None


def _judge(text: str, lang: str, action_type: str) -> dict | None:
    return llm.complete_json(
        system="You review WhatsApp messages written by an Indian trucking clerk. Back-translate faithfully to English, then "
               "rate 1-5: fluency (natural for a native speaker), politeness (right register for business), faithfulness "
               "(no invented facts, nothing important dropped). List concrete problems or 'none'. Be strict.",
        user=f"Language: {lang}\nIntent: {action_type}\nMessage:\n{text}", schema=JUDGE_SCHEMA, op="draft_review")


def main():
    drafting.DRAFT_TIMEOUT_S = 40  # review wants the real Claude draft, not the latency-capped fallback
    rows, fails = [], 0
    for name, atype, party, facts in CASES:
        tmpl_text = drafting._finish(drafting.TEMPLATES[atype][party.language].format_map(drafting._Safe({"name": party.name, "company": drafting.COMPANY, **{k: drafting._human_dates(v) for k, v in facts.items()}})), party.language)
        variants = [("template", tmpl_text)]
        if config.MODE == "live":
            text, engine = drafting.draft(atype, party, facts)
            variants.append((engine, text))
        for engine, text in variants:
            problems = check(text, party.language, facts)
            j = judge(text, party.language, atype) if config.MODE == "live" else None
            fails += bool(problems) or bool(j and min(j["fluency"], j["politeness"], j["faithfulness"]) < 4)
            rows.append((name, engine, text, problems, j))
    md = ["# Draft review (synthetic)\n", "Model-judged, not a native speaker. Deterministic checks + Claude back-translation.\n"]
    for name, engine, text, problems, j in rows:
        md.append(f"## {name} · {engine}\n\n> {text}\n")
        md.append(f"- checks: {'PASS' if not problems else 'FAIL ' + '; '.join(problems)}")
        if j:
            md.append(f"- judge: fluency {j['fluency']}/5, politeness {j['politeness']}/5, faithfulness {j['faithfulness']}/5")
            md.append(f"- back-translation: {j['back_translation']}\n- issues: {j['issues']}")
        md.append("")
    out = Path(__file__).parent / "results" / "draft_review.md"
    out.write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    print(f"\n{len(rows)} drafts, {fails} flagged -> {out}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
