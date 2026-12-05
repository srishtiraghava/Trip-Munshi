PY ?= python

.PHONY: install seed run replay test eval baseline media tunnel

install:
	$(PY) -m pip install -r requirements.txt

seed:
	$(PY) -m scripts.seed

run: seed
	$(PY) -m uvicorn munshi.app:app --reload --port 8000

replay:
	$(PY) -m scripts.replay

test:
	$(PY) -m pytest -q

eval:
	$(PY) -m eval.run_eval --system munshi

baseline:
	$(PY) -m eval.run_eval --system claude_only

media:
	$(PY) -m scripts.make_media

# expose localhost for the Twilio webhook (needs ngrok or cloudflared installed)
tunnel:
	ngrok http 8000
