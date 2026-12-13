@echo off
setlocal
set "python=%~dp0build\dev\Scripts\python.exe"
if not exist "%python%" set "python=%LOCALAPPDATA%\CodexAmber\build\tools\Scripts\python.exe"
if not exist "%python%" (
  echo Prepare the development environment described in docs\maintenance.md.
  exit /b 1
)
"%python%" -I "%~dp0scripts\settings.py" --preview
exit /b %errorlevel%
