"""Deterministic engine double used by fast regression tests."""
class FakeEngine:
    ready = True
    error = None

    def __init__(self, fail_on_play: bool = False):
        self.fail_on_play = fail_on_play
        self.calls = 0

    def play(self, board, *, time_limit=0.3):
        self.calls += 1
        if self.fail_on_play:
            raise RuntimeError("simulated engine failure")
        preferences = ("e2e4", "e7e5", "g1f3", "b8c6", "f1c4", "g8f6", "d2d3")
        for uci in preferences:
            import chess
            move = chess.Move.from_uci(uci)
            if move in board.legal_moves:
                return move
        return next(iter(board.legal_moves))

    def review_move(self, board, move, *, depth=14):
        return {"label": "Best", "centipawn_loss": 0, "best_move": board.uci(move), "depth": depth,
                "best_score_cp": 20, "played_score_cp": 20}

    def analyse(self, board, *, depth=14, multipv=1):
        return [{"score_cp": 18, "mate": None, "depth": depth, "best_move": "g1f3", "principal_variation": ["Nf3", "Nc6"]}]

    def close(self):
        pass
