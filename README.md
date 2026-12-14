# Boardwise — Chess Training Studio

[![CI](https://github.com/adigajendran-ui/Boardwise-Chess-Trainer/actions/workflows/ci.yml/badge.svg)](https://github.com/adigajendran-ui/Boardwise-Chess-Trainer/actions/workflows/ci.yml)

Boardwise is a local-first chess training application for playing against Stockfish, exploring openings, reviewing move quality, and building a private game archive. It combines a Python/FastAPI service, the `python-chess` rules and PGN library, a UCI engine adapter, and a responsive browser interface. The library is installed from the pinned `chess` distribution (`chess==1.11.2`) and imported as `chess`.

Use [docs/SCREENSHOTS.md](docs/SCREENSHOTS.md) as a checklist when capturing screenshots after a verified local run. The repository does not currently include application screenshots.

> **Status:** Development release. The application has automated regression tests and a reproducible setup. Before relying on a particular computer or publishing a release, run the full test suite and the real-Stockfish checklist in [TESTING.md](TESTING.md). Engine-strength and machine-learning claims are intentionally not presented as benchmark results unless measured on the target environment.

## Highlights

- **Play against Stockfish:** choose White or Black, with the engine making the opening move when you choose Black.
- **Rules-first gameplay:** server-side legal-move validation through `python-chess`, with castling, en passant, promotion, checkmate, stalemate, and automatic draw handling.
- **Move review:** compare a played move against Stockfish's preferred move and calculate centipawn loss from the mover's perspective.
- **Position analysis:** request up to three principal variations and inspect a White-perspective evaluation.
- **Opening explorer:** recognize a curated set of common opening families using the longest matching UCI move prefix and ECO labels.
- **Personal archive:** completed games are written as PGN files to the local data directory.
- **Study focus:** transparent opening-performance suggestions are only unlocked after the archive has enough diverse completed games.
- **Optional ML:** train an opening-family classifier and a move-quality classifier on PGNs you are entitled to use. Models are off by default and must be explicitly enabled.
- **Responsive interface:** accessible click-to-move and drag-and-drop board controls, promotion chooser, board flip, undo, dark/light theme, and mobile layout.
- **Local by default:** the server binds to `127.0.0.1`, and the application does not include accounts, analytics, or cloud game uploads.

## Requirements

- Python **3.11–3.13** (Python 3.12 is the default choice in the Windows setup script).
- A Stockfish executable installed separately for your operating system.
- Windows 10/11, macOS, or Linux.
- VS Code is recommended but not required.

Stockfish is not bundled with this repository. Download a platform-appropriate build from the [official Stockfish site](https://stockfishchess.org/download/). Stockfish is distributed under GPL-3.0; review [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) before redistributing it. The pinned `chess` package provides the `python-chess` API used for rules, PGN, and UCI communication. `requirements.txt` contains runtime packages; the VS Code setup scripts install `requirements-dev.txt`, which adds the test client and pytest.

## License

Boardwise source code is distributed under **GNU GPL version 3 only (GPL-3.0-only)**. The `chess==1.11.2` dependency is licensed GPL-3.0-or-later, which permits use under GPL version 3; GPLv3 is the license selected for this combined application. Stockfish is a separate, user-installed GPL-3.0 program and is not included in the package. See [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Quick start — Windows / VS Code

1. Install Python 3.11, 3.12, or 3.13 and install Stockfish.
2. Open the extracted repository folder (the folder containing `README.md` and `app.py`) in VS Code.
3. Open the integrated terminal and run:

   ```powershell
   .\setup.bat
   ```

4. Configure your Stockfish executable in `.env`. For example:

   ```dotenv
   STOCKFISH_PATH=C:\Tools\Stockfish\stockfish.exe
   HOST=127.0.0.1
   PORT=8000
   ```

   The setup script creates `.env` from `.env.example`. Use the actual path on your computer.

5. Start the app:

   ```powershell
   .\run.bat
   ```

6. Open [http://127.0.0.1:8000](http://127.0.0.1:8000). API documentation is at [http://127.0.0.1:8000/api/docs](http://127.0.0.1:8000/api/docs).

### Manual Windows setup

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
# For a direct Python launch, set the path in this terminal:
$env:STOCKFISH_PATH = "C:\Tools\Stockfish\stockfish.exe"
python scripts/check_environment.py
python app.py
```

### macOS / Linux

```bash
./setup.sh
# Edit STOCKFISH_PATH in .env if Stockfish is not already on PATH.
./run.sh
```

Or use a system-installed engine on PATH (for example, `brew install stockfish` on macOS or your distribution's package manager on Linux).

## Configuration

All settings are read from environment variables. The launch scripts load `.env`; running `python app.py` directly uses the environment already present in your terminal.

| Variable | Default | Description |
|---|---:|---|
| `STOCKFISH_PATH` | Auto-detect | Full path or command name of Stockfish |
| `HOST` | `127.0.0.1` | Bind address; keep localhost unless deployment security is added |
| `PORT` | `8000` | HTTP port |
| `LOG_LEVEL` | `INFO` | Python logging level |
| `ENGINE_DEPTH` | `14` | Analysis depth, bounded between 8 and 30 |
| `ENGINE_MOVE_TIME` | `0.35` | Engine reply time in seconds, bounded between 0.05 and 10 |
| `ENGINE_THREADS` | `2` | Stockfish threads |
| `ENGINE_HASH_MB` | `256` | Stockfish transposition-table memory |
| `MAX_SESSIONS` | `12` | Maximum in-memory game sessions |
| `CHESS_ENABLE_MODELS` | `0` | Set to `1` only to load locally trained, trusted model artifacts |

The application can serve its health page when Stockfish is missing, but starting a game and requesting engine analysis will return a clear `503` response until a working engine is configured.

## How it works

```text
Browser (HTML / CSS / JavaScript)
             │ JSON over same-origin HTTP
             ▼
       FastAPI application
             │
      bounded session manager
             │
             ▼
       GameSession per game
          │          │
          │          └── OpeningBook (curated UCI prefixes)
          │
          ├── python-chess (legal moves, FEN, PGN, outcomes)
          │
          └── StockfishService (serialized UCI process access)
                         │
                         ▼
                   Stockfish engine

User-supplied PGNs ──► dataset builder ──► grouped model training
                                            │
                                            ▼
                                     local model artifacts
```

### Game lifecycle

1. The application starts a single Stockfish UCI process. Missing or incompatible engines are reported through `/api/health` rather than crashing the web server.
2. A new session creates a standard chess board. If the user chooses Black, Stockfish immediately makes White's first move.
3. A submitted UCI move is parsed and checked against `board.legal_moves` on the server.
4. The move is reviewed against Stockfish's best continuation. Centipawn loss is measured from the human mover's perspective; the coarse label is a thresholded description, not a probability of losing.
5. The human move is staged, Stockfish replies, and the session commits the complete turn. If the engine reply fails, the board and move history roll back to the pre-turn snapshot.
6. Undo restores the full board stack, history, review state, and turn, including the engine's initial move when the human plays Black.
7. Completed games are exported to PGN under `data/games/`.

### API overview

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/api/health` | App and engine readiness |
| `GET` | `/api/state?session_id=...` | Current session state |
| `POST` | `/api/new-game` | Create a game (`human_color`: `white` or `black`) |
| `POST` | `/api/move` | Submit a UCI move (`session_id`, `uci`) |
| `POST` | `/api/undo` | Undo the last complete human turn |
| `POST` | `/api/claim-draw` | Claim a valid threefold/fifty-move draw |
| `POST` | `/api/analyze` | Request up to three principal variations |
| `GET` | `/api/games` | List locally completed game metadata |
| `GET` | `/api/recommendations` | Conservative personal opening study suggestions |
| `GET` | `/api/openings` | List the curated opening reference set |

### Evaluation semantics

- Position evaluation is reported from White's perspective. Positive centipawns favor White; negative values favor Black. Mate scores are displayed separately.
- Move loss compares the engine's best line from the original position with the resulting played position, both scored from the mover's perspective.
- Labels use transparent centipawn thresholds: Best (0–20), Good (21–60), Inaccuracy (61–120), Mistake (121–250), Blunder (above 250). They are coarse heuristics, not calibrated probabilities.
- Evaluation depends on engine version, depth, hash, and time limit. Do not compare values from different configurations as though they were controlled benchmarks.

## Machine-learning workflow

ML inference is an optional enhancement. Stockfish remains the source of truth for legal moves and engine-based move evaluation. No pretrained model or fabricated training set is committed.

### 1. Prepare entitled PGN data

Place PGN files that you own or are authorized to use in:

```text
data/training_pgn/
```

Do not commit private games or datasets unless you intend to publish them. The folder is ignored by Git by default.

### 2. Build datasets

With Stockfish configured:

```bash
python scripts/build_datasets.py
```

The dataset builder:

- Parses PGN games and uses a stable per-game group identifier.
- Extracts position features for opening-family labels.
- Evaluates every sampled ply, from both White and Black, against Stockfish for move-quality labels.
- Caps move-quality samples to limit unexpected engine workloads.
- Writes generated CSV files under `data/processed/`.

Opening labels are taken from PGN headers when available, with a curated move-prefix fallback. Only games with an identifiable opening label contribute to the opening dataset.

### 3. Train and evaluate

```bash
python scripts/train_models.py
```

The training script uses `GroupShuffleSplit` so positions from the same game stay together. It stops rather than silently training an under-specified dataset. Reports include accuracy, per-class precision/recall/F1, confusion matrices, and train/test game counts. Model and manifest files are written under `data/models/`; aggregate metrics are saved under `data/reports/`.

### 4. Enable trusted local artifacts

Set `CHESS_ENABLE_MODELS=1` in `.env` and restart the app. The application checks model schema and exact scikit-learn version before inference. **Joblib is pickle-based: deserializing an untrusted model can execute code.** Only enable artifacts trained locally or obtained from a source you trust. Metadata checks are not a sandbox.

### Feature schema

- Position vector: 783 features (12 × 64 piece-square planes, side to move, castling rights, en-passant file, normalized move counters).
- Move vector: 143 features (from/to squares, moving piece, capture, promotion, check, castling, en passant).
- Move-quality vector: 926 features (position plus move).

Schema changes require a feature schema version increment and retraining.

## Local data and privacy

- Completed PGNs are saved only under `data/games/`.
- Training PGNs, model artifacts, derived CSVs, and reports are local by default and Git-ignored.
- In-memory sessions are limited and are lost when the process stops; completed PGNs remain on disk.
- There are no user accounts, external telemetry, cloud synchronization, or online services in the application.
- The default bind address is localhost. Do not change it to a public/network interface without authentication, rate limiting, CSRF review, and deployment hardening.

## Testing

Run the automated suite:

```bash
python -m pytest -q
node --check static/app.js
python scripts/check_environment.py
```

See [TESTING.md](TESTING.md) for coverage, the real-engine checklist, and release criteria. See [VALIDATION_REPORT.md](VALIDATION_REPORT.md) for the checks run while preparing this package and the environment-dependent tests that remain.

## Project layout

```text
boardwise/
├── app.py                       # FastAPI routes, lifecycle, security headers
├── config.py                    # Environment-driven configuration
├── core/
│   ├── manager.py               # Bounded per-game session registry
│   └── session.py               # Transactional game orchestration and PGN persistence
├── engine/stockfish.py          # Thread-safe UCI process adapter
├── openings/book.py             # Curated opening recognition
├── ml/
│   ├── features.py              # Versioned position/move feature encoding
│   ├── models.py                # Trusted-artifact loading and schema checks
│   ├── predictor.py             # Optional model inference facade
│   └── recommender.py           # Conservative personal study recommendations
├── scripts/
│   ├── check_environment.py     # Python/dependency/engine check
│   ├── build_datasets.py        # PGN dataset construction
│   └── train_models.py          # Grouped model training and reports
├── static/                      # Accessible browser UI
├── data/                        # Local PGNs and generated model data
├── tests/                       # Unit and API regression tests
├── docs/                        # Screenshot and portfolio-capture guidance
├── .github/workflows/           # CI across supported Python versions
├── .vscode/                     # VS Code launch and test settings
├── setup.bat / setup.sh         # Environment setup
├── run.bat / run.sh             # Application launch
├── requirements.txt            # Runtime dependency pins
├── requirements-dev.txt        # Test/development dependency pins
├── TESTING.md
├── SECURITY.md
└── THIRD_PARTY_NOTICES.md
```

## License

Boardwise source code is distributed under **GNU GPL version 3 only (GPL-3.0-only)**. See [LICENSE](LICENSE). The project uses `python-chess`, which is licensed GPL-3.0-or-later; GPLv3 is one of the versions it permits. Stockfish is an independent executable and is not included; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
