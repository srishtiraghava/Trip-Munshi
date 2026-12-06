"""Runtime config from .env. MUNSHI_MODE controls every external call.

fixture : no network. Stubs return hand-written outputs (data/seed/stub_outputs.json) + heuristics.
live    : call SIE / Claude / Twilio for real; every response is written to data/cache/.
replay  : read data/cache/ first (what live mode saved); fall back to fixture. DEMO DEFAULT.
"""
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:  # dotenv optional
    pass

ROOT = Path(__file__).resolve().parents[2]  # backend/
DATA = ROOT / "data"
CACHE = DATA / "cache"
SEED = DATA / "seed"
MEDIA = DATA / "media"

MODE = os.getenv("MUNSHI_MODE", "fixture")  # fixture | live | replay
DB_PATH = Path(os.getenv("MUNSHI_DB", str(DATA / "munshi.db")))
CONFIDENCE_THRESHOLD = float(os.getenv("MUNSHI_CONFIDENCE_THRESHOLD", "0.75"))
# Ablation switches (eval/compare.py flips these): the full system has both on.
RERANK_ENABLED = os.getenv("MUNSHI_RERANK", "1") != "0"
LEARNING_ENABLED = os.getenv("MUNSHI_LEARNING", "1") != "0"
SIM_NOW = os.getenv("MUNSHI_SIM_NOW")  # ISO time; "now" for detention math during replay

# SIE (Superlinked Inference Engine). SDK reads SIE_API_KEY / SIE_BASE_URL itself.
SIE_API_KEY = os.getenv("SIE_API_KEY", "")
SIE_BASE_URL = os.getenv("SIE_BASE_URL", "")  # empty => serverless https://api.superlinked.com

# Model IDs - all verified present in the SIE catalog (superlinked.com/models) on 2026-12-05.
# Serverless availability marked in docs/PLAN.md. Change here only.
SIE_MODELS = {
    "stt": os.getenv("SIE_STT_MODEL", "openai/whisper-large-v3-turbo"),
    "ocr": os.getenv("SIE_OCR_MODEL", "zai-org/GLM-OCR"),
    "translate": os.getenv("SIE_TRANSLATE_MODEL", "google/madlad400-3b-mt"),
    "classify": os.getenv("SIE_CLASSIFY_MODEL", "knowledgator/gliclass-instruct-large-v1.0"),
    "ner": os.getenv("SIE_NER_MODEL", "urchade/gliner_multi-v2.1"),
    "schema_extract": os.getenv("SIE_SCHEMA_MODEL", "fastino/gliner2-large-v1"),
    "embed": os.getenv("SIE_EMBED_MODEL", "BAAI/bge-m3"),
    "rerank": os.getenv("SIE_RERANK_MODEL", "Qwen/Qwen3-Reranker-0.6B"),
    "guard": os.getenv("SIE_GUARD_MODEL", "ibm-granite/granite-guardian-3.0-2b"),
    "cheap_llm": os.getenv("SIE_CHEAP_LLM", "Qwen/Qwen3.8-27B-FP8"),
}

# Claude (frontier LLM: drafting + Claude-only baseline)
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-opus-5-5")

# Twilio WhatsApp sandbox
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
def _wa(n: str) -> str:
    """Normalise to 'whatsapp:+<digits>' (tolerates 'whatsapp:++1...', spaces, missing prefix)."""
    d = "".join(c for c in n.split("#")[0] if c.isdigit())
    return f"whatsapp:+{d}"


TWILIO_WHATSAPP_FROM = _wa(os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886"))  # sandbox number
# Demo: seed parties have fake numbers. If set, EVERY approved message goes to this joined phone instead
# (the real recipient is prefixed in the text). E.g. MUNSHI_DEMO_PHONE=+919876543210
DEMO_PHONE = os.getenv("MUNSHI_DEMO_PHONE", "").strip()
TWILIO_SANDBOX_JOIN_CODE = os.getenv("TWILIO_SANDBOX_JOIN_CODE", "")  # e.g. "bright-tiger" (Twilio console)
SEND_MODE = os.getenv("MUNSHI_SEND_MODE", "simulate")  # simulate | twilio
