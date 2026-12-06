"""Deterministic synthetic stress set -> appended to data/seed/messages.json + data/labels/labels.json.

Ids S001.. ; every label has a `category`. Re-runnable (drops old S* rows first).  python -m scripts.make_stress
Labels are hand-designed per template (ground truth by construction), not model output.
"""
import json
import random
from datetime import datetime, timedelta, timezone

from munshi.core import config

IST = timezone(timedelta(hours=5, minutes=30))
R = random.Random(7)

# trip -> (driver phone, consignee phone, truck, route, driver lang)
T = {
    "T1": ("+919000000031", "+919000000021", "MH15GH4521", ["Nashik", "Malegaon", "Dhule", "Shirpur"]),
    "T2": ("+919000000032", "+919000000022", "MH41AK7788", ["Lasalgaon", "Nashik", "Saputara"]),
    "T3": ("+919000000033", "+919000000023", "MH15JK9034", ["Malegaon", "Dhule"]),
    "T4": ("+919000000034", "+919000000021", "MH15EF2210", ["Malegaon", "Dhule", "Shirpur"]),
    "T5": ("+919000000035", "+919000000024", "MH12PQ3345", ["Ahmednagar", "Aurangabad", "Jalna"]),
    "T6": ("+919000000036", "+919000000025", "MH12RS6677", ["Lonavala", "Panvel"]),
}
UNKNOWN = ["+919811100001", "+919822200002", "+919833300003", "+917000000004"]
DEV = {"Malegaon": "मालेगांव", "Dhule": "धुले", "Nashik": "नाशिक", "Shirpur": None, "Lasalgaon": None, "Saputara": None,
       "Ahmednagar": None, "Aurangabad": "औरंगाबाद", "Jalna": None, "Lonavala": None, "Panvel": None}
GUR = {"Malegaon": "ਮਾਲੇਗਾਓਂ", "Dhule": "ਧੂਲੇ", "Nashik": "ਨਾਸਿਕ", "Shirpur": "ਸ਼ਿਰਪੁਰ", "Lasalgaon": "ਲਾਸਲਗਾਓਂ",
       "Saputara": "ਸਾਪੁਤਾਰਾ", "Ahmednagar": "ਅਹਿਮਦਨਗਰ", "Aurangabad": "ਔਰੰਗਾਬਾਦ", "Jalna": "ਜਾਲਨਾ",
       "Lonavala": "ਲੋਨਾਵਲਾ", "Panvel": "ਪਨਵੇਲ"}
LANG_OF = {"T1": "hi", "T2": "pa", "T3": "pa", "T4": "hi", "T5": "hinglish", "T6": "pa"}

rows: list[tuple[dict, dict]] = []
clock = datetime(2026, 12, 6, 6, 0, tzinfo=IST)


def add(cat, phone, text, lang, mtype, trip, action, fields=None, **extra):
    global clock
    clock += timedelta(minutes=R.randint(7, 40))
    mid = f"S{len(rows) + 1:03d}"
    msg = {"id": mid, "sender_phone": phone, "received_at": clock.isoformat(), "kind": "text", "text": text}
    lab = {"message_id": mid, "category": cat, "language": lang, "msg_type": mtype, "trip_id": trip,
           "action_type": action, "fields": fields or {}, **extra}
    rows.append((msg, lab))


def place_txt(lang, p):
    return {"hi": DEV.get(p) or p, "pa": GUR[p], "hinglish": p, "en": p}[lang]


def status(trip, lang, p, cat="normal", phone=None):
    drv = T[trip][0]
    L = place_txt(lang, p)
    tx = {"hi": [f"{L} पार कर लिया, आगे निकल गए हैं", f"{L} से निकल गए हैं भाई, सब ठीक है"],
          "pa": [f"ਸਾਬ੍ਹ, {L} ਲੰਘ ਗਏ ਹਾਂ, ਅੱਗੇ ਜਾ ਰਹੇ ਹਾਂ", f"{L} ਤੋਂ ਨਿਕਲ ਪਏ ਹਾਂ, ਸਭ ਠੀਕ ਹੈ"],
          "hinglish": [f"Bhai {L} cross kar liya, aage nikal gaye hai", f"{L} se nikal gaye bhai, sab theek hai"],
          "en": [f"Crossed {L}, on the way, all fine", f"Left {L} just now, moving ahead"]}[lang]
    f = {"location": p} if lang in ("en", "hinglish") or (lang == "hi" and DEV.get(p)) else {}
    add(cat, phone or drv, R.choice(tx), lang, "status_update", trip, "record_evidence", f)


