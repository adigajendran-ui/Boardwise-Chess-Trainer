#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-python3}"
"$PYTHON" - <<'PY'
import sys
if sys.version_info < (3, 11) or sys.version_info >= (3, 14):
    raise SystemExit("Boardwise requires Python 3.11–3.13.")
PY
if [[ ! -d .venv ]]; then "$PYTHON" -m venv .venv; fi
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
mkdir -p data/games data/training_pgn data/reports
[[ -f .env ]] || cp .env.example .env
echo "Setup complete. Install Stockfish, configure STOCKFISH_PATH in .env, then run ./run.sh."
