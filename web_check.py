"""웹사이트 결과물 검사 (테스트 팀이 씀)

1. 정적 검사: index.html 이 있는지, 연결된 css/js/이미지 파일이 다 있는지,
   외부 주소를 쓰는지, JS 문법 오류 (컴퓨터에 node 가 있으면)
2. 브라우저 검사: 사무실 화면이 결과 사이트를 숨은 창에 실제로 띄워서
   에러가 나는지, 버튼을 눌러도 괜찮은지 확인 (dashboard.py + office.html 이 처리)
"""
from __future__ import annotations

import posixpath
import re
import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path

import status


class _Refs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs: list[tuple[str, str]] = []   # (태그, 주소)
        self.modules = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "script":
            if a.get("src"):
                self.refs.append(("script", a["src"]))
            if (a.get("type") or "").lower() == "module":
                self.modules += 1
        elif tag == "link" and "stylesheet" in (a.get("rel") or "").lower() and a.get("href"):
            self.refs.append(("link", a["href"]))
        elif tag in ("img", "audio", "video", "source") and a.get("src"):
            self.refs.append((tag, a["src"]))


JS_ID_REFS = re.compile(r"""(?:getElementById\(\s*['"]([\w-]+)['"]\s*\)|querySelector(?:All)?\(\s*['"]#([\w-]+)['"]\s*\))""")
ANY_ID = re.compile(r"""\bid\s*=\s*\\?['"]([\w-]+)\\?['"]|\.id\s*=\s*['"]([\w-]+)['"]|setAttribute\(\s*['"]id['"]\s*,\s*['"]([\w-]+)['"]""")


def missing_ids(files: dict[str, str]) -> list[str]:
    """JS 가 찾는 id 가 HTML(또는 JS 가 직접 만드는 요소)에 없으면 → 스크립트가 멈춤."""
    have = set()
    for p, body in files.items():
        if p.endswith((".html", ".htm", ".js")):
            for m in ANY_ID.finditer(body):
                have.add(next(g for g in m.groups() if g))
    problems = []
    for p, body in files.items():
        if not p.endswith(".js"):
            continue
        for m in JS_ID_REFS.finditer(body):
            i = m.group(1) or m.group(2)
            if i not in have:
                problems.append(f"{p}: HTML 에 id=\"{i}\" 인 요소가 없어요. 이대로면 스크립트가 여기서 멈춰서 사이트 전체가 동작하지 않아요. "
                                f"index.html 에 그 요소를 추가하거나 JS 를 고치세요.")
                have.add(i)   # 같은 id 는 한 번만 보고
    return problems


def static_check(root: Path, files: dict[str, str]) -> list[str]:
    problems: list[str] = []
    if "index.html" not in files:
        problems.append("index.html 이 없어요. 시작 화면인 index.html 을 만들어야 해요.")
    for path, body in files.items():
        if not path.endswith((".html", ".htm")):
            continue
        p = _Refs()
        try:
            p.feed(body)
        except Exception as e:  # noqa: BLE001 - 깨진 HTML 도 문제로 보고
            problems.append(f"{path}: HTML 을 읽을 수 없어요 ({e})")
            continue
        if p.modules:
            problems.append(f"{path}: <script type=\"module\"> 은 파일을 더블클릭해서 열면 동작하지 않아요. 일반 <script> 로 바꾸세요.")
        base = posixpath.dirname(path)
        for tag, url in p.refs:
            u = url.strip()
            if u.startswith(("http://", "https://", "//")):
                problems.append(f"{path}: 외부 주소를 쓰면 안 돼요 → {u}")
                continue
            if u.startswith(("data:", "#", "javascript:")) or not u:
                continue
            target = posixpath.normpath(posixpath.join(base, u.split("?")[0].split("#")[0]))
            if target not in files:
                problems.append(f"{path}: <{tag}> 가 가리키는 파일이 없어요 → {u}")
    problems += missing_ids(files)
    node = shutil.which("node")
    if node:
        for path in files:
            if path.endswith(".js") and (root / path).exists():
                r = subprocess.run([node, "--check", str(root / path)], capture_output=True, text=True, timeout=30)
                if r.returncode != 0:
                    msg = "\n".join(r.stderr.strip().splitlines()[:6])
                    problems.append(f"{path}: 자바스크립트 문법 오류\n{msg}")
    return problems


def run_checks(root: Path, files: dict[str, str]) -> tuple[bool, str]:
    """(통과 여부, 결과 설명)"""
    problems = static_check(root, files)
    notes: list[str] = []
    if status.web_input:  # 사무실 화면이 켜져 있으면 실제 브라우저에서 띄워 보기
        res = status.request_smoke()
        if res is None:
            notes.append("브라우저 실행 검사는 건너뛰었어요 (사무실 화면이 닫혀 있거나 응답이 없음).")
        else:
            problems += [f"브라우저 에러: {e}" for e in res.get("errors", [])]
            for f in res.get("noChange", []):
                problems.append(f"폼 {f} 에 값을 넣고 제출해도 화면에 아무 변화가 없어요. 제출하면 목록이 늘거나 "
                                f"'저장했어요' 같은 표시가 보여야 해요 (submit 이벤트 처리와 화면 갱신을 확인하세요).")
            if not res.get("text"):
                problems.append("화면에 글자가 하나도 없어요 (빈 페이지). index.html 과 스크립트를 확인하세요.")
            notes.append(f"브라우저에서 열어 봤어요: 제목 '{res.get('title', '')}', 폼 {res.get('forms', 0)}개 제출, "
                         f"버튼 {res.get('clicked', 0)}개 눌러 봄.")
    else:
        notes.append("사무실 화면이 꺼져 있어서 브라우저 실행 검사는 건너뛰었어요.")
    text = ("\n".join(f"- {p}" for p in problems) if problems else "문제 없음") + "\n" + "\n".join(notes)
    return not problems, text