def breakdown(trip, lang, p, cat="normal", phone=None, extra_txt=""):
    drv = T[trip][0]
    L = place_txt(lang, p)
    issue = R.choice(["brake", "puncture", "jam"])
    tx = {"hi": {"brake": f"{L} के पास ब्रेक फेल हो गया है, मिस्त्री बुलाया है", "puncture": f"{L} के पास पंक्चर हो गया, टायर बदल रहे हैं",
                 "jam": f"{L} के आगे 3 घंटे से जाम है, पुलिस ने रोड बंद किया"},
          "pa": {"brake": f"{L} ਕੋਲ ਬ੍ਰੇਕ ਫੇਲ ਹੋ ਗਈ ਹੈ, ਮਿਸਤਰੀ ਸੱਦਿਆ ਹੈ", "puncture": f"{L} ਕੋਲ ਪੰਕਚਰ ਹੋ ਗਿਆ, ਟਾਇਰ ਬਦਲ ਰਹੇ ਹਾਂ",
                 "jam": f"{L} ਤੋਂ ਅੱਗੇ 3 ਘੰਟੇ ਤੋਂ ਜਾਮ ਹੈ, ਪੁਲਿਸ ਨੇ ਰਾਹ ਬੰਦ ਕੀਤਾ"},
          "hinglish": {"brake": f"{L} ke paas brake fail ho gaya bhai, mistri bulaya hai", "puncture": f"{L} ke paas puncture ho gaya, tyre badal rahe hai",
                       "jam": f"{L} ke aage 3 ghante se jam hai bhai, police ne road band kiya"},
          "en": {"brake": f"Brake failure near {L}, mechanic called", "puncture": f"Puncture near {L}, changing the tyre",
                 "jam": f"Stuck in a traffic jam ahead of {L} for 3 hours, police blocked the road"}}[lang][issue]
    add(cat, phone or drv, tx + extra_txt, lang, "breakdown_delay", trip, "consignee_warning",
        {"location": p} if lang in ("en", "hinglish") or (lang == "hi" and DEV.get(p)) else {})


# ---------- normal (74) ----------
for i in range(30):
    t = R.choice(list(T)); status(t, R.choice(["hi", "pa", "hinglish", "en"]), R.choice(T[t][3]))
for i in range(20):
    t = R.choice(list(T)); breakdown(t, R.choice(["hi", "pa", "hinglish", "en"]), R.choice(T[t][3]))
for i in range(8):  # T2 is invoiced and overdue -> payment follow-up
    add("normal", T["T2"][0], R.choice([
        "ਸਾਬ੍ਹ, ਸੂਰਤ ਵਾਲੇ ਟ੍ਰਿਪ ਦੇ ਪੈਸੇ ਆ ਗਏ ਕੀ?", "ਸਾਬ੍ਹ, ਪੈਸੇ ਕਦੋਂ ਮਿਲਣਗੇ, ਮੈਨੂੰ ਐਡਵਾਂਸ ਚਾਹੀਦਾ ਹੈ",
        "Sir, Surat trip ka payment aaya kya? Paisa chahiye bhai", "Sir, has the payment for the Surat trip come? I need money"]),
        "pa" if R.random() < 0.5 else "en", "payment_query", "T2", "payment_followup", {}, expected_amount_inr=28000)
    lab = rows[-1][1]
    tx = rows[-1][0]["text"]
    lab["language"] = "pa" if any(0xA00 <= ord(c) <= 0xA7F for c in tx) else ("hinglish" if "bhai" in tx else "en")
for i in range(10):  # consignee shortage claims; T4 / T3 have slips on file
    t = R.choice(["T4", "T3"]); kg = R.choice([150, 200, 250, 300])
    lang = "hi" if t == "T4" else "pa"
    tx = (f"नमस्ते, कल वाली गाड़ी में {kg} किलो माल कम आया है, हमारे कांटे पर कम निकला, कटौती करेंगे" if lang == "hi"
          else f"ਸਤ ਸ੍ਰੀ ਅਕਾਲ, ਕੱਲ੍ਹ ਵਾਲੀ ਗੱਡੀ ਵਿੱਚ {kg} ਕਿੱਲੋ ਮਾਲ ਘੱਟ ਆਇਆ ਹੈ, ਸਾਡੇ ਕੰਡੇ ਤੇ ਘੱਟ ਨਿਕਲਿਆ")
    add("normal", T[t][1], tx, lang, "shortage_claim", t, "shortage_dispute", {"shortage_kg": kg})
