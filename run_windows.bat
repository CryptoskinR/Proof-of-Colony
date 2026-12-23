@echo off
setlocal
cd /d "%~dp0"
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" || goto :err
if not exist .venv\Scripts\python.exe (
  python -m venv .venv || goto :err
)
.venv\Scripts\python.exe -m pip install --quiet -r requirements_v1_1.txt || goto :err
.venv\Scripts\python.exe run_all_v1_1.py %*
exit /b %errorlevel%
:err
echo Setup failed. Python 3.11 or newer is required.
exit /b 1
