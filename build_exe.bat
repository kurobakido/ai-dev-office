@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title AI 개발팀 - exe 만들기
echo.
echo  AI-Dev-Team.exe 를 만들어요. 몇 분 걸려요.
echo  만든 exe 도 Ollama 는 필요해요. setup.bat 를 먼저 해 두세요.
set "PY=python"
python --version >nul 2>nul
if errorlevel 1 set "PY=py"
echo.
%PY% -m pip install --upgrade pyinstaller
if errorlevel 1 goto FAIL
%PY% -m PyInstaller --noconfirm --onefile --name "AI-Dev-Team" --add-data "office.html;." main.py
if errorlevel 1 goto FAIL
copy /y "dist\AI-Dev-Team.exe" "AI-Dev-Team.exe" >nul
rmdir /s /q build >nul 2>nul
del /q "AI-Dev-Team.spec" >nul 2>nul
echo.
echo  완료! 이 폴더의 AI-Dev-Team.exe 를 더블클릭하면 실행돼요.
pause
exit /b 0

:FAIL
echo.
echo  [!] exe 만들기에 실패했어요. 위의 에러 메시지를 Claude 에게 보여주세요.
pause
exit /b 1
