"""Conservative opening study suggestions from a player's own completed games."""
from __future__ import annotations

from collections import defaultdict
from typing import Any


def recommend_openings(games: list[dict[str, Any]]) -> dict[str, Any]:
    """Return empirical suggestions only when the game sample is sufficiently diverse."""
    completed = [game for game in games if game.get("opening") and game.get("score") in (0.0, 0.5, 1.0)]
    if len(completed) < 30:
        return {"personalized": False, "message": "Play at least 30 completed games to unlock personal opening insights.", "recommendations": []}
    colors = {game.get("color") for game in completed}
    outcomes = {game.get("score") for game in completed}
    families = {game.get("opening") for game in completed}
    if len(colors) < 2 or len(outcomes) < 2 or len(families) < 3:
        return {"personalized": False, "message": "More variety across colors, results, and opening families is needed.", "recommendations": []}
    buckets: dict[str, list[float]] = defaultdict(list)
    for game in completed:
        buckets[game["opening"]].append(float(game["score"]))
    results = []
    for name, scores in buckets.items():
        if len(scores) < 3:
            continue
        average = sum(scores) / len(scores)
        results.append({"opening": name, "games": len(scores), "score_rate": round(average * 100, 1),
                        "study_priority": round(100 - average * 100, 1)})
    results.sort(key=lambda item: (item["score_rate"], -item["games"]))
    return {"personalized": bool(results), "message": "Based on completed games saved on this device.", "recommendations": results[:5]}
