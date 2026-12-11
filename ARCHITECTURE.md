# Architecture and engineering decisions

## Runtime boundaries

- **Browser:** renders the board and panels. It may select and submit a UCI move, but it never decides whether a move is legal.
- **FastAPI:** validates request shape, routes operations to a session, returns structured state, and applies browser security headers.
- **Session manager:** maintains a bounded registry of independent game sessions in the local process.
- **GameSession:** owns a python-chess board, move history, review results, undo snapshots, opening recognition, and PGN persistence.
- **StockfishService:** owns one UCI process. A re-entrant lock serializes access because the process is shared by all sessions.
- **ML registry:** loads optional, trusted, schema-versioned models only when explicitly enabled.

## Transactional human turn

A human move is validated before state mutation. A pre-turn snapshot is created. Engine review is performed, the human move is pushed, and the engine is asked for a reply. Only after the complete turn succeeds is the snapshot added to the undo stack. If the engine reply fails, board, notation, review state, and last evaluation are restored to the pre-turn snapshot.

## Color handling

The session stores the human color as a chess boolean. If the human chooses Black, the engine plays from the initial position during session construction. That first White move remains in the board's move stack and is the undo floor; undo returns to the position after that opening engine move.

## Chess rules

`python-chess` is authoritative for move legality, SAN/UCI, check, mate, stalemate, castling, en passant, promotions, draw claims, outcomes, FEN and PGN. The frontend's legal move list is a convenience for highlighting and interaction only.

## Evaluation

Stockfish scores a position from a side's point of view. The adapter explicitly normalizes position evaluations to White's perspective for a stable UI convention. Move-review comparisons are normalized to the human mover's perspective. Centipawn-loss labels are transparent thresholds; they are not estimated win probabilities.

## PGN persistence

Only completed or claimed-draw games are persisted. Files use a server-generated UUID name, are written to a temporary file, and are atomically renamed. No user-supplied path enters a file operation. Undoing a just-completed game removes its superseded local PGN.

## ML trust boundary

The opening classifier and move-quality classifier are optional. No serialized model is included. Model loading requires an explicit environment opt-in, an allowlisted model name, matching feature schema, and exact scikit-learn version. Joblib loading remains unsafe for untrusted artifacts because deserialization is pickle-based.

## Local-first security

The server binds to localhost by default, does not enable permissive CORS, escapes dynamic UI data with DOM `textContent`, and adds restrictive browser security headers. It has no authentication or multi-user tenancy; changing the bind address requires a separate security review.


## Dependency compatibility

The chess-rules dependency is pinned to `chess==1.11.2` (the python-chess library API) and imported as `chess`. This deliberately holds a known API version rather than accepting an unreviewed major-version change. Upgrade only after running the complete rules, UCI, PGN, and application test suites against the new version. Runtime dependencies are pinned in `requirements.txt`; test-only dependencies are pinned separately in `requirements-dev.txt`.
