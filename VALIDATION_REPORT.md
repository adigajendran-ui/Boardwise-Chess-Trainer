# Validation report

**Project:** Boardwise — Chess Training Studio  
**Report updated:** December 15, 2026  
**Source of current automated results:** GitHub Actions, run [#7](https://github.com/adigajendran-ui/Boardwise-Chess-Trainer/actions/runs/49213680730)  
**Verified commit:** `911edfc3f7dbdf93d7635a7df92a76a21fb54e80`  
**CI environment:** GitHub-hosted Linux runners, Python 3.11–3.13, Node.js 22

This report supersedes the earlier December 11 package-preparation results. The earlier local environment did not have the pinned `chess` dependency installed, which caused chess-dependent test modules to be skipped. The current GitHub Actions workflow installs the declared development requirements and executes those tests.

## Current automated checks

| Check | Result | Notes |
|---|---|---|
| Python 3.11 regression suite | **Pass — 37 passed** | GitHub Actions matrix job |
| Python 3.12 regression suite | **Pass — 37 passed** | GitHub Actions matrix job |
| Python 3.13 regression suite | **Pass — 37 passed** | GitHub Actions matrix job |
| Browser JavaScript syntax | **Pass** | `node --check static/app.js` under Node.js 22 |
| GitHub Actions workflow | **Pass** | All three Python matrix jobs completed successfully |

The 37 tests cover the chess rules and special moves, feature dimensions and illegal-move handling, White/Black game initialization, complete-turn undo, rollback after simulated engine failure, PGN persistence, API validation and security headers, missing-engine behavior, curated opening recognition, recommendation safeguards, frontend asset integrity, and duplicate-game grouping for training data.

The session tests use a deterministic fake UCI engine so the regression suite is repeatable. Passing these tests validates application behavior against the fake; it does not prove that a real Stockfish executable starts or plays correctly on a target computer.

## Additional checks recorded during package preparation

The earlier package-preparation run also completed Python syntax compilation, browser JavaScript syntax validation, shell syntax checks, Git-ignore/source-hygiene review, and a synthetic model-training smoke test. The synthetic model test exercised grouped holdout splitting, metrics/manifests, and model serialization using synthetic feature matrices. It was not a PGN-to-dataset test and did not demonstrate model quality on real chess games.

## Checks still required on the target computer

The following checks were not performed by the current GitHub Actions workflow and remain outstanding:

| Check | Status | Required verification |
|---|---|---|
| Real Stockfish UCI handshake | Not verified in CI | Install Stockfish for the target OS, configure `STOCKFISH_PATH`, and run `python scripts/check_environment.py`. |
| Real engine gameplay and analysis | Not verified in CI | Start games as White and Black; verify engine replies, analysis, and move review with the installed engine. |
| Windows VS Code setup and launch | Not verified in CI | Run `setup.bat` and `run.bat` on the target Windows computer. |
| Browser interaction and responsive layout | Not verified in CI | Exercise board moves, promotion, undo, draw claims, archive downloads, theme controls, and 360–390px viewport behavior in a real browser. |
| PGN dataset creation with personal data | Not verified in CI | Use PGNs you own or are authorized to process, with a configured Stockfish executable. |
| Optional trained-model inference | Not verified in CI | Train from entitled PGNs, check the generated manifest, and enable only locally trained or trusted artifacts. |

## Target-computer verification commands

After installing Python 3.11–3.13, installing Stockfish separately, and configuring `STOCKFISH_PATH`, run from the repository root:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pytest -q
node --check static/app.js
python scripts/check_environment.py
```

Then follow the complete real-engine checklist in [TESTING.md](TESTING.md). In particular, verify both player colors, legal moves and special moves, complete-turn undo, completed-game PGN persistence, draw claims, browser console output, and a narrow viewport.

## Release statement

The current automated regression suite and JavaScript syntax check pass on the GitHub Actions matrix. Boardwise should still be described as a **development release** until the real-Stockfish and target-browser checks above have been completed on the intended computer. No application screenshots, pretrained model artifacts, sample PGNs, or Stockfish executable are bundled in the repository.
