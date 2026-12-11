"""Check the local Python environment and configured Stockfish executable."""
from __future__ import annotations

import argparse
import importlib
import platform
import sys

ROOT = __import__("pathlib").Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from config import resolve_stockfish


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify the local Boardwise runtime.")
    parser.add_argument(
        "--allow-missing-engine", action="store_true",
        help="allow launch in degraded mode when Stockfish is not installed",
    )
    args = parser.parse_args()
    print(f"Python: {platform.python_version()} ({sys.executable})")
    if sys.version_info < (3, 11) or sys.version_info >= (3, 14):
        print("ERROR: Python 3.11–3.13 is required.")
        return 1
    required = ("fastapi", "uvicorn", "chess", "pydantic", "numpy", "pandas", "sklearn", "joblib")
    missing = []
    for module in required:
        try:
            loaded = importlib.import_module(module)
            print(f"OK: {module} {getattr(loaded, '__version__', '')}".rstrip())
        except ImportError:
            missing.append(module)
            print(f"MISSING: {module}")
    engine = resolve_stockfish()
    if engine:
        print(f"Stockfish executable: {engine}")
    else:
        print("MISSING: Stockfish. Configure STOCKFISH_PATH or add stockfish to PATH.")
    if missing:
        print("Required Python packages are missing. Follow README.md setup instructions.")
        return 1
    if not engine:
        print("Python dependencies are ready, but engine-backed gameplay is unavailable.")
        if args.allow_missing_engine:
            print("Continuing in degraded mode so the app health page can be opened.")
            return 0
        print("Install Stockfish or configure STOCKFISH_PATH before starting a game.")
        return 1
    print("Environment checks passed. Stockfish will be handshaken when the app starts.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
