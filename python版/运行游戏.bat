@echo off
rem Launch the game with pythonw (no console window). ASCII only on purpose:
rem the game file has a Chinese name, so we glob "%~dp0*.py" instead of hardcoding it.
cd /d "%~dp0"
set "PY="
where pythonw >nul 2>nul && set "PY=pythonw"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
  echo Python not found. Please install Python 3.8 or newer.
  pause
  exit /b 1
)
for %%f in ("%~dp0*.py") do (
  start "" %PY% "%%~ff"
  goto :eof
)
echo No .py file found next to this .bat
pause
