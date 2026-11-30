"""파일 읽기/쓰기, AI 출력에서 파일 꺼내기, 설계서에서 파일 목록 꺼내기"""
from __future__ import annotations

import os
import re
import shutil
import stat
from pathlib import Path

import ui

# AI가 파일을 출력하는 형식. README 안의 ``` 와 헷갈리지 않도록 전용 표시를 씁니다.
FILE_BLOCK = re.compile(
    r"^===\s*FILE:\s*(?P<path>.+?)\s*===[ \t]*\n(?P<body>.*?)\n?===\s*END FILE\s*===",
    re.MULTILINE | re.DOTALL,
)
PLAN_LINE = re.compile(r"^\s*[-*]\s*`?(?P<path>[^|`\s][^|`]*?)`?\s*\|\s*(?P<desc>.+?)\s*$")
FENCE = re.compile(r"```[^\n]*\n(.*?)\n```", re.DOTALL)

SKIP_DIRS = {".git", ".venv", "venv", "env", "node_modules", "__pycache__",
             ".pytest_cache", "dist", "build", ".idea", ".vscode"}
MAX_FILE_BYTES = 100_000


def safe_path(path: str) -> str | None:
    """AI 가 적은 경로를 프로젝트 폴더 기준의 안전한 경로로 바꿉니다. 위험하면 None.

    운영체제와 상관없이 같은 규칙으로 검사합니다 (윈도우에서 '/index.html' 은
    'C:\\index.html' 이 되어 버리므로, 앞의 / 는 떼고 프로젝트 기준으로 봄).
    """
    path = str(path or "").strip().strip("`'\"").replace("\\", "/")
    if re.match(r"^[A-Za-z]:", path) or path.startswith("~"):   # C:\... , ~/... 는 거절
        return None
    while path.startswith(("./", "/")):
        path = path[2:] if path.startswith("./") else path[1:]
    parts = [x for x in path.split("/") if x not in ("", ".")]
    if not parts or ".." in parts or parts[0] == ".git":
        return None
    if any(re.search(r'[<>:"|?*\x00-\x1f]', x) for x in parts):  # 윈도우에서 못 쓰는 글자
        return None
    return "/".join(parts)


def _strip_outer_fence(body: str) -> str:
    """모델이 파일 내용을 ```로 한 번 더 감싼 경우 벗겨냅니다."""
    s = body.strip("\n")
    lines = s.splitlines()
    if len(lines) >= 2 and lines[0].startswith("```") and lines[-1].strip() == "```":
        return "\n".join(lines[1:-1])
    return s


def parse_files(text: str) -> dict[str, str]:
    files: dict[str, str] = {}
    for m in FILE_BLOCK.finditer(text):
        path = safe_path(m.group("path"))
        if path is None:
            ui.warn(f"위험한 경로라서 건너뜀: {m.group('path')}")
            continue
        files[path] = _strip_outer_fence(m.group("body")) + "\n"
    return files


PATHLIKE = re.compile(r"([\w./-]+\.(?:py|txt|md|toml|cfg|ini|json|ya?ml|js|ts|html|css|sh|bat))")


def parse_loose(text: str, known: list[str]) -> dict[str, str]:
    """형식을 어긴 답에서도 '파일 이름 + 코드 블록' 을 찾아 꺼냅니다.
    코드 블록 바로 위 3줄 안에 파일 이름이 있으면 그 파일로 봅니다."""
    out: dict[str, str] = {}
    for m in re.finditer(r"```[^\n]*\n(.*?)\n```", text, re.DOTALL):
        before = text[:m.start()].splitlines()[-3:]
        name = None
        for line in reversed(before):
            hits = [k for k in known if k in line] or PATHLIKE.findall(line)
            if hits:
                name = max(hits, key=len)
                break
        path = safe_path(name) if name else None
        if path:
            out[path] = m.group(1) + "\n"
    return out


def extract_one(text: str, path: str) -> str | None:
    """'이 파일 하나만' 요청한 답에서 내용을 꺼냅니다."""
    files = parse_files(text)
    if path in files:
        return files[path]
    if len(files) == 1:  # 경로 이름만 살짝 틀린 경우
        return next(iter(files.values()))
    fences = FENCE.findall(text)
    if len(fences) == 1:  # 형식은 어겼지만 코드 블록이 하나뿐인 경우
        return fences[0] + "\n"
    return None


# 파일 이름처럼 생긴 것 (확장자가 있는 경로, 또는 README·Dockerfile 같은 이름)
PATH_TOKEN = re.compile(
    r"(?<![\w.-])`?((?:\.?/)?(?:[\w.-]+/)*[\w.-]+\.(?:html?|css|js|mjs|json|py|md|txt|toml|cfg|ini|ya?ml|svg|sh|bat|ts|jsx|tsx))`?(?![\w])",
    re.I)
