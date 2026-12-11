"""Deterministic, versioned numerical encoding for chess positions and moves."""
from __future__ import annotations

import chess

FEATURE_SCHEMA_VERSION = 1
POSITION_FEATURES = 783
MOVE_FEATURES = 143
TOTAL_FEATURES = POSITION_FEATURES + MOVE_FEATURES


def position_features(board: chess.Board) -> list[float]:
    """Encode piece placement, turn, castling, en-passant file and move counters."""
    values = [0.0] * (12 * 64)
    piece_order = (chess.PAWN, chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN, chess.KING)
    for color_index, color in enumerate((chess.WHITE, chess.BLACK)):
        for piece_index, piece_type in enumerate(piece_order):
            plane = (color_index * 6 + piece_index) * 64
            for square in board.pieces(piece_type, color):
                values[plane + square] = 1.0
    values.append(1.0 if board.turn == chess.WHITE else 0.0)
    for right in (chess.BB_H1, chess.BB_A1, chess.BB_H8, chess.BB_A8):
        values.append(1.0 if board.castling_rights & right else 0.0)
    ep_file = chess.square_file(board.ep_square) if board.ep_square is not None else None
    values.extend(1.0 if ep_file == file_index else 0.0 for file_index in range(8))
    values.append(min(board.halfmove_clock, 100) / 100.0)
    values.append(min(board.fullmove_number, 200) / 200.0)
    assert len(values) == POSITION_FEATURES
    return values


def move_features(board: chess.Board, move: chess.Move) -> list[float]:
    if move not in board.legal_moves:
        raise ValueError("Cannot featurize an illegal move.")
    values = [0.0] * 64
    values[move.from_square] = 1.0
    to_values = [0.0] * 64
    to_values[move.to_square] = 1.0
    values.extend(to_values)
    piece = board.piece_at(move.from_square)
    piece_type = piece.piece_type if piece else 0
    values.extend(1.0 if piece_type == p else 0.0 for p in range(1, 7))
    values.append(1.0 if board.is_capture(move) else 0.0)
    values.extend(1.0 if move.promotion == p else 0.0 for p in (chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT, 0))
    values.append(1.0 if board.gives_check(move) else 0.0)
    values.append(1.0 if board.is_castling(move) else 0.0)
    values.append(1.0 if board.is_en_passant(move) else 0.0)
    assert len(values) == MOVE_FEATURES
    return values


def move_vector(board: chess.Board, move: chess.Move) -> list[float]:
    return position_features(board) + move_features(board, move)
