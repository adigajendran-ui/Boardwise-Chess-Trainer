"""Thread-safe Stockfish UCI adapter built on python-chess."""
from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import Any

import chess
import chess.engine

from config import ENGINE_DEPTH, ENGINE_HASH_MB, ENGINE_MOVE_TIME, ENGINE_THREADS, resolve_stockfish

log = logging.getLogger(__name__)


class EngineUnavailable(RuntimeError):
    """Raised when a chess-engine operation is requested without a ready engine."""


class StockfishService:
    """Owns one UCI engine process and serializes every interaction with it."""

    def __init__(self) -> None:
        self._engine: chess.engine.SimpleEngine | None = None
        self._lock = threading.RLock()
        self.path: str | None = None
        self.error: str | None = None

    @property
    def ready(self) -> bool:
        return self._engine is not None

    def start(self) -> None:
        with self._lock:
            if self._engine is not None:
                return
            path = resolve_stockfish()
            if not path:
                self.error = (
                    "Stockfish was not found. Install it and set STOCKFISH_PATH, "
                    "or add the executable to PATH."
                )
                log.warning(self.error)
                return
            candidate = None
            try:
                candidate = chess.engine.SimpleEngine.popen_uci(path, timeout=10.0)
                candidate.configure({"Threads": ENGINE_THREADS, "Hash": ENGINE_HASH_MB})
                self._engine = candidate
                self.path = str(Path(path).resolve())
                self.error = None
                log.info("Stockfish ready: %s", self.path)
            except (OSError, chess.engine.EngineError, TimeoutError) as exc:
                self.error = f"Stockfish failed to start: {exc}"
                self._engine = None
                if candidate is not None:
                    try:
                        candidate.quit()
                    except Exception:
                        pass
                log.exception(self.error)

    def _require(self) -> chess.engine.SimpleEngine:
        if self._engine is None:
            raise EngineUnavailable(self.error or "Stockfish is unavailable.")
        return self._engine

    def _invalidate(self, action: str, exc: Exception) -> EngineUnavailable:
        self.error = f"Stockfish failed during {action}: {exc}"
        failed_engine = self._engine
        self._engine = None
        if failed_engine is not None:
            try:
                failed_engine.quit()
            except Exception:
                pass
        log.error("%s", self.error)
        return EngineUnavailable(self.error)

    def play(self, board: chess.Board, *, time_limit: float = ENGINE_MOVE_TIME) -> chess.Move:
        with self._lock:
            engine = self._require()
            try:
                result = engine.play(board, chess.engine.Limit(time=max(0.05, min(time_limit, 10.0))))
                if result.move is None or result.move not in board.legal_moves:
                    raise self._invalidate("move selection", RuntimeError("Stockfish returned no legal move."))
                return result.move
            except (chess.engine.EngineError, OSError, TimeoutError) as exc:
                raise self._invalidate("move selection", exc) from exc

    def analyse(self, board: chess.Board, *, depth: int = ENGINE_DEPTH, multipv: int = 1) -> list[dict[str, Any]]:
        with self._lock:
            engine = self._require()
            limit = chess.engine.Limit(depth=max(8, min(depth, 30)))
            try:
                raw = engine.analyse(board, limit, multipv=max(1, min(multipv, 3)))
                infos = raw if isinstance(raw, list) else [raw]
                result: list[dict[str, Any]] = []
                for info in infos:
                    pv = info.get("pv", [])
                    score = info.get("score")
                    pov = score.pov(chess.WHITE) if score is not None else None
                    mate = pov.mate() if pov is not None else None
                    cp = pov.score(mate_score=100000) if pov is not None else None
                    pv_san: list[str] = []
                    pv_board = board.copy(stack=False)
                    for move in pv[:8]:
                        if move not in pv_board.legal_moves:
                            break
                        pv_san.append(pv_board.san(move))
                        pv_board.push(move)
                    result.append({
                        "score_cp": cp,
                        "mate": mate,
                        "depth": info.get("depth"),
                        "best_move": board.uci(pv[0]) if pv else None,
                        "principal_variation": pv_san,
                    })
                return result
            except (chess.engine.EngineError, OSError, TimeoutError) as exc:
                raise self._invalidate("position analysis", exc) from exc

    def review_move(self, before: chess.Board, played: chess.Move, *, depth: int = ENGINE_DEPTH) -> dict[str, Any]:
        """Compare the played move with the engine's top line in mover-relative centipawns."""
        with self._lock:
            engine = self._require()
            mover = before.turn
            try:
                best_info = engine.analyse(before, chess.engine.Limit(depth=max(8, min(depth, 30))))
                principal_variation = best_info.get("pv") or []
                best = principal_variation[0] if principal_variation else None
                after = before.copy(stack=False)
                after.push(played)
                best_score = best_info.get("score")
                best_cp = best_score.pov(mover).score(mate_score=100000) if best_score else None
                if after.is_game_over(claim_draw=False):
                    outcome = after.outcome(claim_draw=False)
                    if outcome is not None and outcome.winner == mover:
                        played_cp = 100000
                    elif outcome is not None and outcome.winner is not None:
                        played_cp = -100000
                    else:
                        played_cp = 0
                else:
                    played_info = engine.analyse(after, chess.engine.Limit(depth=max(8, min(depth, 30))))
                    played_score = played_info.get("score")
                    played_cp = played_score.pov(mover).score(mate_score=100000) if played_score else None
                loss = max(0, best_cp - played_cp) if best_cp is not None and played_cp is not None else None
                if loss is None:
                    label = "Unrated"
                elif loss <= 20:
                    label = "Best"
                elif loss <= 60:
                    label = "Good"
                elif loss <= 120:
                    label = "Inaccuracy"
                elif loss <= 250:
                    label = "Mistake"
                else:
                    label = "Blunder"
                return {
                    "label": label,
                    "centipawn_loss": loss,
                    "best_move": before.uci(best) if best else None,
                    "depth": best_info.get("depth"),
                    "best_score_cp": best_cp,
                    "played_score_cp": played_cp,
                }
            except (chess.engine.EngineError, OSError, TimeoutError) as exc:
                raise self._invalidate("move review", exc) from exc

    def close(self) -> None:
        with self._lock:
            if self._engine is not None:
                try:
                    self._engine.quit()
                except (chess.engine.EngineError, chess.engine.EngineTerminatedError, OSError):
                    log.exception("Error while shutting down Stockfish")
                finally:
                    self._engine = None
