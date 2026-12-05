"""Draft outbound text in the recipient's language and tone. Owner: Member B.

live/replay: Claude (structured output: {"text": ...}).  fixture: templates below (hi / mr / en).
Templates are also the fallback when the LLM is unreachable during the demo.
"""
from __future__ import annotations

from munshi.adapters import llm
from munshi.core.schemas import Party

TEMPLATES = {
    "consignee_warning": {
        "hi": "नमस्ते {name} जी, गाड़ी {truck} ({cargo}) {location} के पास {issue} की वजह से रुकी है। नया अनुमानित समय: {new_eta}. असुविधा के लिए खेद है। - {company}",
        "mr": "नमस्कार {name}, गाडी {truck} ({cargo}) {location} जवळ {issue} मुळे थांबली आहे. नवीन अंदाजे वेळ: {new_eta}. गैरसोयीबद्दल क्षमस्व. - {company}",
        "en": "Dear {name}, truck {truck} ({cargo}) is held near {location} due to {issue}. Revised ETA: {new_eta}. We regret the inconvenience. - {company}",
    },
    "detention_invoice": {
        "hi": "नमस्ते {name} जी, गाड़ी {truck} {arrived} से अनलोडिंग के लिए खड़ी है। अनुबंध के अनुसार {free} घंटे फ्री के बाद {billable} घंटे का डिटेंशन ₹{amount} बनता है। कृपया जल्दी खाली करवाएं। - {company}",
        "mr": "नमस्कार {name}, गाडी {truck} {arrived} पासून अनलोडिंगसाठी उभी आहे. करारानुसार {free} तास मोफत नंतर {billable} तासांचे डिटेन्शन ₹{amount} होते. कृपया लवकर खाली करावी. - {company}",
        "en": "Dear {name}, truck {truck} has been waiting to unload since {arrived}. Per our terms ({free} free hours), detention of {billable} h = INR {amount} applies. Please expedite unloading. - {company}",
    },
    "shortage_dispute": {
        "hi": "नमस्ते {name} जी, गाड़ी {truck} में {claimed} किलो कमी की बात पर: लोडिंग के समय सरकारी कांटे की पर्ची (स्लिप नं. {slip}) पर नेट वज़न {slip_net} किलो दर्ज है, पर्ची संलग्न है। कृपया अपना कांटा दोबारा जांच लें, कटौती न करें। - {company}",
        "mr": "नमस्कार {name}, गाडी {truck} मधील {claimed} किलो कमी बाबत: लोडिंगच्या वेळी वजन काट्याच्या पावतीवर (स्लिप नं. {slip}) नेट वजन {slip_net} किलो नोंदले आहे, पावती जोडली आहे. कृपया आपला काटा पुन्हा तपासावा, कपात करू नये. - {company}",
        "en": "Dear {name}, regarding the {claimed} kg shortage on truck {truck}: the weighbridge slip at loading (slip no. {slip}) records a net weight of {slip_net} kg - copy attached. Kindly recheck your weighment before any deduction. - {company}",
    },
    "payment_followup": {
        "hi": "नमस्ते {name} जी, ट्रिप {trip} ({truck}) का बकाया ₹{balance} {due} को देय था, अब {overdue} दिन ऊपर हो गए हैं। कृपया भुगतान करवा दें। धन्यवाद। - {company}",
        "mr": "नमस्कार {name}, ट्रिप {trip} ({truck}) चे बाकी ₹{balance} {due} रोजी देय होते, आता {overdue} दिवस उलटले आहेत. कृपया पेमेंट करावे. धन्यवाद. - {company}",
        "en": "Dear {name}, the balance of INR {balance} for trip {trip} ({truck}) was due on {due} and is now {overdue} days overdue. Kindly arrange payment. Thank you. - {company}",
    },
}

COMPANY = "Shree Sai Roadlines, Nashik"
LANG_NAMES = {"hi": "Hindi (Devanagari)", "mr": "Marathi (Devanagari)", "en": "English", "hinglish": "Hindi (Devanagari)"}

SCHEMA = {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"], "additionalProperties": False}


def draft(action_type: str, to: Party | None, facts: dict) -> tuple[str, str]:
    """Returns (text, engine). Never raises."""
    lang = (to.language if to else "hi")
    lang = "hi" if lang == "hinglish" else lang
    facts = {"name": to.name if to else "", "company": COMPANY, **facts}
    try:
        out = llm.complete_json(
            system=("You are the munshi (office clerk) of a small Indian trucking company. Write ONE short WhatsApp "
                    "message (max 60 words) to a business party. Use ONLY the facts given; never invent numbers, "
                    "dates or promises. Polite, respectful, firm where money is involved. No markdown."),
            user=(f"Message type: {action_type}\nLanguage: {LANG_NAMES.get(lang, 'Hindi')}\n"
                  f"Tone: {to.tone if to else 'formal'}\nFacts: {facts}"),
            schema=SCHEMA, op="draft")
        if out and out.get("text"):
            return out["text"], "claude"
    except Exception:
        pass
    tmpl = TEMPLATES.get(action_type, {}).get(lang) or TEMPLATES.get(action_type, {}).get("en", "")
    try:
        return tmpl.format_map(_Safe(facts)), "template"
    except Exception:
        return tmpl, "template"


class _Safe(dict):
    def __missing__(self, k):
        return "—"
