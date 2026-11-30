"""Ollama(내 컴퓨터에서 도는 무료 AI)와 대화하는 부분. 외부 라이브러리 없이 동작합니다."""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

import status
import ui

MODEL = os.getenv("AGENT_MODEL", "qwen2.5-coder:7b")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
# 모델이 한 번에 읽을 수 있는 양(토큰). Ollama 기본값은 너무 작아서 늘려 둡니다.
NUM_CTX = int(os.getenv("AGENT_CTX", "16384"))
# 프롬프트에 넣을 코드 양의 상한(글자 수). 대략 토큰 1개 ≈ 2~3글자로 잡았습니다.
CONTEXT_CHARS = NUM_CTX * 2
TIMEOUT = int(os.getenv("AGENT_TIMEOUT", "1800"))

NOT_RUNNING = (
    "Ollama 가 꺼져 있어요 ({url}).\n"
    "- 윈도우: 시작 메뉴에서 Ollama 를 실행하거나, start.bat 로 다시 실행하세요\n"
    "- 맥: 응용 프로그램에서 Ollama 를 실행하세요"
)


def _norm(name: str) -> str:
    """'llama3' 처럼 태그가 없으면 ':latest' 를 붙여 비교합니다."""
    return name if ":" in name else name + ":latest"


def _get(path: str, timeout: int = 10) -> dict:
    with urllib.request.urlopen(f"{OLLAMA_URL}{path}", timeout=timeout) as resp:
        return json.load(resp)


def installed_models() -> list[str]:
    try:
        return [m["name"] for m in _get("/api/tags").get("models", [])]
    except urllib.error.URLError as e:
        raise RuntimeError(NOT_RUNNING.format(url=OLLAMA_URL) + f"\n원인: {e}") from e


def pull(name: str) -> None:
    """모델을 받으면서 진행률을 보여줍니다."""
    body = json.dumps({"model": name, "stream": True}).encode("utf-8")
    req = urllib.request.Request(f"{OLLAMA_URL}/api/pull", data=body, headers={"Content-Type": "application/json"})
    last_logged = -10
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        for raw in resp:
            line = raw.decode("utf-8").strip()
            if not line:
                continue
            msg = json.loads(line)
            if "error" in msg:
                raise RuntimeError(f"모델을 받지 못했어요: {msg['error']}")
            total, done = msg.get("total"), msg.get("completed")
            if total and done:
                pct = int(done * 100 / total)
                bar = "█" * (pct // 5) + "░" * (20 - pct // 5)
                sys.stdout.write(f"\r  ⬇ {bar} {pct:3d}%  {done / 1e9:.1f}/{total / 1e9:.1f}GB   ")
                sys.stdout.flush()
                if pct >= last_logged + 10:
                    status.log("info", f"모델 받는 중... {pct}%")
                    last_logged = pct
    print()
    ui.ok(f"모델 {name} 을(를) 받았어요!")


def ensure_model() -> str:
    """시작할 때 모델이 있는지 확인하고, 없으면 받을지 묻습니다. 쓸 모델 이름을 돌려줍니다."""
    global MODEL
    have = installed_models()
    if _norm(MODEL) in {_norm(m) for m in have}:
        return MODEL
    ui.warn(f"AI 모델 '{MODEL}' 이(가) 아직 없어요.")
    options = [f"{MODEL} 받기 (약 4.7GB, 처음 한 번만)"] + [f"이미 있는 {m} 쓰기" for m in have[:4]]
    if len(options) > 1:
        choice = ui.choose("어떻게 할까요?", options)
        if choice.isdigit() and 2 <= int(choice) <= len(options):
            MODEL = have[int(choice) - 2]
            ui.ok(f"'{MODEL}' 모델로 진행할게요.")
            return MODEL
        ok = choice == "1"
    else:
        ok = ui.ask_yes(f"'{MODEL}' 모델을 지금 받을까요? (약 4.7GB, 처음 한 번만)")
    if not ok:
        raise RuntimeError(f"모델이 없어서 멈췄어요. 'ollama pull {MODEL}' 로 받은 뒤 다시 실행하세요.")
    ui.info("모델을 받을게요. 인터넷 속도에 따라 몇 분에서 수십 분 걸려요.")
    pull(MODEL)
    return MODEL


def chat(system: str, prompt: str, temperature: float = 0.2) -> str:
    body = json.dumps(
        {
            "model": MODEL,
            "stream": False,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "options": {"temperature": temperature, "num_ctx": NUM_CTX},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{OLLAMA_URL}/api/chat", data=body, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            data = json.load(resp)
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:200]
        if e.code == 404:
            raise RuntimeError(
                f"AI 모델 '{MODEL}' 이(가) 없어요.\n"
                f"- 검은 창에서 'ollama pull {MODEL}' 을 실행한 뒤 다시 시작하세요"
            ) from e
        raise RuntimeError(f"Ollama 가 에러를 냈어요 (HTTP {e.code}).\n원인: {detail}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(NOT_RUNNING.format(url=OLLAMA_URL) + f"\n원인: {e}") from e
    return data["message"]["content"]
