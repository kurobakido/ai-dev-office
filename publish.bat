@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title AI 개발팀 폰 앱 - 깃허브에 공개하기
echo.
echo  이 폴더를 '공개' 깃허브 저장소로 올리고 GitHub Pages 를 켜요.
echo  공개 저장소라서 누구나 코드를 볼 수 있어요. (API 키는 코드에 없으니 안전해요)
echo.
set "REPO=ai-dev-office"
set /p "REPO=   저장소 이름 (그냥 Enter 면 ai-dev-office): "
choice /c YN /m "   '%REPO%' 공개 저장소로 올릴까요"
if errorlevel 2 exit /b 0

where gh >nul 2>nul || (echo  [!] GitHub CLI 가 없어요. https://cli.github.com 에서 설치하세요. & pause & exit /b 1)
gh auth status >nul 2>nul || gh auth login --web --hostname github.com --git-protocol https
gh auth status >nul 2>nul || (echo  [!] 깃허브 로그인이 안 됐어요. & pause & exit /b 1)

if not exist ".git" git init -b main
git add -A
git diff --cached --quiet || git commit -m "AI 개발팀 오피스 (웹앱 + PC 프로그램)"
if errorlevel 1 (
    echo  [!] 커밋에 실패했어요. git config --global user.name / user.email 을 설정했는지 확인하세요.
    pause & exit /b 1
)
git remote get-url origin >nul 2>nul || gh repo create "%REPO%" --public --source . --remote origin
git push -u origin main
if errorlevel 1 (echo  [!] 올리기에 실패했어요. & pause & exit /b 1)

for /f "delims=" %%o in ('gh api user --jq .login') do set "OWNER=%%o"
gh api -X POST "repos/%OWNER%/%REPO%/pages" -f "source[branch]=main" -f "source[path]=/" >nul 2>nul
echo.
echo  ==========================================
echo   완료! 1~2분 뒤 폰에서 이 주소를 여세요:
echo   https://%OWNER%.github.io/%REPO%/
echo   (폰 브라우저 메뉴에서 '홈 화면에 추가' 하면 앱처럼 써요)
echo  ==========================================
pause
