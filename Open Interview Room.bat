@echo off
setlocal
title Probe AI Interview Workspace - Local Server
cd /d "%~dp0"
echo Starting the Probe AI Interview Workspace...
echo Keep this window open while you use the app.
echo.
where git >nul 2>&1
if errorlevel 1 goto missinggit
where python >nul 2>&1
if not errorlevel 1 goto usepython
where py >nul 2>&1
if not errorlevel 1 goto usepy
goto missingpython

:usepython
python -m interviewer.webapp
if errorlevel 1 goto failed
goto finished

:usepy
py -3 -m interviewer.webapp
if errorlevel 1 goto failed
goto finished

:missinggit
echo Git was not found on PATH. Install Git for Windows, then reopen this launcher.
goto failed

:missingpython
echo Python 3 was not found. Install Python 3.9 or newer, then reopen this launcher.
goto failed

:failed
echo.
pause

:finished
endlocal

