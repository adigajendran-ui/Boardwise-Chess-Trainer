# Validation report

**Package:** Boardwise — Chess Training Studio  
**Review date:** 2026-12-11  
**Environment:** Linux, CPython 3.13.5

This report separates checks executed in the build environment from target-machine integration checks that could not be performed here. It is not a claim of completed Windows/Stockfish end-to-end verification.

## Checks that passed

| Check | Result | Notes |
|---|---|---|
| Python syntax compilation | Pass | `compileall` completed for the application, services, scripts, and tests. |
| Browser JavaScript syntax | Pass | `node --check static/app.js`. |
| Shell script syntax | Pass | `bash -n setup.sh run.sh`. |
| Dependency-free regression tests | 14 passed | Configuration, degraded launch behavior, opening-prefix catalogue, recommendation safeguards, static asset integrity, safe DOM text rendering, board orientation, and responsive/reduced-motion rules. |
| Synthetic ML training smoke test | Pass | Opening and move-quality estimators trained on synthetic grouped matrices; held-out metrics, manifests, joblib serialization, and the expected output files were verified using scikit-learn 1.8.0. No synthetic data or generated models are included. |
| Source hygiene | Pass | No game archives, prebuilt models, Stockfish binary, or generated datasets are included. No unsafe HTML insertion APIs were found in the browser source. |
| Git ignore review | Pass | Personal PGNs, training PGNs, derived datasets, models, reports, local environment configuration, virtual environments, and engine binaries are excluded. |

The synthetic ML smoke test validates estimator fitting, grouped holdout logic, metrics generation, artifact serialization, and manifest output. It deliberately does **not** validate chess-position feature generation or PGN dataset construction because those require the `chess` dependency.

## Checks not completed in this environment

The test suite contains **36 test functions**. The command `python -m pytest -q` reported **14 passed, 4 skipped**. The four skipped modules contain **22 chess-dependent tests**:

| Check | Status | Reason |
|---|---|---|
| Chess-rule tests | Skipped | The pinned `chess==1.11.2` package was not installed in this sandbox. |
| Feature encoding tests | Skipped | Requires `python-chess`; the package index was unreachable from this environment. |
| Game-session tests | Skipped | Requires the chess rules/PGN library. Includes White/Black startup, engine rollback, undo, and completed-PGN result coverage. |
| FastAPI integration tests | Skipped | Imports the application and its chess dependency. |
| Environment readiness | Incomplete | `python scripts/check_environment.py` reported missing `chess` and Stockfish. FastAPI, Uvicorn, Pydantic, NumPy, pandas, scikit-learn, and joblib were available. |
| Real UCI handshake / engine gameplay | Not run | No Stockfish executable is installed in this Linux environment. |
| Browser interaction smoke test | Not run | Browser navigation/automation was blocked by the execution environment. JavaScript syntax and static checks passed, but those are not equivalent to browser interaction testing. |
| Windows VS Code launch | Not run | The package was assembled in Linux, not on the target Windows computer. |

## Required verification on the target computer

After installing Python 3.11–3.13 and a platform-matched Stockfish executable, configuring `STOCKFISH_PATH`, and running `setup.bat`, execute:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pytest -q
node --check static/app.js
python scripts/check_environment.py
```

Then follow every step in [TESTING.md](TESTING.md), including games as both colors, castling, en passant, promotion, checkmate, stalemate, draw claims, complete-turn undo, PGN export, and mobile-width browser checks.

Do not describe the application as fully end-to-end verified until the complete test suite passes on the target Python version, a real Stockfish session works, and the browser checklist passes on the target OS.