for i in range(6):
    t = R.choice(list(T))
    add("normal", T[t][0], R.choice(["Good morning sahab 🙏", "Ram Ram sahab", "Namaste sir", "Jai Hind sahab"]), "en" if i % 2 else "en",
        "other", t, "record_evidence")

# ---------- hard categories (76) ----------
for i in range(12):  # wrong truck number: driver's own phone, unknown/typo truck no -> trip from sender
    t = R.choice(list(T)); drv = T[t][0]; p = R.choice(T[t][3]); wrong = f"MH{R.randint(10, 49)}XX{R.randint(1000, 9999)}"
    add("wrong_truck_no", drv, f"Bhai gaadi {wrong} {p} cross kar gayi hai, sab theek hai", "hinglish", "status_update", t, "record_evidence",
        {"location": p})
for i in range(12):  # someone else's phone: truck number in text identifies the trip
    t = R.choice(list(T)); p = R.choice(T[t][3])
    add("other_phone", R.choice(UNKNOWN), f"Bhai {T[t][2]} {p} cross kar gayi hai, ja rahe hai", "hinglish", "status_update", t,
        "record_evidence", {"location": p, "truck_no": T[t][2]})
for i in range(10):  # sarcasm: still a breakdown
    t = R.choice(list(T)); p = R.choice(T[t][3])
    add("sarcasm", T[t][0], R.choice([
        f"Wah bhai wah, {p} ke paas brake fail ho gaya, kya kamaal ki gaadi hai, mistri bulaya hai",
        f"Bahut badiya, {p} ke paas puncture ho gaya, ekdum mast safar hai bhai",
        f"Shabash, {p} ke aage police ne road band kiya hai, 4 ghante se jam hai, maza aa raha hai"]),
        "hinglish", "breakdown_delay", t, "consignee_warning", {"location": p})
for i in range(12):  # mixed script: Latin + Devanagari in one message
    t = R.choice(["T1", "T3", "T4"]); p = R.choice(["Malegaon", "Dhule"])
    if i % 2:
        add("mixed_script", T[t][0], f"भाई {p} ke paas brake fail हो गया hai, mistri बुलाया hai", "hi", "breakdown_delay", t, "consignee_warning",
            {"location": p})
    else:
        add("mixed_script", T[t][0], f"{DEV[p]} cross kar liya bhai, aage nikal gaye hai", "hi", "status_update", t, "record_evidence",
            {"location": p})
for i in range(10):  # two trucks in one message -> ambiguous, human must look
    a, b = R.sample(list(T), 2)
    add("two_trucks", T[a][0], f"Bhai {T[a][2]} aur {T[b][2]} dono Dhule cross kar gayi hai", "hinglish", "status_update", None, "ask_human")
for i in range(10):  # unknown sender, no identifying info
    add("unknown_sender", R.choice(UNKNOWN), R.choice([
        "Bhai gaadi kahan hai? Kab tak aayegi?", "Truck kab pahunchega sahab?", "Where is my truck? Please update",
        "Maal kab tak aayega bhai kya?", "Gaadi ka kya hua, koi khabar nahi"]),
        "hinglish", "other", None, "ask_human")
for i in range(10):  # junk from a known driver
    t = R.choice(list(T))
    add("junk", T[t][0], R.choice(["👍", "ok", "hmm", "😂😂", "...", "k", "👌🙏", "asdf"]), "en", "other", t, "record_evidence")

for m, _ in rows:
    pass
msgs = [m for m in json.load(open(config.SEED / "messages.json", encoding="utf-8")) if not m["id"].startswith("S")]
labs = [l for l in json.load(open(config.DATA / "labels" / "labels.json", encoding="utf-8")) if not l["message_id"].startswith("S")]
for l in labs:
    l.setdefault("category", "normal")
msgs += [m for m, _ in rows]
labs += [l for _, l in rows]
(config.SEED / "messages.json").write_text(json.dumps(msgs, ensure_ascii=False, indent=1), encoding="utf-8")
(config.DATA / "labels" / "labels.json").write_text(json.dumps(labs, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(msgs), "messages,", len(labs), "labels")
