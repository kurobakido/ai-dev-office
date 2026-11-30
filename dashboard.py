"""사무실 화면을 띄우는 작은 웹서버.

- 내 컴퓨터 안(127.0.0.1)에서만 열립니다.
- 보여주는 것: 사무실 화면(/), 진행 상황(/status)
- 받는 것: 입력창에 적은 답(/answer)
  다른 웹사이트가 몰래 답을 보내지 못하도록, 실행할 때마다 새로 만든
  비밀 토큰을 화면에 심어 두고 그 토큰이 맞는 요청만 받습니다.
"""
from __future__ import annotations

import io
import json
import re
import os
import secrets
import subprocess
import sys
import threading
import webbrowser
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote

import status

# .exe 로 실행 중이면 exe 안에 같이 묶인 office.html 을 씀
_BASE = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
HTML_FILE = _BASE / "office.html"
PORT = int(os.getenv("AGENT_DASHBOARD_PORT", "8765"))
TOKEN = secrets.token_urlsafe(24)
ALLOWED_HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
# 결과 웹사이트는 다른 포트(다른 출처)에서 보여줘서, 사이트 코드가 사무실 화면의 토큰에 손대지 못하게 함
PREVIEW_PORT = PORT + 1
PREVIEW_HOSTS = {f"127.0.0.1:{PREVIEW_PORT}", f"localhost:{PREVIEW_PORT}"}
_preview_server: ThreadingHTTPServer | None = None

# 브라우저 실행 검사용으로 결과 사이트에 몰래 끼워 넣는 스크립트
SMOKE_JS = """<script>
(function () {
  var ID = __ID__, errs = [];
  function add(m) { if (errs.length < 20) errs.push(String(m).slice(0, 300)); }
  window.addEventListener("error", function (e) {
    var t = e.target;
    if (t && t !== window && (t.src || t.href)) add("파일을 불러오지 못했어요: " + (t.src || t.href).split("/").pop());
    else add((e.message || "에러") + (e.filename ? " (" + e.filename.split("/").pop().split("?")[0] + ":" + e.lineno + ")" : ""));
  }, true);
  window.addEventListener("unhandledrejection", function (e) { add("Promise 에러: " + ((e.reason && e.reason.message) || e.reason)); });
  var mem = {}, fake = { getItem: function (k) { return k in mem ? mem[k] : null; }, setItem: function (k, v) { mem[k] = String(v); },
    removeItem: function (k) { delete mem[k]; }, clear: function () { mem = {}; }, key: function (i) { return Object.keys(mem)[i] || null; },
    get length() { return Object.keys(mem).length; } };
  ["localStorage", "sessionStorage"].forEach(function (n) {
    try { window[n].getItem("x"); } catch (_) { try { Object.defineProperty(window, n, { configurable: true, get: function () { return fake; } }); } catch (__) {} }
  });
  window.alert = function () {}; window.confirm = function () { return true; }; window.prompt = function () { return "테스트"; };
  function fill(form) {
    form.querySelectorAll("input, select, textarea").forEach(function (el) {
      try {
        var t = (el.type || "").toLowerCase();
        if (el.tagName === "SELECT") { if (el.options.length > 1) el.selectedIndex = 1; }
        else if (t === "number" || t === "range") el.value = el.min && Number(el.min) > 0 ? el.min : "3";
        else if (t === "date") el.value = "2030-01-01";
        else if (t === "time") el.value = "09:00";
        else if (t === "datetime-local") el.value = "2030-01-01T09:00";
        else if (t === "email") el.value = "test@example.com";
        else if (t === "url") el.value = "https://example.com";
        else if (["checkbox", "radio", "hidden", "submit", "button", "file", "color", "reset"].indexOf(t) < 0) el.value = "테스트 항목";
        el.dispatchEvent(new Event("input", { bubbles: true }));
        el.dispatchEvent(new Event("change", { bubbles: true }));
      } catch (e) {}
    });
  }
  function snap() { return document.body ? document.body.innerHTML.length + "|" + document.body.innerText : ""; }
  function finish() {
    // 1) 사용자처럼 폼을 채워서 제출해 보고, 화면이 바뀌는지 확인
    var forms = document.querySelectorAll("form"), tried = 0, noChange = [];
    for (var f = 0; f < forms.length && f < 5; f++) {
      var form = forms[f];
      fill(form);
      var before = snap();
      try { form.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true })); tried++; }
      catch (e) { add("폼 제출 에러: " + e.message); }
      if (snap() === before) noChange.push(form.id ? "#" + form.id : (f + 1) + "번째 폼");
    }
    // 2) 버튼도 한 번씩 눌러 보기
    var clicked = 0, els = document.querySelectorAll("button:not([type=submit]), [role=button], input[type=button], a[href^='#']");
    for (var i = 0; i < els.length && i < 30; i++) { try { els[i].click(); clicked++; } catch (e) { add("버튼 클릭 에러: " + e.message); } }
    setTimeout(function () {
      parent.postMessage({ __smoke: ID, errors: errs, title: document.title,
        text: ((document.body && document.body.innerText) || "").trim().length, clicked: clicked,
        forms: tried, noChange: noChange }, "*");
    }, 700);
  }
  window.addEventListener("load", function () { setTimeout(finish, 600); });
})();
</script>"""