PLAN_HEADER = re.compile(
    r"^\s*(?:#{1,6}\s*|\*\*\s*|\d+[.)]\s*)?(?:FILES?|파일\s*목록|파일\s*구조|폴더\s*구조|파일\s*리스트|file\s*(?:list|structure))",
    re.I)
LISTISH = re.compile(r"^\s*(?:[-*+•]|\d+[.)]|\||[├└│])")


def _plan_entries(lines: list[str]) -> list[tuple[str, str]]:
    plan, seen = [], set()
    for line in lines:
        st = line.strip()
        if not st or re.fullmatch(r"\|?[\s:|-]+\|?", st):   # 빈 줄, 표 구분선
            continue
        m = PATH_TOKEN.search(st)
        if not m:
            continue
        rest = st[m.end():]
        desc = re.sub(r"^[`*\s]*[|:：\-–—(#]+\s*", "", rest).strip(" |`*)#") or "역할은 설계서 참고"
        path = safe_path(m.group(1))
        if path and path not in seen and not path.startswith("tests/"):
            seen.add(path)
            plan.append((path, desc[:150]))
    return plan


def parse_plan(design: str) -> list[tuple[str, str]]:
    """설계서에서 파일 목록 [(경로, 설명)] 을 꺼냅니다.
    '## FILES' 형식이 아니어도 (표, 번호 목록, 트리 그림, '파일 목록' 제목 등) 최대한 찾아냅니다."""
    lines = design.splitlines()
    headers = [i for i, l in enumerate(lines) if PLAN_HEADER.match(l)]
    for start in reversed(headers):            # 마지막 '파일 목록' 부분부터 찾아봄
        section = []
        for l in lines[start + 1:]:
            if re.match(r"^\s*#{1,6}\s", l) and section:
                break
            section.append(l)
        plan = _plan_entries([l for l in section if LISTISH.match(l) or PATH_TOKEN.match(l.strip())])
        if plan:
            return plan
    return _plan_entries([l for l in lines if LISTISH.match(l)])   # 제목이 없으면 목록·표·트리 줄에서


DEFAULT_PLANS = {
    "web": [("index.html", "첫 화면과 구조"), ("style.css", "디자인 (반응형)"),
            ("script.js", "버튼 동작과 기능"), ("README.md", "사용 방법")],
    "python": [("main.py", "프로그램 시작과 메뉴"), ("README.md", "사용 방법"), ("requirements.txt", "필요한 패키지")],
}


def snapshot(root: Path) -> dict[str, str]:
    """기존 프로젝트의 텍스트 파일을 모두 읽습니다."""
    files: dict[str, str] = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            full = Path(dirpath) / name
            try:
                if full.stat().st_size > MAX_FILE_BYTES:
                    continue
                raw = full.read_bytes()
                if b"\0" in raw:
                    continue
                files[full.relative_to(root).as_posix()] = raw.decode("utf-8")
            except (OSError, UnicodeDecodeError):
                continue
    return files


def bundle(files: dict[str, str], budget: int, first: list[str] | None = None) -> str:
    """파일들을 프롬프트에 넣을 텍스트로 묶습니다. 너무 길면 뒤는 이름만 적습니다."""
    order = [p for p in (first or []) if p in files] + [p for p in files if p not in (first or [])]
    parts, used, omitted = [], 0, []
    for path in order:
        block = f"=== FILE: {path} ===\n{files[path].rstrip()}\n=== END FILE ===\n"
        if used + len(block) > budget:
            omitted.append(path)
            continue
        parts.append(block)
        used += len(block)
    if omitted:
        parts.append("(길어서 내용을 생략한 파일: " + ", ".join(omitted) + ")\n")
    return "\n".join(parts) if parts else "(없음)"


def write_files(root: Path, files: dict[str, str]) -> None:
    base = root.resolve()
    for path, body in files.items():
        safe = safe_path(path)
        target = (base / safe).resolve() if safe else None
        if target is None or base not in target.parents:   # 마지막 안전장치: 프로젝트 폴더 밖이면 안 씀
            ui.warn(f"프로젝트 폴더 밖이라서 쓰지 않았어요: {path}")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8", newline="")  # 줄바꿈을 바꾸지 않고 그대로
        if path.endswith((".sh", ".command")) and os.name != "nt":
            target.chmod(0o755)  # 맥/리눅스에서 더블클릭 실행되게


def remove_dir(path: Path) -> None:
    """읽기 전용 파일(.git 안 파일 등)이 있어도 폴더를 지웁니다."""
    def onerror(func, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        func(p)
    shutil.rmtree(path, onerror=onerror)
