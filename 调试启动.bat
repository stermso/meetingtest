@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONHOME=%~dp0.venv
set PYTHONPATH=%~dp0.venv\Lib\site-packages;%~dp0
set PATH=%~dp0.venv\Scripts;%~dp0.venv\DLLs;%PATH%
echo 正在启动会议助手...
echo.
"%~dp0.venv\Scripts\python.exe" main.py
echo.
if errorlevel 1 echo [错误] 程序异常退出
pause
