# Test plan and release gate

## Automated tests

Run from the repository root after installing `requirements-dev.txt`:

```bash
python -m pytest -q
node --check static/app.js
python scripts/check_environment.py
```

The regression suite covers:

- Initial board and legal move generation through python-chess.
- Curated opening-prefix recognition.
- Position/move feature dimensions and invalid-move rejection.
- White and Black game initialization.
- Engine replies, complete-turn undo, invalid move rejection, and rollback after an engine failure.
- API health, static delivery, security headers, request validation, and clear unavailable-engine behavior.

Tests use a deterministic fake UCI adapter for game orchestration. The fake adapter makes tests repeatable and does not replace the real-engine integration checklist.

## Real Stockfish integration checklist

1. Install a current, platform-matched Stockfish executable.
2. Set `STOCKFISH_PATH` and run `python scripts/check_environment.py`.
3. Start the app and confirm `/api/health` returns `status: ok` and `engine_ready: true`.
4. Start a game as White; play a legal move and confirm Stockfish replies.
5. Start a game as Black; confirm Stockfish makes White's opening move before Black is prompted.
6. Undo a full turn as each color; confirm the board and notation restore correctly.
7. Test promotion, castling, en passant, checkmate, stalemate, and draw claims.
8. Complete a game and confirm exactly one uniquely named PGN appears in `data/games/`.
9. Restart the server and confirm completed PGNs remain available in the archive.
10. Check browser console, server logs, desktop layout, and a narrow 360–390px viewport.
11. If ML is enabled, verify manifests match the installed scikit-learn version and the metrics report uses game-grouped held-out data.

## Release criteria

A release should not be described as fully verified until the automated suite passes on the supported Python version, the real-engine checklist passes on the target OS, no severe browser console errors remain, and all claims in the README are backed by actual measurements. Keep screenshots and benchmark results from the tested release, not from mock data.
