"""Build the 6-slide deck from the measured results.   python -m scripts.make_deck   ->  docs/Trip_Munshi_deck.pptx"""
import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "eval" / "results"
full = json.loads((RES / "munshi_live.json").read_text(encoding="utf-8"))["summary"]
claude = json.loads((RES / "claude_only_live.json").read_text(encoding="utf-8"))["summary"]
learn = json.loads((RES / "learning.json").read_text())

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.33), Inches(7.5)
INK, ACCENT = RGBColor(0x0F, 0x17, 0x2A), RGBColor(0x25, 0x63, 0xEB)


def slide(title, bullets, notes="", image=None, table=None):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    tb = s.shapes.add_textbox(Inches(0.6), Inches(0.35), Inches(12), Inches(1)).text_frame
    tb.text = title
    tb.paragraphs[0].font.size, tb.paragraphs[0].font.bold, tb.paragraphs[0].font.color.rgb = Pt(34), True, ACCENT
    width = Inches(6.2) if image else Inches(12)
    body = s.shapes.add_textbox(Inches(0.6), Inches(1.5), width, Inches(5.5)).text_frame
    body.word_wrap = True
    for i, b in enumerate(bullets):
        p = body.paragraphs[0] if i == 0 else body.add_paragraph()
        p.text, p.font.size, p.font.color.rgb = b, Pt(20), INK
        p.space_after = Pt(10)
    if image:
        s.shapes.add_picture(str(image), Inches(7), Inches(1.6), width=Inches(6))
    if table:
        rows, cols = len(table), len(table[0])
        t = s.shapes.add_table(rows, cols, Inches(0.6), Inches(4.4), Inches(12), Inches(0.5 * rows)).table
        for r, row in enumerate(table):
            for c, val in enumerate(row):
                t.cell(r, c).text = str(val)
                for p in t.cell(r, c).text_frame.paragraphs:
                    p.font.size = Pt(15)
    s.notes_slide.notes_text_frame.text = notes


slide("The problem", [
    "Small truck operators run on WhatsApp: Hindi and Punjabi voice notes, slip photos, no trip IDs.",
    "One unbilled detention day = ₹1,200-2,400. One accepted false shortage = ₹4,000+.",
    "A munshi (clerk) reads 80 messages a day and has to remember which truck, which contract, which slip.",
    "Fleet software needs a driver app and GPS. These drivers will never install one."])
slide("Why now", [
    "Open speech, OCR and language models now handle Indian languages well enough to read a voice note.",
    "Serverless inference (SIE) makes ~10 specialised models one API: no GPUs to run.",
    "WhatsApp is already the operating system of this business."])
slide("The product", [
    "Message in (voice / photo / text) → right trip, without a trip ID → contract maths → draft in the recipient's language.",
    "A confidence gate: unsure items go to the top of the queue in red. A human approves every send.",
    "Proactive: detention started, payment overdue, truck silent 6 h, owner's morning brief.",
    "Learns from the munshi's corrections. Evidence pack (slip, clause, calculation) prints to PDF."],
    image=ROOT.parent / "docs" / "img" / "architecture.png")
slide("How SIE is used", [
    "Whisper large-v3-turbo: Hindi / Punjabi voice notes → text",
    "GLM-OCR: weighbridge slips and bills → fields",
    "MADLAD-400: Hindi / Punjabi → English for the classifiers",
    "GLiClass + GLiNER: message type, truck number, places, amounts",
    "bge-m3 + Qwen3 reranker: match a message to a trip; learn from corrections",
    "Contract rules are plain code: amounts are exact. Claude only writes the words."])
slide("Results (168 synthetic messages)", [
    f"Right trip {full['trip_acc']}% with {full['silent_wrong_trip']} silent wrong trips, versus Claude-only {claude['trip_acc']}% with {claude['silent_wrong_trip']}.",
    f"About ₹{full['inr_per_100']:.0f} per 100 messages and {full['s_per_msg']} s each, versus ₹{claude['inr_per_100']:.0f} and {claude['s_per_msg']} s.",
    f"Learning: {learn['before_pct']:.0f}% → {learn['after_pct']:.0f}% after {learn['corrections']} corrections (a scenario built to need it).",
    "All data is synthetic and thresholds were tuned on it: treat these as optimistic."],
    table=[["System", "Trip %", "Action %", "Amount %", "Silent wrong", "₹ / 100 msgs"],
           ["Trip Munshi", full["trip_acc"], full["action_acc"], full["amount_exact"], full["silent_wrong_trip"], f"{full['inr_per_100']:.0f}"],
           ["Claude-only", claude["trip_acc"], claude["action_acc"], claude["amount_exact"], claude["silent_wrong_trip"], f"{claude['inr_per_100']:.0f}"]])
slide("Roadmap and honest limits", [
    "Next 30 days: real voice notes and slips from one operator; held-out accuracy; WhatsApp Business API number via a BSP.",
    "Then: owner mobile view, Tally / invoice export, per-customer tone learning.",
    "Limits today: synthetic data; Punjabi speech measured on 6 TTS notes only; human precision 33% (over-cautious gate); rerank shows no gain on our set."])
out = ROOT / "docs" / "Trip_Munshi_deck.pptx"
prs.save(out)
print("wrote", out, len(prs.slides), "slides")
