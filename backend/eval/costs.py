"""Cost model. Prices are ASSUMPTIONS taken from the public catalog numbers in docs/EVAL.md; edit here only.

Every call (live or served from cache) is counted by namespace in munshi.adapters.cache.COUNTS, so a replay
run reports the same cost as the live run that filled the cache.
"""
USD_INR = 84.0
AUDIO_SECONDS_PER_NOTE = 5.0      # our synthetic notes are ~3-6 s; real notes will be longer (cost scales linearly)
TOK_PER_CHAR = 0.4                # rough; Devanagari/Gurmukhi tokenise worse than English
SIE_TOKENS_PER_CALL = 60

PRICES = {  # USD per unit
    "sie_stt": 0.00276 * AUDIO_SECONDS_PER_NOTE / 60,     # per call (Whisper turbo, per audio minute)
    "sie_ocr": 0.25 / 1000,                               # per image
    "sie_ner": 0.0907 * SIE_TOKENS_PER_CALL / 1e6,
    "sie_classify": 0.19 * SIE_TOKENS_PER_CALL / 1e6,
    "sie_embed": 0.0, "sie_rerank": 0.0, "sie_translate": 0.0, "sie_schema": 0.0, "sie_guard": 0.0,  # catalog price not published: counted at 0, flagged
}
UNPRICED = ["sie_embed", "sie_rerank", "sie_translate", "sie_schema", "sie_guard"]
CLAUDE_IN_PER_M, CLAUDE_OUT_PER_M = 4.0, 20.0             # the EVAL.md reference rates (Opus-class). Haiku-class would be far cheaper.


def sie_cost(counts: dict[str, int]) -> float:
    return sum(PRICES.get(k, 0.0) * n for k, n in counts.items() if k.startswith("sie_"))


def claude_cost(est: list[dict]) -> float:
    tin = sum(e["in_chars"] for e in est) * TOK_PER_CHAR
    tout = sum(e["out_chars"] for e in est) * TOK_PER_CHAR
    return tin / 1e6 * CLAUDE_IN_PER_M + tout / 1e6 * CLAUDE_OUT_PER_M
