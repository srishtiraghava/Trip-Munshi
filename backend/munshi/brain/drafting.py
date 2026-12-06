"""Draft outbound text in the recipient's language and tone. Owner: Member B.

live/replay: Claude (structured output: {"text": ...}).  fixture: templates below (hi / pa / en).
Templates are also the fallback when the LLM is unreachable during the demo.
"""
from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor

from munshi.adapters import llm
from munshi.brain import learning
from munshi.core.schemas import Party

TEMPLATES = {
    "consignee_warning": {
        "hi": "नमस्ते {name} जी, गाड़ी {truck} ({cargo}) {location} के पास {issue} की वजह से रुकी है। नया अनुमानित समय: {new_eta}। असुविधा के लिए हमें खेद है। - {company}",
        "pa": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ {name} ਜੀ, ਗੱਡੀ {truck} ({cargo}) {location} ਕੋਲ {issue} ਕਰਕੇ ਰੁਕੀ ਹੋਈ ਹੈ. ਨਵਾਂ ਅੰਦਾਜ਼ਨ ਸਮਾਂ: {new_eta}. ਹੋਈ ਅਸੁਵਿਧਾ ਲਈ ਅਸੀਂ ਮਾਫ਼ੀ ਚਾਹੁੰਦੇ ਹਾਂ. - {company}",
        "en": "Dear {name}, truck {truck} ({cargo}) is held near {location} due to {issue}. Revised ETA: {new_eta}. We regret the inconvenience. - {company}",
    },
    "detention_invoice": {
        "hi": "नमस्ते {name} जी, गाड़ी {truck} {arrived} से अनलोडिंग के लिए खड़ी है। अनुबंध के अनुसार {free} घंटे फ्री के बाद {billable} घंटे का डिटेंशन, ₹{rate} प्रति दिन की दर से, ₹{amount} बनता है। कृपया जल्द से जल्द गाड़ी खाली करवाने की कृपा करें। - {company}",
        "pa": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ {name} ਜੀ, ਗੱਡੀ {truck} {arrived} ਤੋਂ ਅਨਲੋਡਿੰਗ ਲਈ ਖੜ੍ਹੀ ਹੈ. ਇਕਰਾਰਨਾਮੇ ਮੁਤਾਬਕ {free} ਘੰਟੇ ਮੁਫ਼ਤ ਤੋਂ ਬਾਅਦ {billable} ਘੰਟਿਆਂ ਦਾ ਡਿਟੈਂਸ਼ਨ, ₹{rate} ਪ੍ਰਤੀ ਦਿਨ ਦੇ ਹਿਸਾਬ ਨਾਲ, ₹{amount} ਬਣਦਾ ਹੈ. ਕਿਰਪਾ ਕਰਕੇ ਗੱਡੀ ਛੇਤੀ ਖਾਲੀ ਕਰਵਾਉਣ ਦੀ ਕਿਰਪਾਲਤਾ ਕਰੋ ਜੀ. - {company}",
        "en": "Dear {name}, truck {truck} has been waiting to unload since {arrived}. Per our terms ({free} free hours), the billable detention is {billable} hours at INR {rate} per day, totalling INR {amount}. We would be grateful if you could kindly expedite unloading. - {company}",
    },
    "shortage_dispute": {
        "hi": "नमस्ते {name} जी, गाड़ी {truck} में {claimed} किलो कमी की बात पर: लोडिंग के समय सरकारी कांटे की पर्ची (स्लिप नं. {slip}) पर नेट वज़न {slip_net} किलो दर्ज है, पर्ची संलग्न है। कृपया एक बार अपने कांटे की दोबारा जांच करने की कृपा करें, और तब तक कटौती न करें तो हम आभारी रहेंगे। - {company}",
        "pa": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ {name} ਜੀ, ਗੱਡੀ {truck} ਵਿੱਚ {claimed} ਕਿੱਲੋ ਘਾਟ ਬਾਰੇ: ਲੋਡਿੰਗ ਵੇਲੇ ਧਰਮ ਕੰਡੇ ਦੀ ਪਰਚੀ (ਸਲਿੱਪ ਨੰ. {slip}) ਵਿੱਚ ਨੈੱਟ ਵਜ਼ਨ {slip_net} ਕਿੱਲੋ ਦਰਜ ਹੈ, ਪਰਚੀ ਨਾਲ ਲੱਗੀ ਹੈ. ਕਿਰਪਾ ਕਰਕੇ ਆਪਣਾ ਕੰਡਾ ਇੱਕ ਵਾਰ ਦੁਬਾਰਾ ਚੈੱਕ ਕਰ ਲਓ ਜੀ, ਅਤੇ ਉਦੋਂ ਤੱਕ ਕਟੌਤੀ ਨਾ ਕਰਨ ਦੀ ਮਿਹਰਬਾਨੀ ਕਰਨੀ. - {company}",
        "en": "Dear {name}, regarding the {claimed} kg shortage on truck {truck}: the weighbridge slip at loading (slip no. {slip}) records a net weight of {slip_net} kg - copy attached. Kindly recheck your weighment before any deduction. - {company}",
    },
    "payment_followup": {
        "hi": "नमस्ते {name} जी, ट्रिप {trip} ({truck}) का बकाया ₹{balance} {due} को देय था, अब {overdue} दिन ऊपर हो गए हैं। कृपया भुगतान की तारीख बताने की कृपा करें। धन्यवाद। - {company}",
        "pa": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ {name} ਜੀ, ਟ੍ਰਿਪ {trip} ({truck}) ਦੀ ਬਕਾਇਆ ਰਕਮ ₹{balance} {due} ਨੂੰ ਦੇਣੀ ਸੀ, ਹੁਣ {overdue} ਦਿਨ ਲੰਘ ਚੁੱਕੇ ਹਨ. ਕਿਰਪਾ ਕਰਕੇ ਭੁਗਤਾਨ ਦੀ ਤਾਰੀਖ਼ ਦੱਸਣ ਦੀ ਕਿਰਪਾਲਤਾ ਕਰੋ ਜੀ. ਧੰਨਵਾਦ. - {company}",
        "en": "Dear {name}, the balance of INR {balance} for trip {trip} ({truck}) was due on {due} and is now {overdue} days overdue. Kindly arrange payment. Thank you. - {company}",
    },
}

