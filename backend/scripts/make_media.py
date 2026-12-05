"""Render placeholder weighbridge slips / receipts from stub_outputs.json OCR text.
Member C replaces these with realistic ones (printed + photographed, or styled renders). python -m scripts.make_media
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from munshi.core import config  # noqa: E402


def main():
    from PIL import Image, ImageDraw, ImageFont
    stubs = json.loads((config.SEED / "stub_outputs.json").read_text(encoding="utf-8"))
    msgs = json.loads((config.SEED / "messages.json").read_text(encoding="utf-8"))
    try:
        font = ImageFont.truetype("cour.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
    for m in msgs:
        if m["kind"] != "image" or "ocr" not in stubs.get(m["id"], {}):
            continue
        lines = stubs[m["id"]]["ocr"].splitlines()
        img = Image.new("RGB", (620, 60 + 34 * len(lines)), (250, 247, 236))
        d = ImageDraw.Draw(img)
        for i, line in enumerate(lines):
            d.text((30, 30 + 34 * i), line, fill=(30, 30, 30), font=font)
        out = config.ROOT / m["media_path"]
        out.parent.mkdir(parents=True, exist_ok=True)
        img.rotate(1.5, expand=True, fillcolor=(200, 200, 200)).save(out, quality=85)
        print("wrote", out)


if __name__ == "__main__":
    main()
