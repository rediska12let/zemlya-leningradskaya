@echo off
cd /d "%~dp0"
set PY=python
where py >nul 2>&1 && set PY=py -3
if not exist ".venv\Scripts\python.exe" %PY% -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto end
.venv\Scripts\python.exe phone.py
:end
pause
