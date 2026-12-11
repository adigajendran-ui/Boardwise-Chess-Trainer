"""Transactional per-player chess game state."""
from __future__ import annotations

import logging
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import chess
import chess.pgn

from config import ENGINE_DEPTH, ENGINE_MOVE_TIME, GAMES_DIR
from engine.stockfish import EngineUnavailable, StockfishService
from openings.book import OpeningBook

log = logging.getLogger(__name__)


class GameError(ValueError):
    """A user-visible game operation could not be completed."""


class GameSession:
    def __init__(self, engine: StockfishService, human_color: str = "white", models=None) -> None:
        if human_color not in {"white", "black"}:
            raise GameError("Choose either White or Black.")
        self.id = str(uuid.uuid4())
        self.engine = engine
        self.models = models
        self.human_color = chess.WHITE if human_color == "white" else chess.BLACK
        self.board = chess.Board()
        self.moves_san: list[str] = []
        self.moves_uci: list[str] = []
        self.reviews: list[dict[str, Any]] = []
        self.turn_snapshots: list[dict[str, Any]] = []
        self.last_analysis: dict[str, Any] | None = None
        self.claimed_draw: str | None = None
        self.saved_path: str | None = None
        self.created_at = datetime.now(timezone.utc).isoformat()
        self.lock = threading.RLock()
        self.openings = OpeningBook()

        # A human choosing Black receives the engine's first move before play begins.
        if self.human_color == chess.BLACK:
            self._play_engine_move()
        try:
            initial_lines = self.engine.analyse(self.board, depth=ENGINE_DEPTH, multipv=1)
            self.last_analysis = initial_lines[0] if initial_lines else None
        except Exception as exc:
            log.warning("Initial position evaluation unavailable: %s", exc)
            self.last_analysis = None

    def _play_engine_move(self) -> None:
        move = self.engine.play(self.board, time_limit=ENGINE_MOVE_TIME)
        san = self.board.san(move)
        self.board.push(move)
        self.moves_san.append(san)
        self.moves_uci.append(move.uci())

    def _review(self, board_before: chess.Board, move: chess.Move) -> dict[str, Any]:
        try:
            return self.engine.review_move(board_before, move, depth=ENGINE_DEPTH)
        except EngineUnavailable:
            raise
        except Exception as exc:  # Analysis failure should not corrupt an otherwise legal game.
            log.warning("Move review failed: %s", exc)
            return {"label": "Unrated", "centipawn_loss": None, "best_move": None, "depth": None}

    def play(self, uci: str) -> dict[str, Any]:
        with self.lock:
            if self.board.is_game_over(claim_draw=False) or self.claimed_draw:
                raise GameError("This game has ended. Start a new game to continue.")
            if self.board.turn != self.human_color:
                raise GameError("It is not your turn.")
            try:
                move = chess.Move.from_uci(uci)
            except ValueError as exc:
                raise GameError("Move must use UCI notation, for example e2e4.") from exc
            if move not in self.board.legal_moves:
                raise GameError("That move is not legal in the current position.")

            snapshot = {
                "board": self.board.copy(stack=True),
                "moves_san": self.moves_san.copy(),
                "moves_uci": self.moves_uci.copy(),
                "reviews": self.reviews.copy(),
                "analysis": self.last_analysis,
            }
            before = self.board.copy(stack=False)
            review = self._review(before, move)
            if self.models is not None:
                review["ml_prediction"] = self.models.predict_quality(before, move)
            san = self.board.san(move)
            self.board.push(move)
            self.moves_san.append(san)
            self.moves_uci.append(move.uci())
            self.reviews.append(review)

            try:
                if not self.board.is_game_over(claim_draw=False):
                    self._play_engine_move()
                if self.board.is_game_over(claim_draw=False):
                    self.last_analysis = None
                else:
                    try:
                        lines = self.engine.analyse(self.board, depth=ENGINE_DEPTH, multipv=1)
                        self.last_analysis = lines[0] if lines else None
                    except Exception as exc:
                        log.warning("Post-move evaluation unavailable: %s", exc)
                        self.last_analysis = None
                self.turn_snapshots.append(snapshot)
            except Exception:
                self.board = snapshot["board"]
                self.moves_san = snapshot["moves_san"]
                self.moves_uci = snapshot["moves_uci"]
                self.reviews = snapshot["reviews"]
                self.last_analysis = snapshot["analysis"]
                raise

            if self.board.is_game_over(claim_draw=False):
                try:
                    self._persist_completed_game()
                except OSError as exc:
                    log.exception("Completed game could not be saved: %s", exc)
            return self.state()

    def undo(self) -> dict[str, Any]:
        with self.lock:
            if self.claimed_draw:
                self.claimed_draw = None
                if self.saved_path:
                    try:
                        saved = Path(self.saved_path).resolve()
                        if saved.parent == GAMES_DIR.resolve() and saved.name.startswith("game_"):
                            saved.unlink(missing_ok=True)
                    except OSError:
                        log.warning("Could not remove PGN after undoing a draw claim")
                self.saved_path = None
                return self.state()
            if not self.turn_snapshots:
                raise GameError("There is no completed human turn to undo.")
            snapshot = self.turn_snapshots.pop()
            self.board = snapshot["board"]
            self.moves_san = snapshot["moves_san"]
            self.moves_uci = snapshot["moves_uci"]
            self.reviews = snapshot["reviews"]
            self.last_analysis = snapshot["analysis"]
            self.claimed_draw = None
            if self.saved_path:
                try:
                    saved = Path(self.saved_path).resolve()
                    if saved.parent == GAMES_DIR.resolve() and saved.name.startswith("game_"):
                        saved.unlink(missing_ok=True)
                except OSError:
                    log.warning("Could not remove superseded PGN after undo")
            self.saved_path = None
            return self.state()

    def claim_draw(self) -> dict[str, Any]:
        with self.lock:
            if self.board.turn != self.human_color:
                raise GameError("A draw can only be claimed on your turn.")
            if self.board.can_claim_threefold_repetition():
                self.claimed_draw = "Threefold repetition"
            elif self.board.can_claim_fifty_moves():
                self.claimed_draw = "Fifty-move rule"
            else:
                raise GameError("A draw cannot be claimed in this position.")
            try:
                self._persist_completed_game()
            except OSError as exc:
                log.exception("Claimed-draw game could not be saved: %s", exc)
            return self.state()

    def _persist_completed_game(self) -> None:
        if self.saved_path:
            return
        GAMES_DIR.mkdir(parents=True, exist_ok=True)
        game = chess.pgn.Game.from_board(self.board)
        game.headers["Event"] = "Boardwise Training Game"
        game.headers["Site"] = "Local application"
        game.headers["Date"] = datetime.now().strftime("%Y.%m.%d")
        game.headers["White"] = "Player" if self.human_color == chess.WHITE else "Stockfish"
        game.headers["Black"] = "Stockfish" if self.human_color == chess.WHITE else "Player"
        opening = self.openings.identify(self.moves_uci)
        if opening:
            game.headers["Opening"] = opening["name"]
            game.headers["ECO"] = opening["eco"]
        if self.claimed_draw:
            game.headers["Result"] = "1/2-1/2"
            game.headers["Termination"] = self.claimed_draw
        else:
            outcome = self.board.outcome(claim_draw=False)
            if outcome is not None:
                game.headers["Result"] = outcome.result()
                game.headers["Termination"] = outcome.termination.name.replace("_", " ").title()
        target = GAMES_DIR / f"game_{self.id.replace('-', '')}.pgn"
        temp = target.with_suffix(".pgn.tmp")
        try:
            with temp.open("w", encoding="utf-8") as handle:
                exporter = chess.pgn.FileExporter(handle)
                game.accept(exporter)
            temp.replace(target)
        except OSError:
            temp.unlink(missing_ok=True)
            raise
        self.saved_path = str(target)

    def _move_record(self, index: int, san: str) -> dict[str, Any]:
        human_parity = 0 if self.human_color == chess.WHITE else 1
        review_index = index // 2 if human_parity == 0 else (index - 1) // 2
        review = self.reviews[review_index] if index % 2 == human_parity and 0 <= review_index < len(self.reviews) else None
        return {"ply": index + 1, "number": (index // 2) + 1,
                "color": "white" if index % 2 == 0 else "black", "san": san,
                "uci": self.moves_uci[index], "review": review}

    def state(self) -> dict[str, Any]:
        with self.lock:
            outcome = self.board.outcome(claim_draw=False)
            is_over = outcome is not None or self.claimed_draw is not None
            legal = [move.uci() for move in self.board.legal_moves] if not is_over else []
            opening = self.openings.identify(self.moves_uci)
            current_review = self.reviews[-1] if self.reviews else None
            return {
                "session_id": self.id,
                "fen": self.board.fen(),
                "turn": "white" if self.board.turn == chess.WHITE else "black",
                "human_color": "white" if self.human_color == chess.WHITE else "black",
                "legal_moves": legal,
                "moves": [self._move_record(i, san) for i, san in enumerate(self.moves_san)],
                "opening": opening or {"name": "Unclassified opening", "eco": "—"},
                "ml_opening_prediction": self.models.predict_opening(self.board) if self.models is not None and len(self.moves_uci) <= 14 else None,
                "evaluation": self.last_analysis,
                "last_review": current_review,
                "is_check": self.board.is_check(),
                "is_over": is_over,
                "result": ("1/2-1/2" if self.claimed_draw else outcome.result() if outcome else None),
                "termination": self.claimed_draw or (outcome.termination.name.replace("_", " ").title() if outcome else None),
                "can_claim_draw": not is_over and (self.board.can_claim_threefold_repetition() or self.board.can_claim_fifty_moves()),
                "can_undo": bool(self.turn_snapshots),
                "saved": bool(self.saved_path),
                "engine_ready": self.engine.ready,
            }
