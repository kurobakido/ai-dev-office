"""깃허브 업로드 팀 (AI가 아니라 정해진 코드가 처리)

- 새 프로젝트: 비공개 저장소를 만들어 올립니다.
- 기존 저장소: 새 브랜치에 올리고 Pull Request 를 만듭니다. main 에 바로 올리지 않습니다.
"""
from __future__ import annotations

import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

import status
import ui

SECRET_PATTERNS = {
    "AWS 액세스 키": re.compile(r"AKIA[0-9A-Z]{16}"),
    "깃허브 토큰": re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"),
    "OpenAI/Anthropic 키": re.compile(r"sk-(?:ant-)?[A-Za-z0-9_\-]{20,}"),
    "개인 키 파일": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "코드에 박힌 비밀번호/키": re.compile(
        r"(?i)(password|passwd|secret|api_key|apikey|token)\s*[:=]\s*['\"][^'\"\s]{6,}['\"]"
    ),
}

DEFAULT_GITIGNORE = """.env
__pycache__/
*.pyc
.pytest_cache/
node_modules/
.venv/
venv/
.DS_Store
"""


def scan_secrets(files: dict[str, str]) -> list[tuple[str, int, str]]:
    found = []
    for path, body in files.items():
        if path.endswith(".env.example"):
            continue
        for lineno, line in enumerate(body.splitlines(), 1):
            for kind, pat in SECRET_PATTERNS.items():
                if pat.search(line):
                    found.append((path, lineno, kind))
    return found


class PublishError(RuntimeError):
    """업로드 실패 (사람이 읽을 수 있는 한국어 설명이 들어 있음)"""


def check_tools() -> None:
    for tool in ("git", "gh"):
        if shutil.which(tool) is None:
            raise PublishError(f"'{tool}' 이(가) 설치되어 있지 않아요. setup.bat 을 다시 실행해 주세요.")


def _explain(cmd: list[str], out: str) -> str:
    """git/gh 에러 메시지를 한국어 설명으로 바꿉니다."""
    low = out.lower()
    if "name already exists" in low:
        return "같은 이름의 저장소가 이미 있어요."
    if "not logged" in low or "gh auth login" in low or "authentication" in low or "401" in low:
        return "깃허브 로그인이 안 돼 있거나 만료됐어요."
    if "could not resolve host" in low or "unable to access" in low or "timed out" in low:
        return "인터넷에 연결할 수 없어요. 인터넷 연결을 확인해 주세요."
    if "please tell me who you are" in low or "user.email" in low:
        return "커밋에 쓸 이름/이메일이 설정돼 있지 않아요."
    if "permission" in low or "403" in low:
        return "이 저장소에 올릴 권한이 없어요."
    tail = " / ".join(l for l in out.strip().splitlines()[-3:] if l.strip())
    return f"'{' '.join(cmd[:3])}' 명령이 실패했어요: {tail[:300]}"


def _run(cmd: list[str], cwd: Path, check: bool = True, show: bool = True) -> subprocess.CompletedProcess:
    if show:
        print(f"  {ui.dim('$ ' + ' '.join(cmd))}")
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        raise PublishError(_explain(cmd, (r.stderr or "") + "\n" + (r.stdout or "")))
    return r


