"""Build opening and engine-labelled move datasets from user-supplied PGNs.

Place PGN files in data/training_pgn/. No sample or personal games are bundled.
"""
from __future__ import annotations

import csv
import hashlib
import json
import logging
import sys
from pathlib import Path

import chess
import chess.pgn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from config import DATA_DIR
from engine.stockfish import StockfishService
from ml.features import TOTAL_FEATURES, move_vector, position_features
from openings.book import OpeningBook

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")


def game_group_id(game: chess.pgn.Game) -> str:
    """Return a stable content-derived group ID, independent of the source filename."""
    identity = {
        "headers": sorted((str(key), str(value)) for key, value in game.headers.items()),
        "initial_fen": game.board().fen(),
        "moves": [move.uci() for move in game.mainline_moves()],
    }
    payload = json.dumps(identity, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def main() -> int:
    source = DATA_DIR / "training_pgn"
    processed = DATA_DIR / "processed"
    source.mkdir(parents=True, exist_ok=True)
    processed.mkdir(parents=True, exist_ok=True)
    files = sorted(source.glob("*.pgn"))
    if not files:
        logging.error("No PGN files found. Add PGNs to %s", source)
        return 2

    engine = StockfishService()
    engine.start()
    if not engine.ready:
        logging.error("Stockfish is required to create move-quality labels: %s", engine.error)
        return 2

    opening_path = processed / "opening_positions.csv"
    quality_path = processed / "move_quality.csv"
    opening_temp = opening_path.with_suffix(".csv.tmp")
    quality_temp = quality_path.with_suffix(".csv.tmp")
    opening_fields = ["game_id", "ply", "label", *(f"f{i}" for i in range(783))]
    quality_fields = ["game_id", "ply", "color", "label", "centipawn_loss", *(f"f{i}" for i in range(TOTAL_FEATURES))]
    opening_count = 0
    quality_count = 0
    max_positions = 10000
    book = OpeningBook()

    try:
        with opening_temp.open("w", newline="", encoding="utf-8") as opening_file, \
                quality_temp.open("w", newline="", encoding="utf-8") as quality_file:
            opening_writer = csv.DictWriter(opening_file, fieldnames=opening_fields)
            quality_writer = csv.DictWriter(quality_file, fieldnames=quality_fields)
            opening_writer.writeheader()
            quality_writer.writeheader()

            for path in files:
                with path.open("r", encoding="utf-8", errors="replace") as handle:
                    while game := chess.pgn.read_game(handle):
                        if game.errors:
                            logging.warning("Skipping malformed game in %s", path.name)
                            continue

                        mainline_moves = list(game.mainline_moves())
                        game_id = game_group_id(game)
                        opening_label = game.headers.get("Opening")
                        if not opening_label:
                            identified = book.identify([move.uci() for move in mainline_moves])
                            opening_label = identified["name"] if identified else None

                        if opening_label:
                            board = game.board()
                            for ply, move in enumerate(mainline_moves[:14]):
                                opening_writer.writerow({
                                    "game_id": game_id,
                                    "ply": ply,
                                    "label": opening_label,
                                    **{f"f{i}": value for i, value in enumerate(position_features(board))},
                                })
                                opening_count += 1
                                board.push(move)

                        board = game.board()
                        for ply, move in enumerate(mainline_moves):
                            if quality_count >= max_positions:
                                break
                            if move not in board.legal_moves:
                                logging.warning("Stopping an invalid mainline in %s", path.name)
                                break
                            review = engine.review_move(board, move)
                            if review.get("label") not in {"Best", "Good", "Inaccuracy", "Mistake", "Blunder"}:
                                board.push(move)
                                continue
                            quality_writer.writerow({
                                "game_id": game_id,
                                "ply": ply,
                                "color": "white" if board.turn == chess.WHITE else "black",
                                "label": review["label"],
                                "centipawn_loss": review["centipawn_loss"],
                                **{f"f{i}": value for i, value in enumerate(move_vector(board, move))},
                            })
                            quality_count += 1
                            board.push(move)

        # Promote completed outputs atomically. Empty successful runs remove stale datasets.
        if opening_count:
            opening_temp.replace(opening_path)
            logging.info("Wrote %s opening positions to %s", opening_count, opening_path)
        else:
            opening_temp.unlink(missing_ok=True)
            opening_path.unlink(missing_ok=True)
            logging.warning("No opening positions generated; removed any stale output")

        if quality_count:
            quality_temp.replace(quality_path)
            logging.info("Wrote %s move-quality positions to %s", quality_count, quality_path)
        else:
            quality_temp.unlink(missing_ok=True)
            quality_path.unlink(missing_ok=True)
            logging.warning("No move-quality positions generated; removed any stale output")

        logging.info("Move-quality feature dimension: %s", TOTAL_FEATURES)
    except Exception:
        opening_temp.unlink(missing_ok=True)
        quality_temp.unlink(missing_ok=True)
        raise
    finally:
        engine.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