DRAFT_TIMEOUT_S = 4.0  # live Claude gets this long, then the template is used
COMPANY = "Shree Sai Roadlines, Nashik"
LANG_NAMES = {"hi": "Hindi (Devanagari)", "pa": "Punjabi (Gurmukhi script)", "en": "English", "hinglish": "Hindi (Devanagari)"}

SCHEMA = {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"], "additionalProperties": False}


_ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
_MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _human_dates(v):
    """2026-11-18 -> 18 Nov 2026 (Indian business style); leaves everything else alone."""
    return _ISO.sub(lambda m: f"{int(m[3])} {_MON[int(m[2]) - 1]} {m[1]}", v) if isinstance(v, str) else v


def _finish(text: str, lang: str) -> str:
    """Punjabi uses '.', not the Devanagari danda; strip markdown the model may add."""
    text = re.sub(r"[*_`#]", "", text)
    return text.replace("।", ".").strip() if lang == "pa" else text.strip()


UNITS = {"claimed": "kg", "slip_net": "kg", "loaded": "kg", "free": "hours", "billable": "hours", "overdue": "days",
         "amount": "INR (rupees)", "balance": "INR (rupees)", "rate": "INR (rupees) per day"}


def _with_units(facts: dict) -> str:
    """Facts for the LLM with units spelled out (a model once wrote a 24,850 kg weight as rupees)."""
    return "; ".join(f"{k} = {v} {UNITS[k]}" if k in UNITS else f"{k} = {v}" for k, v in facts.items())


def draft(action_type: str, to: Party | None, facts: dict) -> tuple[str, str]:
    """Returns (text, engine). Never raises."""
    lang = (to.language if to else "hi")
    lang = "hi" if lang == "hinglish" else lang
    facts = {"name": to.name if to else "", "company": COMPANY, **{k: _human_dates(v) for k, v in facts.items()}}
    pref = learning.preferred_wording(to.id if to else None, action_type)
    try:
        ex = ThreadPoolExecutor(max_workers=1)
        fut = ex.submit(
            llm.complete_json,
            system=("You are the munshi (office clerk) of a small Indian trucking company. Write ONE short WhatsApp "
                    "message (max 60 words) to a business party. Use ONLY the facts given; never invent numbers, "
                    "dates or promises. Always state units (kg, hours, INR) and, for money, the rate and how the total was reached. Write dates like 18 Nov 2026. Sign off with the company name. Polite, respectful, firm where money is involved. No markdown."),
            user=(f"Message type: {action_type}\nLanguage: {LANG_NAMES.get(lang, 'Hindi')}\n"
                  f"Tone: {to.tone if to else 'formal'}\nFacts (units are part of the fact; never change them): {_with_units(facts)}" + (
                      f"\nThe munshi previously preferred this wording for this recipient (match the style, "
                      f"not the numbers): {pref}" if pref else "")),
            schema=SCHEMA, op="draft")
        ex.shutdown(wait=False)  # a late answer still lands in the cache for the next replay
        out = fut.result(timeout=DRAFT_TIMEOUT_S)
        if out and out.get("text"):
            return _finish(out["text"], lang), "claude"
    except Exception:  # includes TimeoutError: template keeps the demo inside its latency budget
        pass
    tmpl = TEMPLATES.get(action_type, {}).get(lang) or TEMPLATES.get(action_type, {}).get("en", "")
    try:
        return _finish(tmpl.format_map(_Safe(facts)), lang), "template"
    except Exception:
        return tmpl, "template"


class _Safe(dict):
    def __missing__(self, k):
        return "—"
