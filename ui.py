"""터미널 화면 꾸미기 (색깔, 상자, 로딩 표시). 외부 라이브러리 없이 동작합니다."""
from __future__ import annotations

import os
import sys
import threading
import time
import unicodedata

import status  # 사무실 화면에 진행 상황 알리기

# ── 색깔 켜기 ─────────────────────────────────────────────
if os.name == "nt":
    os.system("")  # 윈도우 터미널에서 색깔 코드를 쓸 수 있게 켜는 요령
COLOR = sys.stdout.isatty() and os.getenv("NO_COLOR") is None


def _c(code: str, text: str) -> str:
    return f"\033[{code}m{text}\033[0m" if COLOR else text


def bold(t: str) -> str: return _c("1", t)
def dim(t: str) -> str: return _c("2", t)
def red(t: str) -> str: return _c("91", t)
def green(t: str) -> str: return _c("92", t)
def yellow(t: str) -> str: return _c("93", t)
def blue(t: str) -> str: return _c("94", t)
def magenta(t: str) -> str: return _c("95", t)
def pink(t: str) -> str: return _c("38;5;205", t)
def cyan(t: str) -> str: return _c("96", t)


TEAM_COLORS = {"기획·설계 팀": blue, "개발 팀": green, "테스트 팀": yellow, "보안 팀": magenta, "디자인 팀": pink}
STEPS = ["기획·설계", "개발", "테스트", "보안 검토", "디자인", "깃허브 업로드"]


# ── 글자 폭 (한글은 영어 두 칸) ────────────────────────────
def width(text: str) -> int:
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in text)


def pad(text: str, w: int) -> str:
    return text + " " * max(0, w - width(text))


# ── 상자 ──────────────────────────────────────────────────
def box(lines: list[str], color=cyan, title: str = "") -> None:
    """색 코드가 없는 글자들을 받아 둥근 상자로 출력합니다."""
    inner = max([width(l) for l in lines] + [width(title) + 2, 30])
    top = f"─ {title} " + "─" * (inner - width(title) - 1) if title else "─" * (inner + 2)
    print(color("╭" + top + "╮"))
    for line in lines:
        print(color("│ ") + pad(line, inner) + color(" │"))
    print(color("╰" + "─" * (inner + 2) + "╯"))


def banner(model: str) -> None:
    print()
    box(
        [
            "🤖  AI 개발팀 v2",
            "",
            "기획 → 개발 → 테스트 → 보안 → 디자인 → 깃허브",
            f"모델: {model}   ·   토큰 비용 0원",
        ],
        color=cyan,
    )


def step(n: int) -> None:
    """'━━ 2/5 개발 ━━' 과 진행 막대를 출력합니다."""
    status.step(n)
    total = len(STEPS)
    bar = "".join(green("●") if i < n else dim("○") for i in range(total))
    print(f"\n{bar}  {bold(cyan(f'{n}/{total}  {STEPS[n - 1]}'))}")
    print(dim("─" * 48))


# ── 한 줄 메시지 ──────────────────────────────────────────
def info(msg: str) -> None:
    status.log("info", msg)
    print(f"  {cyan('•')} {msg}")


def ok(msg: str) -> None:
    status.log("ok", msg)
    print(f"  {green('✔')} {msg}")


def warn(msg: str) -> None:
    status.log("warn", msg)
    print(f"  {yellow('⚠')} {yellow(msg)}")


def error(msg: str) -> None:
    status.log("error", msg)
    print(f"  {red('✖')} {red(msg)}")


def item(msg: str) -> None: print(f"    {dim('-')} {msg}")


def stop(msg: str) -> None:
    status.log("error", msg)
    print()
    box([msg], color=red, title="중단")


# ── 입력 ──────────────────────────────────────────────────
def _input(shown: str, question: str, kind: str = "text", options: list[str] | None = None) -> str:
    """사무실 화면이 켜져 있으면 브라우저 입력창으로, 아니면 터미널에서 입력받습니다."""
    if status.web_input:
        print(shown + dim("← 브라우저 사무실 화면의 입력창에 적어 주세요"))
        value = status.ask(kind, question, options).strip()
        print(f"    {dim('입력:')} {value or dim('(비움)')}")
        return value
    status.waiting(question)
    try:
        return input(shown).strip()
    finally:
        status.waiting(None)


def ask(prompt: str) -> str:
    return _input(f"{cyan('?')} {bold(prompt)} ", prompt)


def answer(question: str) -> str:
    """기획 팀 질문에 답하기 (비워도 됨)"""
    return _input(f"  {cyan('›')} ", question, kind="optional")


def ask_yes(prompt: str) -> bool:
    value = _input(f"{yellow('?')} {bold(prompt)} {dim('(y/N)')} ", prompt, kind="yesno")
    return value.lower() in ("y", "yes")


def choose(prompt: str, options: list[str]) -> str:
    print(f"{cyan('?')} {bold(prompt)}")
    for i, opt in enumerate(options, 1):
        print(f"    {cyan(str(i))}) {opt}")
    return _input(f"  {dim('번호:')} ", prompt, kind="choice", options=options)


# ── 로딩 표시 ─────────────────────────────────────────────
class Spinner:
    """with Spinner("개발 팀", "calc.py 작성"): ... 동안 빙글빙글 돌고 걸린 시간을 보여줍니다."""
    FRAMES = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"

    def __init__(self, team: str, task: str = ""):
        self.team, self.task = team, task
        self.color = TEAM_COLORS.get(team, cyan)
        self.label = f"[{team}]" + (f" {task}" if task else "")
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._spin, daemon=True)

    def _spin(self) -> None:
        start, i = time.time(), 0
        while not self._stop.wait(0.1):
            sec = int(time.time() - start)
            sys.stdout.write(f"\r  {self.color(self.FRAMES[i % 10])} {self.color(self.label)} {dim(f'생각 중... {sec}초')}  ")
            sys.stdout.flush()
            i += 1

    def __enter__(self):
        self.start = time.time()
        status.team(self.team, "working", self.task)
        if COLOR:
            self._thread.start()
        else:
            print(f"  {self.label} 작업 중...", flush=True)
        return self

    def __exit__(self, exc_type, *_):
        self._stop.set()
        if COLOR:
            self._thread.join()
            sys.stdout.write("\r\033[K")  # 로딩 줄 지우기
        sec = int(time.time() - self.start)
        status.team(self.team, "error" if exc_type else "done", self.task)
        mark = red("✖") if exc_type else self.color("✔")
        print(f"  {mark} {self.color(self.label)} {dim(f'{sec}초')}")
        return False
