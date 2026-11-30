"""디자인 팀이 쓰는 기본 테마 (사람이 직접 다듬은 디자인)

작은 AI 모델이 CSS 를 처음부터 쓰면 디자인이 밋밋해지기 쉬워서,
보기 좋은 기본 테마를 미리 만들어 두고 디자인 팀은 '팔레트 고르기 + 약간의 보정' 만 합니다.

결과 사이트에 들어가는 파일:
  theme.css   기본 테마 (버튼·입력칸·목록·카드·표·빈 화면·휴대폰·다크 모드)
  design.css  디자인 팀이 이 사이트에 맞게 덧붙인 보정
"""
from __future__ import annotations

import re

# 이름: (설명, 밝은 화면 색, 어두운 화면 색)
PALETTES = {
    "coral":  ("따뜻하고 친근한 분홍·산호색 (일상, 메모, 할 일, 기록)",
               {"bg": "#fbf6f3", "accent": "#e0567a", "accent-hover": "#c9446a", "accent-soft": "#fde4ec"},
               {"bg": "#16121a", "accent": "#f2789a", "accent-hover": "#f591ad", "accent-soft": "#3b2130"}),
    "ocean":  ("차분하고 믿음직한 파랑 (공부, 업무, 정보, 계산기)",
               {"bg": "#f3f6fb", "accent": "#2f6fed", "accent-hover": "#2459c8", "accent-soft": "#e2ebfd"},
               {"bg": "#0f141c", "accent": "#5b8ff5", "accent-hover": "#7aa6f7", "accent-soft": "#1c2a45"}),
    "forest": ("편안한 초록 (건강, 습관, 운동, 가계부, 자연)",
               {"bg": "#f3f8f4", "accent": "#1f9d6a", "accent-hover": "#17815a", "accent-soft": "#dcf3e8"},
               {"bg": "#0f1713", "accent": "#3cc58c", "accent-hover": "#5ad3a0", "accent-soft": "#173527"}),
    "sunset": ("활기찬 주황 (게임, 퀴즈, 음식, 이벤트)",
               {"bg": "#fdf6ef", "accent": "#ea7a1a", "accent-hover": "#cc6511", "accent-soft": "#fde7d2"},
               {"bg": "#1a140e", "accent": "#f59a4a", "accent-hover": "#f7ae6b", "accent-soft": "#3d2714"}),
    "grape":  ("세련된 보라 (창작, 음악, 일기, 감성)",
               {"bg": "#f6f4fd", "accent": "#7356f0", "accent-hover": "#5d42d6", "accent-soft": "#e9e4fd"},
               {"bg": "#13111c", "accent": "#9a84f7", "accent-hover": "#ad9bf8", "accent-soft": "#2a2349"}),
    "ink":    ("깔끔한 무채색 + 진한 남색 (포트폴리오, 문서, 미니멀)",
               {"bg": "#f6f6f4", "accent": "#23324a", "accent-hover": "#16213a", "accent-soft": "#e3e6ec"},
               {"bg": "#111214", "accent": "#c9d3e6", "accent-hover": "#e0e6f2", "accent-soft": "#262b35"}),
}
DEFAULT_PALETTE = "coral"

