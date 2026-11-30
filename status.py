"""사무실 화면에 보여줄 진행 상황을 모아두는 곳 (메모리에만 저장)"""
from __future__ import annotations

import copy
import re
import threading
import time

_ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
_lock = threading.Lock()
_state: dict = {
    "running": True,
    "project": "",
    "model": "",
    "step": 0,
    "teams": {},      # "개발 팀": {"state": "working", "task": "...", "since": 시각, "last": 걸린초}
    "log": [],        # [{"t": "14:03:01", "level": "ok", "msg": "..."}]
    "waiting": None,  # 입력을 기다리는 질문: {"id", "kind", "text", "options"}
    "summary": None,  # {"test": "PASS", "security": "PASS"}
    "download": False,  # 결과물 다운로드가 가능한지
    "preview": "",      # 결과 웹사이트 미리보기 주소 (웹사이트일 때)
    "smoke": None,      # 브라우저 실행 검사 요청 {"id": n}
    "result_path": "",
}


def _clean(text) -> str:
    return _ANSI.sub("", str(text)).strip()


def set_info(**info) -> None:
    with _lock:
        _state.update({k: _clean(v) for k, v in info.items()})


def step(n: int) -> None:
    with _lock:
        _state["step"] = n


def team(name: str, state: str, task: str = "") -> None:
    """state: working(일하는 중) / done(완료) / error(문제) / idle(대기)"""
    now = time.time()
    with _lock:
        t = _state["teams"].setdefault(name, {})
        if state == "working":
            t["since"] = now
        elif t.get("since"):
            t["last"] = int(now - t["since"])
        t["state"] = state
        t["task"] = _clean(task)


def log(level: str, msg) -> None:
    with _lock:
        _state["log"].append({"t": time.strftime("%H:%M:%S"), "level": level, "msg": _clean(msg)})
        del _state["log"][:-50]  # 최근 50줄만 보관


def waiting(question) -> None:
    """터미널에서 입력받는 중임을 화면에 알림 (브라우저 입력을 안 쓸 때)"""
    with _lock:
        _state["waiting"] = {"id": 0, "kind": "terminal", "text": _clean(question)} if question else None


# ── 브라우저 입력창으로 답 받기 ─────────────────────────
web_input = False      # 사무실 화면이 켜져 있으면 True (dashboard.start 가 켬)
_next_id = 0
_answers: dict = {}
_events: dict = {}


def ask(kind: str, text: str, options: list[str] | None = None) -> str:
    """브라우저에 입력창을 띄우고 답이 올 때까지 기다립니다.
    kind: text(꼭 입력) / optional(비워도 됨) / yesno(예·아니요) / choice(보기 고르기)"""
    global _next_id
    with _lock:
        _next_id += 1
        qid = _next_id
        ev = threading.Event()
        _events[qid] = ev
        _state["waiting"] = {"id": qid, "kind": kind, "text": _clean(text), "options": options or []}
    while not ev.wait(0.3):  # 짧게 나눠 기다려야 Ctrl+C 가 먹힘
        pass
    with _lock:
        _state["waiting"] = None
        return _answers.pop(qid)


# ── 브라우저 실행 검사 (사무실 화면이 결과 사이트를 숨은 창에 띄워 봄) ──
_smoke_next = 0
_smoke_waiting: dict = {}   # id → [Event, 결과]


def request_smoke(timeout: float = 25) -> dict | None:
    global _smoke_next
    with _lock:
        _smoke_next += 1
        sid = _smoke_next
        slot = [threading.Event(), None]
        _smoke_waiting[sid] = slot
        _state["smoke"] = {"id": sid}
    deadline = time.time() + timeout
    while not slot[0].wait(0.3) and time.time() < deadline:
        pass
    with _lock:
        _state["smoke"] = None
        _smoke_waiting.pop(sid, None)
    return slot[1]


def smoke_result(sid: int, result: dict) -> bool:
    with _lock:
        slot = _smoke_waiting.get(sid)
        if not slot:
            return False
        slot[1] = result
        slot[0].set()
        return True


def set_preview(url: str) -> None:
    with _lock:
        _state["preview"] = url


def submit(qid: int, value: str) -> bool:
    """브라우저가 보낸 답을 받습니다. 지금 기다리는 질문의 답이 아니면 False."""
    with _lock:
        w = _state["waiting"]
        if not w or w.get("id") != qid or qid not in _events:
            return False
        _answers[qid] = value
        _events.pop(qid).set()
        return True


result_dirs: dict = {}   # {"project": Path, "reports": Path} — 다운로드에 씀 (화면에는 안 보냄)


def set_result(project_dir, reports_dir, name: str) -> None:
    result_dirs.update(project=project_dir, reports=reports_dir, name=name)
    with _lock:
        _state["download"] = True
        _state["result_path"] = str(project_dir.resolve())


def finish(test: str, security: str) -> None:
    with _lock:
        _state["summary"] = {"test": test, "security": security}


def stop() -> None:
    with _lock:
        _state["running"] = False
        _state["waiting"] = None


def snapshot() -> dict:
    with _lock:
        snap = copy.deepcopy(_state)
    snap["now"] = time.time()
    return snap
