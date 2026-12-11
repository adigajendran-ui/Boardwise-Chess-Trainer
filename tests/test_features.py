import pytest

chess = pytest.importorskip("chess")
from ml.features import MOVE_FEATURES, POSITION_FEATURES, TOTAL_FEATURES, move_vector, position_features


def test_feature_dimensions_are_versioned_and_stable():
    board = chess.Board()
    move = chess.Move.from_uci("e2e4")
    assert len(position_features(board)) == POSITION_FEATURES == 783
    assert len(move_vector(board, move)) == TOTAL_FEATURES == 926
    assert len(position_features(board)) + MOVE_FEATURES == TOTAL_FEATURES


def test_illegal_move_cannot_be_featurized():
    board = chess.Board()
    with pytest.raises(ValueError):
        move_vector(board, chess.Move.from_uci("e2e5"))