BASE_CSS = """/* ===== 기본 테마 (AI 개발팀 디자인 팀) — 깔끔한 모던 앱 =====
   색은 맨 위 변수만 바꾸면 전체가 바뀌어요. */
:root {
  --bg: {bg}; --surface: #ffffff; --ink: #16181d; --muted: #6b7280; --line: #ebe7e3; --field: #f7f5f3;
  --accent: {accent}; --accent-hover: {accent-hover}; --accent-soft: {accent-soft}; --accent-ink: #ffffff;
  --danger: #e5484d; --danger-soft: #fdecec;
  --radius: 20px; --radius-sm: 12px;
  --shadow: 0 1px 2px rgba(16, 18, 27, .04), 0 12px 32px -8px rgba(16, 18, 27, .10);
  --font: "Pretendard", "Apple SD Gothic Neo", "Malgun Gothic", system-ui, -apple-system, "Segoe UI", sans-serif;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: {dark-bg}; --surface: #1b1d23; --ink: #eef0f4; --muted: #9aa1ad; --line: #2b2f38; --field: #23262d;
    --accent: {dark-accent}; --accent-hover: {dark-accent-hover}; --accent-soft: {dark-accent-soft}; --accent-ink: #111214;
    --danger: #f2777a; --danger-soft: #3a1d1f;
    --shadow: 0 1px 2px rgba(0, 0, 0, .4), 0 12px 32px -8px rgba(0, 0, 0, .5);
  }
}
*, *::before, *::after { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body {
  margin: 0 auto; max-width: 640px; padding: 56px 20px 80px; min-height: 100vh;
  background: radial-gradient(1200px 400px at 50% -120px, var(--accent-soft), transparent 70%), var(--bg);
  color: var(--ink); font: 16px/1.6 var(--font); -webkit-font-smoothing: antialiased;
}
/* ── 글자 ── */
h1, h2, h3, h4 { color: var(--ink); font-family: var(--font); }
h1 { font-size: clamp(28px, 7vw, 36px); line-height: 1.15; letter-spacing: -0.03em; margin: 0 0 6px; font-weight: 800; }
h1 + p, header p { color: var(--muted); margin: 0 0 28px; }
h2 { font-size: 15px; font-weight: 700; color: var(--muted); letter-spacing: 0; margin: 28px 0 10px; }
h3 { font-size: 17px; margin: 18px 0 8px; }
p { margin: 0 0 12px; }
a { color: var(--accent); text-underline-offset: 3px; }
header { margin-bottom: 24px; }
small, .muted, .hint { color: var(--muted); font-size: 14px; }
/* ── 카드: 본문 덩어리들은 흰 카드로 ── */
main, section, article, aside, .card, body > form, body > div > form, body > div > section {
  background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius);
  box-shadow: var(--shadow); padding: 22px; margin: 0 0 16px;
}
main > :first-child, section > :first-child, article > :first-child, .card > :first-child, form > :first-child { margin-top: 0; }
main section, main article, main aside, main form, section section, section form, .card .card, .card form {
  background: transparent; border: 0; box-shadow: none; padding: 0; margin: 0 0 16px;
}
/* ── 입력 폼: 라벨은 위, 칸은 넓게, 버튼은 끝에 ── */
form { display: grid; grid-template-columns: 1fr; gap: 6px 10px; }
form label { margin-top: 8px; }
form > label + input, form > label + select, form > label + textarea { margin-top: -2px; }
form > button, form > input[type=submit] { margin-top: 12px; }
label { font-weight: 600; font-size: 13px; color: var(--muted); }
input, select, textarea {
  width: 100%; font: inherit; color: inherit; background: var(--field); border: 1.5px solid transparent;
  border-radius: var(--radius-sm); min-height: 48px; padding: 11px 14px; outline: none;
  transition: border-color .15s, box-shadow .15s, background .15s; appearance: none; -webkit-appearance: none;
}
select {
  padding-right: 40px; cursor: pointer;
  background-image: linear-gradient(45deg, transparent 50%, var(--muted) 50%), linear-gradient(135deg, var(--muted) 50%, transparent 50%);
  background-position: calc(100% - 20px) 50%, calc(100% - 15px) 50%; background-size: 5px 5px; background-repeat: no-repeat;
}
textarea { min-height: 110px; resize: vertical; }
input::placeholder, textarea::placeholder { color: var(--muted); opacity: .75; }
input:hover, select:hover, textarea:hover { border-color: var(--line); }
input:focus, select:focus, textarea:focus { border-color: var(--accent); background-color: var(--surface); box-shadow: 0 0 0 4px var(--accent-soft); }
input[type=checkbox], input[type=radio] {
  width: 22px; height: 22px; min-height: 0; padding: 0; flex: none; cursor: pointer; appearance: auto; -webkit-appearance: auto;
  accent-color: var(--accent);
}
input[type=range] { accent-color: var(--accent); padding: 0; background: none; }
/* ── 버튼 ── */
button, input[type=button], input[type=submit], .button {
  font: inherit; font-size: 15px; font-weight: 700; min-height: 48px; padding: 11px 20px; border-radius: var(--radius-sm);
  border: 0; background: var(--accent); color: var(--accent-ink); cursor: pointer; width: auto;
  box-shadow: 0 6px 16px -6px var(--accent); transition: background .15s, transform .08s, box-shadow .15s;
}
form > button, form > input[type=submit] { width: 100%; }
button:hover, input[type=button]:hover, input[type=submit]:hover { background: var(--accent-hover); }
button:active { transform: scale(.98); box-shadow: none; }
button:focus-visible, a:focus-visible { outline: 3px solid var(--accent); outline-offset: 2px; }
button:disabled { opacity: .45; cursor: not-allowed; }
/* 목록·표 안의 작은 버튼(삭제 등)은 조용하게 */
li button, td button, button.secondary, button[class*=delete], button[class*=remove], button[class*=del-], button[class*=edit] {
  width: auto; background: transparent; color: var(--muted); border: 1.5px solid var(--line); box-shadow: none;
  min-height: 34px; padding: 4px 12px; font-size: 13px; font-weight: 600; border-radius: 999px; flex: none;
}
li button:hover, td button:hover, button[class*=delete]:hover, button[class*=remove]:hover {
  color: var(--danger); border-color: var(--danger); background: var(--danger-soft);
}
/* ── 목록: 한 줄 한 줄이 카드 ── */
ul, ol { list-style: none; padding: 0; margin: 8px 0 0; display: grid; gap: 8px; }
li {
  display: flex; align-items: center; gap: 12px; padding: 14px 16px; margin: 0;
  background: var(--surface); border: 1px solid var(--line); border-radius: 14px; font-weight: 500;
  transition: border-color .15s, box-shadow .15s, transform .15s;
}
li:hover { border-color: var(--accent-soft); box-shadow: var(--shadow); }
li > span, li > label, li > p { flex: 1; margin: 0; overflow-wrap: anywhere; }
li > button:first-of-type { margin-left: auto; }
.done, .completed, .checked, li.done span, li.completed span { color: var(--muted); text-decoration: line-through; }
ul:empty::after, ol:empty::after {
  content: "아직 아무것도 없어요. 위에서 추가해 보세요 ✨"; display: block; text-align: center;
  color: var(--muted); padding: 32px 16px; border: 1.5px dashed var(--line); border-radius: 14px; font-weight: 400;
}
/* ── 표 ── */
table { width: 100%; border-collapse: separate; border-spacing: 0; background: var(--surface);
  border: 1px solid var(--line); border-radius: 14px; overflow: hidden; }
th, td { padding: 12px 14px; text-align: left; border-bottom: 1px solid var(--line); }
th { font-size: 12px; color: var(--muted); font-weight: 700; background: var(--field); }
tr:last-child td { border-bottom: 0; }
td { font-variant-numeric: tabular-nums; }
/* ── 기타 ── */
body > div:not(:empty) { margin-bottom: 16px; }
hr { border: 0; border-top: 1px solid var(--line); margin: 24px 0; }
footer { color: var(--muted); font-size: 13px; text-align: center; margin-top: 40px; }
img { max-width: 100%; height: auto; border-radius: 14px; }
::selection { background: var(--accent-soft); }
@media (max-width: 600px) {
  body { padding: 32px 16px 64px; }
  main, section, article, aside, .card, body > form, body > div > form { padding: 18px; }
}
@media (prefers-reduced-motion: reduce) { * { transition: none !important; animation: none !important; } }
"""


