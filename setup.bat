@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title AI 개발팀 - 설치 도우미
echo.
echo  ==========================================
echo     AI 개발팀 설치 도우미
echo     필요한 프로그램을 하나씩 확인할게요
echo  ==========================================
echo.

where winget >nul 2>nul
if errorlevel 1 goto NOWINGET

set "NEED_RESTART="
call :NEED python Python.Python.3.12 "Python"
call :NEED ollama Ollama.Ollama "Ollama - 무료 AI"
call :NEED git Git.Git "Git"
call :NEED gh GitHub.cli "GitHub CLI"

if defined NEED_RESTART goto RESTART

echo.
echo  [2/4] AI 모델 확인
ollama list >nul 2>nul
if errorlevel 1 (
    echo    Ollama 를 켜는 중...
    start "" /min ollama serve
    timeout /t 5 /nobreak >nul
)
ollama list | findstr /i "qwen2.5-coder" >nul
if errorlevel 1 (
    echo    모델을 받는 중이에요. 약 5GB 라서 시간이 좀 걸려요...
    ollama pull qwen2.5-coder:7b
) else (
    echo    [OK] 모델이 이미 있어요
)

echo.
echo  [3/4] 깃허브 로그인 확인
gh auth status >nul 2>nul
if errorlevel 1 (
    echo    깃허브 로그인을 시작할게요. 화면 안내대로 진행하세요.
    gh auth login
) else (
    echo    [OK] 이미 로그인되어 있어요
)
for /f "delims=" %%n in ('git config --global user.name') do set "GITNAME=%%n"
if not defined GITNAME (
    set /p "GITNAME=   커밋에 쓸 이름을 적어 주세요: "
    call git config --global user.name "%%GITNAME%%"
)
for /f "delims=" %%m in ('git config --global user.email') do set "GITMAIL=%%m"
if not defined GITMAIL (
    set /p "GITMAIL=   커밋에 쓸 이메일을 적어 주세요: "
    call git config --global user.email "%%GITMAIL%%"
)

echo.
echo  [4/4] 바탕화면에 아이콘 만들기
powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\AI Dev Team.lnk'); $s.TargetPath='%~dp0start.bat'; $s.WorkingDirectory='%~dp0'; $s.IconLocation='%SystemRoot%\System32\imageres.dll,109'; $s.Save()"
echo    [OK] 바탕화면에 "AI Dev Team" 아이콘을 만들었어요

echo.
echo  ==========================================
echo     설치 끝! 바탕화면의 AI Dev Team 을
echo     더블클릭하면 시작돼요.
echo  ==========================================
echo.
pause
exit /b 0

:NEED
%1 --version >nul 2>nul
if not errorlevel 1 (
    echo  [OK] %~3
    exit /b 0
)
echo  [ ] %~3 가 아직 없어요.
choice /c YN /m "      지금 설치할까요"
if errorlevel 2 (
    echo       건너뛰었어요.
    exit /b 0
)
if /i "%2"=="Python.Python.3.12" (
    winget install --id %2 -e --override "/passive PrependPath=1 Include_launcher=1"
) else (
    winget install --id %2 -e
)
set "NEED_RESTART=1"
exit /b 0

:RESTART
echo.
echo  ------------------------------------------
echo   새로 설치한 프로그램이 인식되려면
echo   이 창을 닫고 setup.bat 를 한 번 더
echo   더블클릭해 주세요.
echo  ------------------------------------------
pause
exit /b 0

:NOWINGET
echo  [!] winget 이 없어서 자동 설치를 할 수 없어요.
echo      Microsoft Store 에서 "앱 설치 관리자"를 설치하거나,
echo      README.md 의 준비 단계대로 직접 설치해 주세요.
pause
exit /b 1