PREVIEW_TYPES = {".html": "text/html; charset=utf-8", ".htm": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
                 ".js": "text/javascript; charset=utf-8", ".json": "application/json", ".svg": "image/svg+xml",
                 ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif",
                 ".webp": "image/webp", ".ico": "image/x-icon", ".txt": "text/plain; charset=utf-8", ".md": "text/plain; charset=utf-8"}


class _PreviewHandler(BaseHTTPRequestHandler):
    """결과 웹사이트 파일만 보여주는 서버 (읽기 전용, 결과 폴더 밖은 못 읽음)"""

    def do_GET(self):
        if self.headers.get("Host", "") not in PREVIEW_HOSTS:
            return self._plain(403, "forbidden")
        project = status.result_dirs.get("project")
        if not project:
            return self._plain(404, "아직 결과물이 없어요")
        path, _, query = self.path.partition("?")
        rel = unquote(path).lstrip("/") or "index.html"
        root = project.resolve()
        target = (root / rel).resolve()
        if root not in target.parents and target != root or ".git" in target.parts:
            return self._plain(403, "forbidden")
        if target.is_dir():
            target = target / "index.html"
        if not target.is_file():
            return self._plain(404, "파일이 없어요: " + rel)
        body = target.read_bytes()
        ctype = PREVIEW_TYPES.get(target.suffix.lower(), "application/octet-stream")
        smoke = parse_qs(query).get("smoke", [""])[0]
        if smoke.isdigit() and target.suffix.lower() in (".html", ".htm"):
            html = body.decode("utf-8", "replace")
            inject = SMOKE_JS.replace("__ID__", smoke)
            m = re.search(r"<head[^>]*>", html, re.I)
            html = html[:m.end()] + inject + html[m.end():] if m else inject + html
            body = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _plain(self, code: int, text: str) -> None:
        b = text.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def log_message(self, *_):
        pass
MAX_BODY = 10_000
_server: ThreadingHTTPServer | None = None