def build(palette: str) -> str:
    name = palette if palette in PALETTES else DEFAULT_PALETTE
    _, light, dark = PALETTES[name]
    css = BASE_CSS
    for k, v in light.items():
        css = css.replace("{" + k + "}", v)
    for k, v in dark.items():
        css = css.replace("{dark-" + k + "}", v)
    return css


def palette_menu() -> str:
    return "\n".join(f"- {k}: {v[0]}" for k, v in PALETTES.items())


BLOCKED_SELECTORS = re.compile(r"^\s*(html|body|:root|\*)\b", re.I)


def clean_extra(css: str) -> str:
    """디자인 팀 보정 CSS 에서 위험하거나 전체를 망칠 수 있는 부분을 뺍니다."""
    css = re.sub(r"@import[^;]*;", "", css, flags=re.I)
    css = re.sub(r"url\(\s*['\"]?(https?:)?//[^)]*\)", "none", css, flags=re.I)  # 외부 주소 금지
    out = []
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
        sel, body = m.group(1).strip(), m.group(2).strip()
        if not sel or sel.startswith("@") or BLOCKED_SELECTORS.match(sel):
            continue   # body·html 같은 전체 규칙은 기본 테마가 담당
        out.append(f"{sel} {{ {body} }}")
    return "\n".join(out[:80])


# 개발 팀 CSS 에서 남길 속성: '배치' 에 관한 것만 (색·테두리·그림자·글꼴·여백은 테마가 담당)
LAYOUT_PROPS = re.compile(
    r"^(display|flex(-\w+)?|grid(-\w+)?|gap|row-gap|column-gap|align-\w+|justify-\w+|place-\w+|order|"
    r"position|top|right|bottom|left|inset|z-index|overflow(-\w)?|visibility|opacity|cursor|float|clear|"
    r"text-align|white-space|text-decoration(-\w+)?|aspect-ratio|object-fit|transform|content|"
    r"width|min-width|max-width|height|min-height|max-height|list-style(-\w+)?)$", re.I)
# 테마가 통째로 맡는 기본 태그들 (이것만 가리키는 규칙은 지움)
BASE_TAGS = {"html", "body", "h1", "h2", "h3", "h4", "h5", "h6", "p", "a", "button", "input", "select", "textarea",
             "form", "label", "ul", "ol", "li", "table", "th", "td", "tr", "header", "footer", "main", "section",
             "article", "aside", "nav", "hr", "small", "span", "div", "img"}
