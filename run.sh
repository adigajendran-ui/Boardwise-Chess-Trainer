#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -f .venv/bin/python ]]; then echo "Virtual environment not found. Run ./setup.sh first." >&2; exit 1; fi
source .venv/bin/activate
if [[ -f .env ]]; then set -a; source .env; set +a; fi
python scripts/check_environment.py --allow-missing-engine
exec python app.py
