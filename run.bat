@echo off
cd /d "%~dp0"
set PYTHONHOME=%~dp0.venv
set PYTHONPATH=%~dp0.venv\Lib\site-packages;%~dp0
set PATH=%~dp0.venv\Scripts;%~dp0.venv\DLLs;%PATH%
"%~dp0.venv\Scripts\python.exe" main.py
