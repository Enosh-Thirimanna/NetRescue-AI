@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto deps
py -3.15 -m venv .venv || goto fail
:deps
".venv\Scripts\python.exe" -c "import PySide6.QtWidgets" 2>nul && goto run
".venv\Scripts\python.exe" -m pip install --only-binary=:all: -r requirements.txt || goto fail
:run
".venv\Scripts\python.exe" app.py || goto fail
exit /b 0
:fail
echo Setup or launch failed. Keep the error above for troubleshooting.
pause
exit /b 1
