# Windows equivalent of `make run` (if make is unavailable):  ./run.ps1 [seed|run|replay|test|eval|baseline|media]
param([string]$task = "run")
switch ($task) {
  "seed"     { python -m scripts.seed }
  "run"      { python -m scripts.seed; python -m uvicorn munshi.app:app --reload --port 8000 }
  "replay"   { python -m scripts.replay }
  "test"     { python -m pytest -q }
  "eval"     { python -m eval.run_eval --system munshi }
  "baseline" { python -m eval.run_eval --system claude_only }
  "media"    { python -m scripts.make_media }
}
