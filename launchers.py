"""결과물에 넣는 '더블클릭 실행' 파일 만들기 (AI 가 아니라 정해진 틀로 만듦)

- run.bat             윈도우: 더블클릭하면 실행. Python 이 없으면 이 폴더 전용 Python 을 받아서 실행
- run.command         맥: 더블클릭하면 실행
- run.sh              리눅스: ./run.sh
- install_shortcut.bat 윈도우: 바탕화면에 바로가기 만들기
- HOW_TO_RUN.txt      실행 방법 안내
"""
from __future__ import annotations

import re

PY_VERSION = "3.12.7"
PY_EMBED_URL = f"https://www.python.org/ftp/python/{PY_VERSION}/python-{PY_VERSION}-embed-amd64.zip"
PTH_FILE = "python312._pth"

RUN_BAT = r"""@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title {NAME}
set "PYTHONUTF8=1"
set "PY="
if exist ".python\python.exe" set "PY=.python\python.exe"
if not defined PY (
    python --version >nul 2>nul && set "PY=python"
)
if not defined PY (
    py -3 --version >nul 2>nul && set "PY=py -3"
)
if not defined PY goto GETPY

:RUN
%PY% "{ENTRY}"
echo.
pause
exit /b 0

:GETPY
echo  Python 이 없어서, 이 프로그램 전용 Python 을 이 폴더에 받을게요.
echo  약 10MB 이고 처음 한 번만 받아요. 컴퓨터에 설치되지는 않아요.
echo.
curl -L --fail -o "%TEMP%\py-embed.zip" "{URL}"
if errorlevel 1 goto FAIL
mkdir ".python" 2>nul
tar -xf "%TEMP%\py-embed.zip" -C ".python"
if errorlevel 1 goto FAIL
del "%TEMP%\py-embed.zip" >nul 2>nul
>>".python\{PTH}" echo(
>>".python\{PTH}" echo ..
set "PY=.python\python.exe"
goto RUN

:FAIL
echo.
echo  [!] Python 을 받지 못했어요. 인터넷 연결을 확인하거나
echo      https://www.python.org/downloads/ 에서 Python 을 설치한 뒤 다시 실행하세요.
pause
exit /b 1
"""

RUN_SH = r"""#!/bin/sh
cd "$(dirname "$0")" || exit 1
if command -v python3 >/dev/null 2>&1; then PY=python3
elif command -v python >/dev/null 2>&1; then PY=python
else
  echo "Python 3 이 필요해요. https://www.python.org/downloads/ 에서 설치한 뒤 다시 실행하세요."
  printf "Enter 를 누르면 닫혀요..."; read _; exit 1
fi
"$PY" "{ENTRY}"
printf "\nEnter 를 누르면 닫혀요..."; read _
"""

SHORTCUT_BAT = r"""@echo off
chcp 65001 >nul
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\{NAME}.lnk'); $s.TargetPath='%~dp0run.bat'; $s.WorkingDirectory='%~dp0'; $s.Save()"
if errorlevel 1 (
    echo  [!] 바로가기를 만들지 못했어요. run.bat 를 직접 더블클릭해서 쓰세요.
) else (
    echo  바탕화면에 "{NAME}" 바로가기를 만들었어요.
)
pause
"""

HOW_TO = """{NAME} 실행 방법
==============================

[윈도우]
  run.bat 를 더블클릭하세요.
  - 컴퓨터에 Python 이 없으면 이 폴더 안에 전용 Python(약 10MB)을 자동으로 받아요.
    (처음 한 번만, 인터넷 필요. 컴퓨터에 설치되지는 않아요)
  - 바탕화면 아이콘을 원하면 install_shortcut.bat 를 더블클릭하세요.
  - 파란 "Windows 보호" 창이 뜨면 '추가 정보' → '실행' 을 누르세요.

[맥]
  run.command 를 더블클릭하세요. (Python 3 필요)
  - "확인되지 않은 개발자" 경고가 뜨면, 파일을 오른쪽 클릭 → '열기' 를 누르세요.

[리눅스]
  터미널에서 ./run.sh

[직접 실행]
  python {ENTRY}

이 실행 파일들은 AI 개발팀이 자동으로 넣었어요.
"""

ENTRY_NAMES = ("main.py", "app.py", "cli.py", "run.py", "__main__.py")
MAIN_GUARD = re.compile(r"""if\s+__name__\s*==\s*['"]__main__['"]""")


def find_entry(files: dict[str, str], hint: str | None = None) -> str | None:
    """실행할 파이썬 파일을 고릅니다."""
    py = [p for p in files if p.endswith(".py") and not p.startswith("tests/")]
    if hint in py:
        return hint
    for name in ENTRY_NAMES:
        for p in py:
            if p == name or p.endswith("/" + name):
                return p
    for p in py:
        if MAIN_GUARD.search(files[p]):
            return p
    top = [p for p in py if "/" not in p and not p.endswith("__init__.py")]
    return top[0] if len(top) == 1 else None  # 파이썬 파일이 하나뿐이면 그걸로


WEB_HOW_TO = """{NAME} 여는 방법
==============================

index.html 을 더블클릭하면 브라우저에서 바로 열려요. 설치할 것은 없어요.

- 휴대폰에서 보려면 폴더째 옮긴 뒤 index.html 을 열거나,
  깃허브 Pages 같은 무료 호스팅에 올리면 링크로 볼 수 있어요.
- 저장 기능은 브라우저(localStorage)에 저장돼요. 다른 브라우저·컴퓨터와는 공유되지 않아요.

이 안내 파일은 AI 개발팀이 자동으로 넣었어요.
"""


def make(name: str, files: dict[str, str], hint: str | None = None) -> dict[str, str]:
    """실행 파일들을 {경로: 내용} 으로 돌려줍니다. 실행할 파일이 없으면 빈 dict."""
    if "index.html" in files and not any(p.endswith(".py") for p in files):
        return {"HOW_TO_RUN.txt": WEB_HOW_TO.replace("{NAME}", name).replace("\n", "\r\n")}
    entry = find_entry(files, hint)
    if not entry:
        return {}
    win_entry = entry.replace("/", "\\")
    fill = lambda t, e: (t.replace("{NAME}", name).replace("{ENTRY}", e)
                         .replace("{URL}", PY_EMBED_URL).replace("{PTH}", PTH_FILE))
    crlf = lambda t: t.replace("\r\n", "\n").replace("\n", "\r\n")  # 윈도우 bat 는 CRLF 필요
    return {
        "run.bat": crlf(fill(RUN_BAT, win_entry)),
        "install_shortcut.bat": crlf(fill(SHORTCUT_BAT, win_entry)),
        "run.command": fill(RUN_SH, entry),
        "run.sh": fill(RUN_SH, entry),
        "HOW_TO_RUN.txt": crlf(fill(HOW_TO, entry)),
    }