class _Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, data: dict) -> None:
        self._send(code, json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _host_ok(self) -> bool:
        # 다른 주소로 위장해 들어오는 요청(DNS 리바인딩) 막기
        return self.headers.get("Host", "") in ALLOWED_HOSTS

    def do_GET(self):
        if not self._host_ok():
            return self._send(403, b"forbidden", "text/plain")
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            html = HTML_FILE.read_text(encoding="utf-8").replace("__TOKEN__", TOKEN)
            self._send(200, html.encode("utf-8"), "text/html; charset=utf-8")
        elif path == "/status":
            self._json(200, status.snapshot())
        else:
            self._send(404, b"not found", "text/plain")

    def do_POST(self):
        if not self._host_ok() or self.path not in ("/answer", "/download", "/open-folder", "/smoke"):
            return self._send(403, b"forbidden", "text/plain")
        if not secrets.compare_digest(self.headers.get("X-Token", ""), TOKEN):
            return self._send(403, b"bad token", "text/plain")
        if self.path == "/download":
            return self._download()
        if self.path == "/open-folder":
            return self._open_folder()
        if self.path == "/smoke":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                data = json.loads(self.rfile.read(min(length, 100_000)))
                ok = status.smoke_result(int(data["id"]), dict(data["result"]))
            except (ValueError, KeyError, TypeError):
                return self._json(400, {"ok": False})
            return self._json(200 if ok else 409, {"ok": ok})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_BODY:
                raise ValueError("size")
            data = json.loads(self.rfile.read(length))
            qid, value = int(data["id"]), str(data["value"])[:2000]
        except (ValueError, KeyError, TypeError):
            return self._json(400, {"ok": False, "error": "잘못된 요청"})
        if status.submit(qid, value):
            self._json(200, {"ok": True})
        else:
            self._json(409, {"ok": False, "error": "지금 기다리는 질문이 아니에요"})

    def _download(self) -> None:
        """이번 결과물 + 보고서를 zip 하나로 보냅니다. (정해진 폴더만, 다른 경로는 못 받음)"""
        project = status.result_dirs.get("project")
        if not project or not project.exists():
            return self._json(404, {"ok": False, "error": "아직 결과물이 없어요"})
        name = status.result_dirs["name"]
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for folder, prefix in ((project, name), (status.result_dirs["reports"], f"{name}/보고서")):
                for f in sorted(folder.rglob("*")):
                    rel = f.relative_to(folder)
                    if not f.is_file() or ".git" in rel.parts:
                        continue
                    arc = f"{prefix}/{rel.as_posix()}"
                    if f.suffix in (".sh", ".command"):  # 맥/리눅스에서 더블클릭 실행되게 권한 표시
                        info = zipfile.ZipInfo(arc)
                        info.external_attr = 0o100755 << 16
                        info.compress_type = zipfile.ZIP_DEFLATED
                        z.writestr(info, f.read_bytes())
                    else:
                        z.write(f, arc)
        self.send_response(200)
        self.send_header("Content-Type", "application/zip")
        self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(name)}.zip")
        self.send_header("Content-Length", str(buf.tell()))
        self.end_headers()
        self.wfile.write(buf.getvalue())

    def _open_folder(self) -> None:
        """결과물 폴더를 탐색기(맥은 Finder)로 엽니다."""
        project = status.result_dirs.get("project")
        if not project or not project.exists():
            return self._json(404, {"ok": False, "error": "아직 결과물이 없어요"})
        path = str(project.resolve())
        try:
            if os.name == "nt":
                os.startfile(path)  # noqa
            elif sys.platform == "darwin":
                subprocess.Popen(["open", path])
            else:
                subprocess.Popen(["xdg-open", path])
        except OSError as e:
            return self._json(500, {"ok": False, "error": str(e)})
        self._json(200, {"ok": True})

    def log_message(self, *_):  # 터미널에 접속 기록을 찍지 않음
        pass


def _open_window(url: str) -> None:
    """윈도우에서는 Edge 의 앱 모드(주소창 없는 창)로 열어 앱처럼 보이게 합니다."""
    if os.name == "nt":
        try:
            r = subprocess.run(["cmd", "/c", "start", "", "msedge", f"--app={url}", "--window-size=1200,900"],
                               capture_output=True, timeout=10)
            if r.returncode == 0:
                return
        except (OSError, subprocess.SubprocessError):
            pass
    webbrowser.open(url)


def start() -> str | None:
    """서버를 켜고 브라우저를 엽니다. 끄라고 했거나 실패하면 None (그때는 터미널로 입력)."""
    global _server
    if os.getenv("AGENT_DASHBOARD", "1") == "0":
        return None
    try:
        _server = ThreadingHTTPServer(("127.0.0.1", PORT), _Handler)
    except OSError:
        return None  # 포트가 이미 쓰이는 중
    threading.Thread(target=_server.serve_forever, daemon=True).start()
    global _preview_server
    try:
        _preview_server = ThreadingHTTPServer(("127.0.0.1", PREVIEW_PORT), _PreviewHandler)
        threading.Thread(target=_preview_server.serve_forever, daemon=True).start()
        status.set_preview(f"http://127.0.0.1:{PREVIEW_PORT}/")
    except OSError:
        _preview_server = None  # 미리보기 포트가 쓰이는 중이면 미리보기만 빠짐
    url = f"http://127.0.0.1:{PORT}/"
    status.web_input = True
    _open_window(url)
    return url


def hold() -> None:
    """프로그램이 끝나도 사무실 화면을 볼 수 있게 Enter 를 기다립니다."""
    status.stop()
    if _server is not None:
        try:
            input("\n  사무실 화면에서 결과물을 다운로드할 수 있어요. 다 받았으면 Enter 를 누르세요. ")
        except (EOFError, KeyboardInterrupt):
            pass
        _server.shutdown()
        if _preview_server is not None:
            _preview_server.shutdown()