CONTROL_TAGS = re.compile(r"\b(input|select|textarea|button)\b|#\w*(btn|button|input)\b|\.\w*(btn|button|input)\b", re.I)


def _only_base_tags(selector: str) -> bool:
    words = re.findall(r"[A-Za-z][\w-]*|[#.][\w-]+|:[\w-]+(?:\([^)]*\))?", selector)
    return all(w.lower() in BASE_TAGS or w.startswith(":") for w in words) and bool(words)


def form_selectors(html: str) -> set[str]:
    """HTML 에서 form 태그의 #id 와 .class 를 모읍니다 (폼 배치는 테마가 맡음)."""
    out = set()
    for tag in re.findall(r"<form\b[^>]*>", html, re.I):
        m = re.search(r"""\bid\s*=\s*["']([^"']+)""", tag)
        if m:
            out.add("#" + m.group(1))
        m = re.search(r"""\bclass\s*=\s*["']([^"']+)""", tag)
        if m:
            out.update("." + c for c in m.group(1).split())
    return out


def tidy_dev_css(css: str, forms: set[str] | None = None) -> str:
    """개발 팀 CSS 를 정리: 기본 태그 규칙은 지우고, 나머지 규칙은 '배치' 속성만 남김.
    (예: '#taskList li { background:#eee; border-left:5px solid blue; display:flex }' → '{ display:flex }')"""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    out = []

    def rules(text: str, indent: str = "") -> None:
        pos = 0
        while True:
            m = re.search(r"([^{}]+)\{", text[pos:])
            if not m:
                return
            sel = m.group(1).strip()
            start = pos + m.end()
            depth, i = 1, start
            while i < len(text) and depth:
                depth += {"{": 1, "}": -1}.get(text[i], 0)
                i += 1
            inner = text[start:i - 1]
            pos = i
            if sel.startswith("@media"):
                out.append(f"{indent}{sel} {{")
                rules(inner, indent + "  ")
                out.append(f"{indent}}}")
                continue
            if sel.startswith("@") or _only_base_tags(sel):
                continue
            # 폼 자체를 가리키는 규칙 (예: #entryForm { display:flex }) 은 지움 — 폼 배치는 테마가 맡음
            if forms and any(re.search(re.escape(f) + r"(?![\w-])\s*(,|$)", part.strip())
                             for part in sel.split(",") for f in forms):
                continue
            keep = []
            for decl in inner.split(";"):
                if ":" not in decl:
                    continue
                prop, val = (x.strip() for x in decl.split(":", 1))
                if not LAYOUT_PROPS.match(prop):
                    continue
                if prop.lower() in ("width", "height", "min-height") and CONTROL_TAGS.search(sel):
                    continue    # 버튼·입력칸 크기는 테마가 정함
                keep.append(f"{prop}: {val}")
            if keep:
                out.append(f"{indent}{sel} {{ " + "; ".join(keep) + "; }")

    rules(css)
    # 빈 @media 블록 정리
    text = "\n".join(out)
    text = re.sub(r"@media[^{]+\{\s*\}", "", text)
    return "/* 개발 팀 CSS — 배치만 남겼어요 (색·글꼴·모양은 theme.css) */\n" + text.strip() + "\n"


def link_styles(html: str) -> str:
    """index.html 에 theme.css · design.css 연결 (기존 style.css 뒤에) + 휴대폰 화면 설정."""
    if "theme.css" in html and "design.css" in html:
        return html
    tags = '<link rel="stylesheet" href="theme.css">\n<link rel="stylesheet" href="design.css">\n'
    if not re.search(r"<meta[^>]+name=[\"']viewport", html, re.I):
        tags = '<meta name="viewport" content="width=device-width, initial-scale=1">\n' + tags
    m = re.search(r"</head>", html, re.I)
    if m:
        return html[:m.start()] + tags + html[m.start():]
    m = re.search(r"<body[^>]*>", html, re.I)
    return (html[:m.start()] + tags + html[m.start():]) if m else tags + html


def apply(files: dict[str, str], palette: str, extra_css: str, palette_note: str = "") -> dict[str, str]:
    """바뀐 파일들 {경로: 내용} 을 돌려줍니다."""
    out = {
        "theme.css": build(palette),
        "design.css": f"/* 디자인 팀 보정 — 팔레트: {palette} {palette_note} */\n" + clean_extra(extra_css) + "\n",
    }
    if "index.html" in files:
        out["index.html"] = link_styles(files["index.html"])
    forms = set()
    for path, body in files.items():
        if path.endswith((".html", ".htm")):
            forms |= form_selectors(body)
    for path, body in files.items():           # 개발 팀이 만든 CSS 정리
        if path.endswith(".css") and path not in ("theme.css", "design.css"):
            out[path] = tidy_dev_css(body, forms)
    return out
