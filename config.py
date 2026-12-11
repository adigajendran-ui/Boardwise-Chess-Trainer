"""Application configuration. All settings can be overridden with environment variables."""
from __future__ import annotations

import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("CHESS_DATA_DIR", ROOT / "data")).expanduser().resolve()
GAMES_DIR = DATA_DIR / "games"
REPORTS_DIR = DATA_DIR / "reports"
STATIC_DIR = ROOT / "static"

HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
ENGINE_DEPTH = max(8, min(int(os.getenv("ENGINE_DEPTH", "14")), 30))
ENGINE_MOVE_TIME = max(0.05, min(float(os.getenv("ENGINE_MOVE_TIME", "0.35")), 10.0))
ENGINE_THREADS = max(1, min(int(os.getenv("ENGINE_THREADS", "2")), 32))
ENGINE_HASH_MB = max(16, min(int(os.getenv("ENGINE_HASH_MB", "256")), 4096))
MAX_SESSIONS = max(1, min(int(os.getenv("MAX_SESSIONS", "12")), 100))


def resolve_stockfish() -> str | None:
    """Resolve an explicitly configured engine, then a platform PATH installation."""
    configured = os.getenv("STOCKFISH_PATH", "").strip()
    candidates = [configured] if configured else []
    candidates += ["stockfish.exe", "stockfish"]
    for candidate in candidates:
        if not candidate:
            continue
        path = Path(candidate).expanduser()
        if path.is_file():
            return str(path.resolve())
        located = shutil.which(candidate)
        if located:
            return located
    return None
