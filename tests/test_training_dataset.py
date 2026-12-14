import pytest

chess = pytest.importorskip("chess")
import chess.pgn

from scripts.build_datasets import game_group_id


def test_game_group_id_ignores_pgn_metadata():
    first = chess.pgn.Game()
    first.headers["Event"] = "Club event"
    first.headers["White"] = "Player A"
    first.add_main_variation(chess.Move.from_uci("e2e4"))

    duplicate = chess.pgn.Game()
    duplicate.headers["Event"] = "Imported archive"
    duplicate.headers["White"] = "Unknown"
    duplicate.add_main_variation(chess.Move.from_uci("e2e4"))

    assert game_group_id(first) == game_group_id(duplicate)
