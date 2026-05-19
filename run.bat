@echo off
title YouTube Downloader Setup and Runner
echo =======================================================
echo     YouTube Video and MP3 Downloader - Launcher
echo =======================================================

cd /d "%~dp0"

:: Check if virtual environment exists
if exist venv goto :check_dependencies

echo [INFO] Creating Python virtual environment (venv)...
python -m venv venv
if not exist venv goto :venv_error

:check_dependencies
echo [INFO] Checking and installing dependencies from requirements.txt...
venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto :install_error

venv\Scripts\pip.exe install -r requirements.txt
if errorlevel 1 goto :install_error

:: Run the application
echo [INFO] Launching the application...
venv\Scripts\python.exe app.py
if errorlevel 1 goto :app_error

echo [INFO] Done.
pause
exit /b 0

:venv_error
echo [ERROR] Failed to create virtual environment. Is Python installed and in PATH?
pause
exit /b 1

:install_error
echo [ERROR] Failed to install dependencies.
pause
exit /b 1

:app_error
echo [ERROR] Application crashed or exited with an error.
pause
exit /b 1
