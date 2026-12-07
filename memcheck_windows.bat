@echo off
REM Memory check on the real machine (about 1-2 minutes). Output: qa_output\memcheck.txt  (send it back)
cd /d "%~dp0"
if not exist requirements.txt (
  echo This file must sit in the project folder, next to requirements.txt and the aegis_desktop folder.
  pause
  exit /b 1
)
if not exist .venv\Scripts\python.exe ( python -m venv .venv )
call .venv\Scripts\activate.bat
python -m pip install -q -r requirements.txt
if not exist qa_output mkdir qa_output
python tools\memcheck.py 300
echo.
echo Done. Send qa_output\memcheck.txt back.
pause
