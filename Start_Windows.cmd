@echo off
cd /d "%~dp0"
if not exist ".venv312\Scripts\python.exe" py -3.12 -m venv .venv312
if not exist ".venv312\Scripts\python.exe" goto fail
".venv312\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
echo Open http://127.0.0.1:5000
".venv312\Scripts\python.exe" app.py
exit /b
:fail
echo Check that Python 3.12 and the Windows Python launcher are installed.
pause
