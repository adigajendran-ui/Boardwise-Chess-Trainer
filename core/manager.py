"""Bounded in-memory session registry."""
from __future__ import annotations

import threading
from collections import OrderedDict

from core.session import GameSession
from engine.stockfish import StockfishService
from config import MAX_SESSIONS


class SessionManager:
    def __init__(self, engine: StockfishService, models=None) -> None:
        self.engine = engine
        self.models = models
        self._sessions: OrderedDict[str, GameSession] = OrderedDict()
        self._lock = threading.RLock()

    def create(self, human_color: str) -> GameSession:
        with self._lock:
            session = GameSession(self.engine, human_color, self.models)
            self._sessions[session.id] = session
            while len(self._sessions) > MAX_SESSIONS:
                self._sessions.popitem(last=False)
            return session

    def get(self, session_id: str) -> GameSession:
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                raise KeyError("Game session not found. Start a new game.")
            self._sessions.move_to_end(session_id)
            return session
