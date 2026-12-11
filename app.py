"""Boardwise — local-first chess training and analysis application."""
from __future__ import annotations

import logging
import re
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

import chess
import chess.pgn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from config import GAMES_DIR, HOST, LOG_LEVEL, PORT, REPORTS_DIR, STATIC_DIR
from core.manager import SessionManager
from core.session import GameError
from engine.stockfish import EngineUnavailable, StockfishService
from ml.predictor import ModelRegistry
from ml.recommender import recommend_openings

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
log = logging.getLogger("boardwise")
engine = StockfishService()
models = ModelRegistry()
manager = SessionManager(engine, models)


@asynccontextmanager
async def lifespan(_: FastAPI):
    GAMES_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    engine.start()
    models.load()
    yield
    engine.close()


app = FastAPI(
    title="Boardwise Chess Trainer",
    summary="A local chess training studio powered by Stockfish.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url=None,
)


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if request.url.path == "/api/docs":
        # FastAPI's Swagger page uses the jsDelivr-hosted bundle and an inline bootstrap.
        # Keep this relaxed policy scoped to the documentation route only.
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; img-src 'self' data:; "
            "font-src 'self' https://cdn.jsdelivr.net; connect-src 'self'; object-src 'none'; "
            "base-uri 'self'; frame-ancestors 'none'; form-action 'self'"
        )
    else:
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
            "font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; "
            "frame-ancestors 'none'; form-action 'self'"
        )
    return response


class NewGameRequest(BaseModel):
    human_color: Literal["white", "black"] = "white"


class SessionRequest(BaseModel):
    session_id: str = Field(min_length=36, max_length=36)


class MoveRequest(SessionRequest):
    uci: str = Field(min_length=4, max_length=5, pattern=r"^[a-h][1-8][a-h][1-8][qrbn]?$")


@app.exception_handler(GameError)
async def game_error_handler(_: Request, exc: GameError):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.exception_handler(EngineUnavailable)
async def engine_error_handler(_: Request, exc: EngineUnavailable):
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "engine_ready": engine.ready,
        "engine_path": Path(engine.path).name if engine.path else None,
        "engine_error": engine.error,
        "version": app.version,
    }


@app.post("/api/new-game")
def new_game(payload: NewGameRequest):
    if not engine.ready:
        raise HTTPException(status_code=503, detail=engine.error or "Stockfish is unavailable.")
    try:
        session = manager.create(payload.human_color)
    except EngineUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return session.state()


@app.get("/api/state")
def get_state(session_id: str):
    try:
        return manager.get(session_id).state()
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/move")
def play_move(payload: MoveRequest):
    try:
        session = manager.get(payload.session_id)
        return session.play(payload.uci)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/undo")
def undo(payload: SessionRequest):
    try:
        return manager.get(payload.session_id).undo()
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/claim-draw")
def claim_draw(payload: SessionRequest):
    try:
        return manager.get(payload.session_id).claim_draw()
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/analyze")
def analyze(payload: SessionRequest):
    try:
        session = manager.get(payload.session_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    try:
        # Keep the session stable for the entire analysis request so a concurrent move
        # cannot make the returned principal variations refer to a stale board.
        with session.lock:
            board = session.board.copy(stack=False)
            lines = engine.analyse(board, depth=18, multipv=3)
        return {"lines": lines}
    except EngineUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/games")
def list_games(limit: int = 20):
    """Return safe metadata for locally completed games; never expose filesystem paths."""
    GAMES_DIR.mkdir(parents=True, exist_ok=True)
    items = []
    for path in sorted(GAMES_DIR.glob("game_*.pgn"), key=lambda p: p.stat().st_mtime, reverse=True)[:max(1, min(limit, 50))]:
        try:
            with path.open("r", encoding="utf-8") as handle:
                game = chess.pgn.read_game(handle)
            if game is None:
                continue
            items.append({
                "id": path.stem,
                "date": game.headers.get("Date", "Unknown"),
                "white": game.headers.get("White", "Unknown"),
                "black": game.headers.get("Black", "Unknown"),
                "result": game.headers.get("Result", "*"),
                "opening": game.headers.get("Opening", ""),
                "eco": game.headers.get("ECO", ""),
                "plies": sum(1 for _ in game.mainline_moves()),
            })
        except (OSError, UnicodeError, ValueError):
            log.warning("Skipping unreadable PGN file: %s", path.name)
    return {"games": items}


@app.get("/api/games/{game_id}")
def download_game(game_id: str):
    if not re.fullmatch(r"game_[0-9a-f]{32}", game_id):
        raise HTTPException(status_code=400, detail="Invalid game identifier.")
    target = (GAMES_DIR / f"{game_id}.pgn").resolve()
    if target.parent != GAMES_DIR.resolve() or not target.is_file():
        raise HTTPException(status_code=404, detail="Game not found.")
    return FileResponse(target, media_type="application/x-chess-pgn", filename=f"{game_id}.pgn")


@app.get("/api/recommendations")
def recommendations():
    games = []
    GAMES_DIR.mkdir(parents=True, exist_ok=True)
    for path in GAMES_DIR.glob("game_*.pgn"):
        try:
            with path.open("r", encoding="utf-8") as handle:
                game = chess.pgn.read_game(handle)
            if not game or game.headers.get("Result") not in {"1-0", "0-1", "1/2-1/2"}:
                continue
            human_white = game.headers.get("White") == "Player"
            human_score = (1.0 if game.headers["Result"] == "1-0" else 0.0 if game.headers["Result"] == "0-1" else 0.5)
            if not human_white:
                human_score = 1.0 - human_score
            opening = game.headers.get("Opening")
            if opening:
                games.append({"opening": opening, "color": "white" if human_white else "black", "score": human_score})
        except (OSError, UnicodeError, ValueError):
            log.warning("Skipping unreadable PGN file: %s", path.name)
    result = recommend_openings(games)
    result["completed_games"] = len(games)
    return result


@app.get("/api/openings")
def openings():
    from openings.book import OPENINGS
    return {"openings": [{"eco": item.eco, "name": item.name, "plies": len(item.moves)} for item in OPENINGS]}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=HOST, port=PORT, reload=False, log_level=LOG_LEVEL.lower())
