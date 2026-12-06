"""Synthetic voice notes: TTS (gTTS) of the stub transcripts -> data/media/audio/*.ogg.  python -m scripts.make_audio"""
import json, subprocess, tempfile
from pathlib import Path
from gtts import gTTS
from munshi.core import config

stubs = json.loads((config.SEED / "stub_outputs.json").read_text(encoding="utf-8"))
out = config.MEDIA / "audio"; out.mkdir(parents=True, exist_ok=True)
for mid, v in stubs.items():
    if not isinstance(v, dict) or "transcript" not in v:
        continue
    with tempfile.TemporaryDirectory() as d:
        mp3 = Path(d) / "a.mp3"
        gTTS(v["transcript"], lang="pa" if v["language"] == "pa" else "hi").save(str(mp3))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3), "-ac", "1", "-ar", "16000",
                        "-c:a", "libopus", str(out / f"{mid}.ogg")], check=True)
    print("wrote", mid)
