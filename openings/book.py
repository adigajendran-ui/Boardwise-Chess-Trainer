"""Small transparent opening reference book based on canonical move prefixes."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Opening:
    eco: str
    name: str
    moves: tuple[str, ...]


# UCI prefixes are intentionally readable and version-controlled. This is a compact
# reference catalogue, not a claim to be a complete ECO database.
OPENINGS = (
    Opening("C50", "Italian Game", ("e2e4", "e7e5", "g1f3", "b8c6", "f1c4")),
    Opening("C60", "Ruy Lopez", ("e2e4", "e7e5", "g1f3", "b8c6", "f1b5")),
    Opening("C45", "Scotch Game", ("e2e4", "e7e5", "g1f3", "b8c6", "d2d4")),
    Opening("C25", "Vienna Game", ("e2e4", "e7e5", "b1c3")),
    Opening("B20", "Sicilian Defense", ("e2e4", "c7c5")),
    Opening("C00", "French Defense", ("e2e4", "e7e6")),
    Opening("B10", "Caro-Kann Defense", ("e2e4", "c7c6")),
    Opening("D06", "Queen's Gambit", ("d2d4", "d7d5", "c2c4")),
    Opening("A46", "Queen's Pawn Game", ("d2d4", "g8f6")),
    Opening("E60", "King's Indian Defense", ("d2d4", "g8f6", "c2c4", "g7g6")),
    Opening("E20", "Nimzo-Indian Defense", ("d2d4", "g8f6", "c2c4", "e7e6", "b1c3", "f8b4")),
    Opening("A10", "English Opening", ("c2c4",)),
    Opening("A80", "Dutch Defense", ("d2d4", "f7f5")),
    Opening("A04", "Réti Opening", ("g1f3",)),
    Opening("B01", "Scandinavian Defense", ("e2e4", "d7d5")),
)


class OpeningBook:
    def identify(self, moves_uci: list[str]) -> dict[str, str] | None:
        matches = [entry for entry in OPENINGS if len(moves_uci) >= len(entry.moves) and tuple(moves_uci[:len(entry.moves)]) == entry.moves]
        if not matches:
            return None
        best = max(matches, key=lambda item: len(item.moves))
        return {"eco": best.eco, "name": best.name, "matched_plies": len(best.moves)}