def _quiet(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return _run(cmd, cwd, check=False, show=False)


def ensure_login() -> None:
    """깃허브 로그인 확인. 안 돼 있으면 물어보고 로그인 창을 띄웁니다."""
    if _quiet(["gh", "auth", "status"], Path.cwd()).returncode == 0:
        return
    ui.warn("깃허브 로그인이 안 돼 있어요.")
    if not ui.ask_yes("지금 깃허브에 로그인할까요? (검은 창에서 진행해요)"):
        raise PublishError("깃허브 로그인이 필요해요. 검은 창에서 'gh auth login' 을 한 뒤 다시 시도하세요.")
    status.log("warn", "검은 창(터미널)에서 깃허브 로그인을 진행해 주세요")
    print(ui.yellow("\n  ▶ 깃허브 로그인 순서"
                    "\n    1) 아래에 나오는 8자리 코드(예: ABCD-1234)를 기억하고"
                    "\n    2) 이 검은 창에서 Enter 를 누르면 브라우저가 열려요"
                    "\n    3) 브라우저에 코드를 넣고 'Authorize' 를 누르면 끝!\n"))
    # 로그인은 사용자가 직접 브라우저에서 함 (비밀번호를 이 프로그램이 보지 않음)
    subprocess.run(["gh", "auth", "login", "--web", "--hostname", "github.com", "--git-protocol", "https"])
    if _quiet(["gh", "auth", "status"], Path.cwd()).returncode != 0:
        raise PublishError("로그인이 완료되지 않았어요. 다시 시도해 주세요.")
    _quiet(["gh", "auth", "setup-git"], Path.cwd())   # git push 도 이 로그인을 쓰게
    ui.ok("깃허브 로그인 완료!")


def ensure_identity(root: Path) -> None:
    """커밋에 쓸 이름/이메일이 없으면 물어보고 '이 저장소에만' 설정합니다."""
    for key, question in (("user.name", "커밋에 쓸 이름 (예: 홍길동):"),
                          ("user.email", "커밋에 쓸 이메일 (깃허브 가입 이메일):")):
        if _quiet(["git", "config", key], root).stdout.strip():
            continue
        value = ""
        while not value:
            value = ui.ask(question)
        _run(["git", "config", key, value], root)


def _repo_exists(name: str) -> bool:
    return _quiet(["gh", "repo", "view", name, "--json", "name"], Path.cwd()).returncode == 0


def free_name(name: str) -> str:
    """같은 이름의 저장소가 이미 있으면 겹치지 않는 이름을 제안합니다."""
    if not _repo_exists(name):
        return name
    for i in range(2, 50):
        cand = f"{name}-{i}"
        if not _repo_exists(cand):
            ui.warn(f"'{name}' 저장소가 이미 깃허브에 있어요.")
            if ui.ask_yes(f"'{cand}' 이름으로 새로 만들까요?"):
                return cand
            raise PublishError(f"'{name}' 저장소가 이미 있어요. 다른 이름으로 다시 실행하거나 깃허브에서 지운 뒤 시도하세요.")
    raise PublishError(f"'{name}' 비슷한 이름이 너무 많아요. 다른 이름으로 다시 실행해 주세요.")


def _mark_executable(root: Path) -> None:
    """맥/리눅스용 실행 파일에 실행 권한 표시 (윈도우에서 올려도 유지되게)"""
    for name in ("run.command", "run.sh"):
        if (root / name).exists():
            _run(["git", "update-index", "--chmod=+x", name], root)


def clone(repo: str, dest: Path) -> None:
    check_tools()
    ensure_login()
    _run(["gh", "repo", "clone", repo, str(dest)], Path.cwd())


def _commit_all(root: Path, message: str, paths: list[str] | None = None) -> None:
    if paths:
        _run(["git", "add", "--", *paths], root)   # 바뀐 파일만 정확히 올림
    else:
        _run(["git", "add", "-A"], root)
    _mark_executable(root)
    if _quiet(["git", "diff", "--cached", "--quiet"], root).returncode != 0:   # 올릴 변경이 있을 때만
        ensure_identity(root)
        _run(["git", "commit", "-m", message], root)


def publish_new(root: Path, repo_name: str) -> str:
    """새 비공개 저장소를 만들어 올립니다. 실제로 쓴 저장소 이름을 돌려줍니다.
    중간에 실패해도 다시 부르면 이어서 진행돼요."""
    check_tools()
    ensure_login()                     # 로그인부터 확인
    if not (root / ".git").exists():
        _run(["git", "init", "-b", "main"], root)
    _commit_all(root, "AI 개발팀이 만든 첫 버전")
    if _quiet(["git", "remote", "get-url", "origin"], root).returncode == 0:
        # 저장소는 이미 만들어졌는데 올리기만 실패했던 경우 → 다시 올리기만
        _run(["git", "push", "-u", "origin", "main"], root)
        return repo_name
    name = free_name(repo_name)
    _run(["gh", "repo", "create", name, "--private", "--source", ".", "--remote", "origin"], root)
    try:
        _run(["git", "push", "-u", "origin", "main"], root)
    except PublishError:
        ui.warn("올리기가 한 번 실패해서 다시 시도할게요.")
        _quiet(["gh", "auth", "setup-git"], root)
        _run(["git", "push", "-u", "origin", "main"], root)
    return name


def publish_pr(root: Path, paths: list[str], title: str, body_file: Path) -> None:
    check_tools()
    ensure_login()
    current = _quiet(["git", "branch", "--show-current"], root).stdout.strip()
    if not current.startswith("ai/"):
        branch = "ai/" + datetime.now().strftime("%Y%m%d-%H%M%S")
        _run(["git", "checkout", "-b", branch], root)
    else:
        branch = current   # 다시 시도하는 경우 같은 브랜치 사용
    _commit_all(root, title, paths)
    _run(["git", "push", "-u", "origin", branch], root)
    if _quiet(["gh", "pr", "view", branch], root).returncode != 0:
        _run(["gh", "pr", "create", "--title", title, "--body-file", str(body_file.resolve()), "--head", branch], root)
