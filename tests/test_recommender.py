from ml.recommender import recommend_openings


def test_recommender_requires_minimum_history():
    games = [{"opening": "Italian Game", "score": 1.0, "color": "white"} for _ in range(29)]
    result = recommend_openings(games)
    assert result["personalized"] is False
    assert result["recommendations"] == []


def test_recommender_requires_color_outcome_and_opening_diversity():
    games = []
    for opening in ("Italian Game", "Sicilian Defense", "French Defense"):
        for index in range(10):
            games.append({"opening": opening, "score": 1.0 if index % 2 else 0.0, "color": "white" if index % 3 else "black"})
    result = recommend_openings(games)
    assert result["personalized"] is True
    assert len(result["recommendations"]) == 3
    assert result["recommendations"][0]["score_rate"] <= result["recommendations"][-1]["score_rate"]


def test_recommender_ignores_unfinished_and_unlabelled_games():
    games = [{"opening": "Italian Game", "score": None, "color": "white"}] * 40
    result = recommend_openings(games)
    assert result["personalized"] is False
