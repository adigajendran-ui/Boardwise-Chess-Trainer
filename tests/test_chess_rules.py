import pytest

chess = pytest.importorskip("chess")


def test_standard_start_position_has_twenty_legal_moves():
    board = chess.Board()
    assert len(list(board.legal_moves)) == 20
    assert board.is_valid()


def test_castling_moves_and_rook_relocation_are_legal():
    board = chess.Board("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
    kingside = chess.Move.from_uci("e1g1")
    queenside = chess.Move.from_uci("e1c1")
    assert kingside in board.legal_moves
    assert queenside in board.legal_moves
    board.push(kingside)
    assert board.piece_at(chess.F1).piece_type == chess.ROOK
    assert board.piece_at(chess.G1).piece_type == chess.KING


def test_en_passant_capture_is_recognized():
    board = chess.Board()
    for uci in ("e2e4", "a7a6", "e4e5", "d7d5"):
        board.push_uci(uci)
    capture = chess.Move.from_uci("e5d6")
    assert board.is_en_passant(capture)
    assert capture in board.legal_moves
    board.push(capture)
    assert board.piece_at(chess.D5) is None
    assert board.piece_at(chess.D6).piece_type == chess.PAWN


def test_promotion_to_each_piece_is_supported():
    board = chess.Board("7k/P7/8/8/8/8/8/7K w - - 0 1")
    for suffix, piece_type in (("q", chess.QUEEN), ("r", chess.ROOK), ("b", chess.BISHOP), ("n", chess.KNIGHT)):
        move = chess.Move.from_uci(f"a7a8{suffix}")
        assert move in board.legal_moves
        copy = board.copy()
        copy.push(move)
        assert copy.piece_at(chess.A8).piece_type == piece_type


def test_scholars_mate_is_checkmate():
    board = chess.Board()
    for san in ("e4", "e5", "Qh5", "Nc6", "Bc4", "Nf6", "Qxf7#"):
        board.push_san(san)
    assert board.is_checkmate()
    assert board.result() == "1-0"


def test_known_stalemate_position_is_drawn():
    board = chess.Board("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1")
    assert board.is_stalemate()
    assert board.outcome().result() == "1/2-1/2"
