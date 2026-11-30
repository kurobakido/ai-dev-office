@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title AI 개발팀
set "PYTHONUTF8=1"

set "PY=python"
python --version >nul 2>nul
if errorlevel 1 set "PY=py"
%PY% --version >nul 2>nul
if errorlevel 1 (
    echo  [!] Python 이 없어요. 먼저 setup.bat 를 실행해 주세요.
    pause
    exit /b 1
)
ollama --version >nul 2>nul
if errorlevel 1 (
    echo  [!] Ollama 가 없어요. 먼저 setup.bat 를 실행해 주세요.
    pause
    exit /b 1
)
ollama list >nul 2>nul
if errorlevel 1 (
    echo  Ollama 를 켜는 중...
    start "" /min ollama serve
    timeout /t 4 /nobreak >nul
)

%PY% main.py
echo.
pause
