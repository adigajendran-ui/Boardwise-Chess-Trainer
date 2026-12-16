@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Virtual environment not found. Run setup.bat first.
  exit /b 1
)
call .venv\Scripts\activate.bat
if exist .env (
  for /f "usebackq eol=# tokens=1,* delims==" %%A in (".env") do if not "%%A"=="" set "%%A=%%B"
)
python scripts\check_environment.py --allow-missing-engine
if errorlevel 1 exit /b 1
python app.py
endlocal
