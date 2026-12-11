@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Python Launcher not found. Install Python 3.11 or newer from https://www.python.org/downloads/windows/
  exit /b 1
)
py -3.12 --version >nul 2>nul
if not errorlevel 1 (set PYTHON=py -3.12) else (
  py -3.11 --version >nul 2>nul
  if not errorlevel 1 (set PYTHON=py -3.11) else (
    py -3.13 --version >nul 2>nul
    if not errorlevel 1 (set PYTHON=py -3.13) else (
      echo Python 3.11, 3.12 or 3.13 is required. Install one supported version and run setup.bat again.
      exit /b 1
    )
  )
)
if not exist .venv (
  %PYTHON% -m venv .venv
  if errorlevel 1 exit /b 1
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
if errorlevel 1 exit /b 1
python -m pip install -r requirements-dev.txt
if errorlevel 1 exit /b 1
if not exist data\games mkdir data\games
if not exist data\training_pgn mkdir data\training_pgn
if not exist data\reports mkdir data\reports
if not exist .env copy .env.example .env >nul
echo.
echo Setup complete. Install Stockfish separately, configure STOCKFISH_PATH, then run run.bat.
endlocal
