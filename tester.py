"""테스트 실행기: 프로젝트 전용 가상환경을 만들고 pytest 를 돌립니다.

AI가 만든 코드를 내 컴퓨터에서 실행하는 일이라, 처음 한 번과
패키지를 설치할 때마다 사용자에게 확인을 받습니다.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import ui

TEST_TIMEOUT = int(os.getenv("AGENT_TEST_TIMEOUT", "180"))
OUTPUT_LIMIT = 4000


def yes(prompt: str) -> bool:
    return ui.ask_yes(prompt)


def base_python() -> str | None:
    """가상환경을 만들 파이썬. .exe 로 실행 중이면 컴퓨터에 설치된 파이썬을 찾습니다."""
    if not getattr(sys, "frozen", False):
        return sys.executable
    for name in ("python", "py"):
        path = shutil.which(name)
        if path and "WindowsApps" not in path:  # 마이크로소프트 스토어 가짜 바로가기 제외
            return path
    return None


def read_requirements(root: Path) -> list[str]:
    req = root / "requirements.txt"
    if not req.exists():
        return []
    pkgs = []
    for line in req.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith("-"):  # -r, --index-url 같은 옵션은 위험할 수 있어 무시
            ui.warn(f"requirements.txt 의 옵션 줄은 무시합니다: {line}")
            continue
        pkgs.append(line)
    return pkgs


class TestRunner:
    def __init__(self, root: Path, venv_dir: Path):
        self.root = root
        self.venv_dir = venv_dir
        self.python: Path | None = None
        self.installed: list[str] | None = None
        self.declined = False
        self.install_error: str | None = None  # 패키지 설치 실패 내용 (개발 팀이 고치도록 넘김)

    def prepare(self) -> bool:
        """가상환경 만들기 + 패키지 설치. 사용자가 거절하면 False."""
        if self.declined:
            return False
        if self.python is None:
            print()
            ui.box(["AI가 만든 코드를 내 컴퓨터에서 실행해서 테스트합니다.",
                    f"프로젝트 전용 가상환경에서, 한 번에 최대 {TEST_TIMEOUT}초 동안 실행해요."],
                   color=ui.yellow, title="테스트 실행 확인")
            if not yes("실행할까요?"):
                self.declined = True
                return False
            if not self.venv_dir.exists():
                py = base_python()
                if py is None:
                    ui.warn("테스트에 쓸 Python 을 찾지 못했어요. setup.bat 로 Python 을 설치하면 테스트도 돼요.")
                    self.declined = True
                    return False
                ui.info("가상환경 만드는 중...")
                subprocess.run([py, "-m", "venv", str(self.venv_dir)], check=True)
            sub = "Scripts/python.exe" if os.name == "nt" else "bin/python"
            self.python = self.venv_dir / sub

        reqs = read_requirements(self.root)
        if reqs != self.installed:
            # pytest 는 항상 설치하니 requirements 에 또 있으면 빼기
            pkgs = ["pytest"] + [r for r in reqs if re.split(r"[<>=!~\[; ]", r)[0].strip().lower() != "pytest"]
            ui.info("설치할 패키지: " + ui.bold(", ".join(pkgs)))
            if reqs and not yes("AI가 고른 패키지예요. 이름이 이상하지 않은지 보고 설치할까요?"):
                self.declined = True
                return False
            with ui.Spinner("테스트 팀", "패키지 설치"):
                result = subprocess.run(
                    [str(self.python), "-m", "pip", "install", "-q", *pkgs],
                    capture_output=True, text=True,
                )
            if result.returncode != 0:
                ui.error("패키지 설치 실패 → 개발 팀에게 requirements.txt 를 고치게 할게요.")
                self.install_error = ("패키지 설치(pip install)가 실패했어요. requirements.txt 를 고치세요.\n"
                                      + result.stderr[-OUTPUT_LIMIT:])
                return False
            self.installed = reqs
        return True

    def run(self) -> tuple[bool, str]:
        """(통과 여부, 출력) 을 돌려줍니다."""
        if not (self.root / "tests").is_dir():
            return False, "tests 폴더가 없습니다. 테스트 파일이 만들어지지 않았어요."
        env = dict(os.environ)
        env["PYTHONPATH"] = str(self.root)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        try:
            result = subprocess.run(
                [str(self.python), "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests"],
                cwd=self.root, env=env, capture_output=True, text=True,
                timeout=TEST_TIMEOUT, stdin=subprocess.DEVNULL,
            )
        except subprocess.TimeoutExpired:
            return False, (f"테스트가 {TEST_TIMEOUT}초 안에 끝나지 않았습니다. "
                           "무한 루프나 input() 대기가 있는지 확인하세요.")
        output = (result.stdout + "\n" + result.stderr).strip()[-OUTPUT_LIMIT:]
        if result.returncode == 5:
            return False, "테스트가 하나도 실행되지 않았습니다 (test_ 로 시작하는 함수가 없음).\n" + output
        return result.returncode == 0, output
