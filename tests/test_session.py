import pytest

chess = pytest.importorskip("chess")
from core.session import GameError, GameSession
from tests.fakes import FakeEngine


def test_white_game_commits_human_and_engine_moves():
    session = GameSession(FakeEngine(), "white")
    state = session.play("e2e4")
    assert state["turn"] == "white"
    assert [move["uci"] for move in state["moves"]] == ["e2e4", "e7e5"]
    assert state["last_review"]["label"] == "Best"
    assert state["can_undo"] is True


def test_black_game_receives_engine_opening_move():
    session = GameSession(FakeEngine(), "black")
    state = session.state()
    assert state["human_color"] == "black"
    assert state["turn"] == "black"
    assert state["moves"][0]["uci"] == "e2e4"
    state = session.play("c7c5")
    assert [move["uci"] for move in state["moves"]] == ["e2e4", "c7c5", "g1f3"]


def test_black_undo_keeps_engine_initial_move():
    session = GameSession(FakeEngine(), "black")
    session.play("c7c5")
    state = session.undo()
    assert [move["uci"] for move in state["moves"]] == ["e2e4"]
    assert state["turn"] == "black"


def test_white_undo_restores_initial_position():
    session = GameSession(FakeEngine(), "white")
    session.play("e2e4")
    state = session.undo()
    assert state["fen"] == chess.STARTING_FEN
    assert state["moves"] == []
    assert state["turn"] == "white"


def test_illegal_move_is_rejected_without_mutation():
    session = GameSession(FakeEngine(), "white")
    before = session.state()["fen"]
    with pytest.raises(GameError):
        session.play("e2e5")
    assert session.state()["fen"] == before
    assert session.state()["moves"] == []


def test_engine_reply_failure_rolls_back_entire_human_turn():
    engine = FakeEngine(fail_on_play=True)
    session = GameSession(engine, "white")
    before = session.state()["fen"]
    with pytest.raises(RuntimeError):
        session.play("e2e4")
    after = session.state()
    assert after["fen"] == before
    assert after["moves"] == []
    assert after["can_undo"] is False


def test_invalid_player_color_is_rejected():
    with pytest.raises(GameError):
        GameSession(FakeEngine(), "purple")


def test_undo_clears_draw_claim_without_reverting_last_turn():
    session = GameSession(FakeEngine(), "white")
    session.play("e2e4")
    session.claimed_draw = "Threefold repetition"
    moves_before = session.state()["moves"]
    state = session.undo()
    assert state["is_over"] is False
    assert state["moves"] == moves_before
    assert state["turn"] == "white"



def test_completed_game_pgn_includes_result_and_termination(tmp_path, monkeypatch):
    import core.session as session_module

    class FoolsMateEngine(FakeEngine):
        def __init__(self):
            super().__init__()
            self.script = iter(("f2f3", "g2g4"))

        def play(self, board, *, time_limit=0.3):
            move = chess.Move.from_uci(next(self.script))
            assert move in board.legal_moves
            return move

    monkeypatch.setattr(session_module, "GAMES_DIR", tmp_path)
    session = GameSession(FoolsMateEngine(), "black")
    session.play("e7e5")
    state = session.play("d8h4")
    assert state["is_over"] is True
    assert state["result"] == "0-1"
    assert session.saved_path is not None
    with open(session.saved_path, encoding="utf-8") as handle:
        game = chess.pgn.read_game(handle)
    assert game.headers["Result"] == "0-1"
    assert game.headers["Termination"] == "Checkmate"
