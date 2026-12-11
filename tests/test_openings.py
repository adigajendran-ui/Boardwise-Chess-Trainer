from openings.book import OpeningBook


def test_italian_game_longest_prefix():
    result = OpeningBook().identify(["e2e4", "e7e5", "g1f3", "b8c6", "f1c4", "g8f6"])
    assert result == {"eco": "C50", "name": "Italian Game", "matched_plies": 5}


def test_sicilian_defense():
    result = OpeningBook().identify(["e2e4", "c7c5"])
    assert result["name"] == "Sicilian Defense"


def test_unknown_sequence_is_not_guessed():
    assert OpeningBook().identify(["a2a3", "h7h6"]) is None
