@echo off
setlocal
cd /d "%~dp0"
python -m interviewer.webapp
if errorlevel 1 (
  echo.
  echo The Interview Room could not start. Read the error above, then press any key to close this window.
  pause >nul
)
endlocal

