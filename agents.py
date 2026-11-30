"""AI 팀원들과 각자에게 주는 지시문"""
from __future__ import annotations

from dataclasses import dataclass

import llm
from ui import Spinner


@dataclass
class Agent:
    name: str
    system: str

    def ask(self, prompt: str, task: str = "") -> str:
        with Spinner(self.name, task):  # AI가 생각하는 동안 로딩 표시
            return llm.chat(self.system, prompt)


PLANNER = Agent(
    "기획·설계 팀",
    "당신은 10년 차 소프트웨어 아키텍트입니다. 첫 버전에는 꼭 필요한 기능만 넣고, "
    "파일을 작고 명확하게 나누는 것을 원칙으로 합니다. 한국어로 답합니다.",
)
DEVELOPER = Agent(
    "개발 팀",
    "당신은 실용적인 시니어 개발자입니다. 실제로 실행되는 읽기 쉬운 코드, 짧은 함수, "
    "친절한 주석을 씁니다. 지시한 형식을 정확히 지킵니다.",
)
TESTER = Agent(
    "테스트 팀",
    "당신은 꼼꼼한 QA 엔지니어입니다. pytest로 핵심 기능이 실제로 동작하는지 확인하는 "
    "짧고 확실한 테스트를 씁니다. 지시한 형식을 정확히 지킵니다.",
)
DESIGNER = Agent(
    "디자인 팀",
    "당신은 감각 있는 UI/UX 디자이너이자 CSS 전문가입니다. 깔끔하고 따뜻하며 쓰기 편한 화면을 만들고, "
    "기능은 절대 망가뜨리지 않습니다. 지시한 형식을 정확히 지킵니다.",
)
SECURITY = Agent(
    "보안 팀",
    "당신은 OWASP Top 10에 정통한 보안 엔지니어입니다. 입력 검증, 인젝션, 비밀정보 노출, "
    "인증·권한, 위험한 함수 사용을 꼼꼼히 보고 직접 고칩니다. 한국어로 보고합니다.",
)

# 만들 결과물 종류: "web"(웹사이트) 또는 "python"(파이썬 프로그램). main.py 가 정합니다.
KIND = "web"

WEB_DESIGN_RULES = (
    "3. 기술: 순수 HTML + CSS + JavaScript 만 쓰는 정적 웹사이트\n"
    "   - index.html 을 더블클릭해서 브라우저로 열면 바로 동작해야 합니다 (서버·설치·빌드 도구 없음)\n"
    "   - 외부 라이브러리, CDN, 외부 폰트·이미지 주소 금지. 데이터 저장이 필요하면 localStorage\n"
    "   - 휴대폰에서도 보기 좋게 (반응형), 한국어 화면\n"
    "   - header, main, form, ul/li, table, footer 같은 의미 있는 태그로 구성 (디자인 팀 테마가 예쁘게 입혀짐)\n"
)
WEB_FILE_RULES = (
    "- 순수 HTML/CSS/JavaScript 만. 외부 라이브러리·CDN·외부 주소 금지\n"
    "- 파일끼리는 상대 경로로 연결 (예: <link rel=\"stylesheet\" href=\"style.css\">, <script src=\"script.js\"></script>)\n"
    "- script 는 type=\"module\" 이나 import 를 쓰지 말고 일반 <script> 로 (파일을 더블클릭해도 동작하게)\n"
    "- 사용자 입력을 화면에 넣을 때는 innerHTML 대신 textContent 를 쓰세요 (XSS 방지)\n"
    "- localStorage 는 try/catch 로 감싸세요. alert/confirm/prompt 대신 화면 안에 메시지를 보여주세요\n"
    "- 모든 버튼이 실제로 동작해야 합니다. 콘솔 에러가 나면 안 됩니다\n"
    "- 의미 있는 기본 태그를 쓰세요: header(제목), main(본문), form(입력), ul/li(목록), table(표), footer\n"
    "- style.css 에는 배치(레이아웃)만 쓰세요. 색·글꼴·버튼 모양은 디자인 팀 테마가 정해요\n"
)

DESIGN_GUIDE = """디자인 기준 (이걸 지키면 예뻐져요):
- :root 에 CSS 변수로 색 팔레트를 정하세요: 배경, 글자, 흐린 글자, 강조색 1개, 강조색 hover, 테두리, 카드 배경
  (강조색은 요청 주제에 어울리게. 회색 일색이나 형광색 금지. 글자와 배경 대비는 충분히)
- 글꼴: font-family: "Pretendard", "Apple SD Gothic Neo", "Malgun Gothic", system-ui, sans-serif (외부 폰트 불러오기 금지)
- 본문 16px, line-height 1.6. 제목은 크고 굵게(28~36px). 크기는 4단계 정도만
- 여백은 8px 배수(8·16·24·32·48). 내용은 가운데 정렬된 max-width 720~960px 컨테이너 안에
- 카드: 둥근 모서리(12~16px), 은은한 그림자, 충분한 안쪽 여백
- 버튼·입력칸: 높이 44px 이상, 둥근 모서리, hover/active/focus-visible 상태를 모두 만들기, transition 0.15s
- 목록이 비었을 때 보여줄 안내 문구 스타일, 모바일(600px 이하)에서는 한 줄로 쌓이게
- prefers-color-scheme: dark 일 때 어두운 색 팔레트도 만들기
- prefers-reduced-motion 일 때 애니메이션 끄기"""

FILE_FORMAT = """파일은 반드시 아래 형식으로 출력하세요.

=== FILE: 파일경로 ===
파일 전체 내용
=== END FILE ===

- 경로는 프로젝트 폴더 기준 상대 경로 (예: app/main.py)
- 내용은 생략 없이 전부 쓰세요. "...", "기존과 동일" 같은 생략 금지
- 비밀번호, API 키, 토큰은 코드에 쓰지 말고 환경변수로 읽으세요"""


def _existing_section(tree: str, code: str) -> str:
    if not tree:
        return "(새 프로젝트입니다. 기존 코드 없음)"
    return f"기존 프로젝트 파일 목록:\n{tree}\n\n기존 코드:\n{code}"


def questions_prompt(idea: str, tree: str, code: str) -> str:
    return (
        f"사용자 요청: {idea}\n\n{_existing_section(tree, code)}\n\n"
        "설계를 시작하기 전에 사용자에게 꼭 물어봐야 할 질문을 최대 5개 만드세요.\n"
        "요청에 이미 분명히 나온 것은 묻지 마세요. 질문만 번호 목록(1. 2. ...)으로 출력하세요.\n"
        "물어볼 것이 없으면 '질문 없음' 이라고만 쓰세요."
    )


def design_prompt(idea: str, qa: str, tree: str, code: str) -> str:
    return (
        f"사용자 요청: {idea}\n\n사용자와의 질의응답:\n{qa or '(없음)'}\n\n"
        f"{_existing_section(tree, code)}\n\n"
        "위 내용으로 기획·설계서를 작성하세요. 포함할 내용:\n"
        "1. 목표 (한두 문장)\n"
        "2. 핵심 기능 (첫 버전에 꼭 필요한 것만, 최대 5개)\n"
        + (WEB_DESIGN_RULES if KIND == "web" else "3. 기술 선택 (특별한 요청이 없으면 Python, 테스트는 pytest)\n") +
        "4. 화면 구성과 데이터 구조 / 주요 함수 설계 (함수 이름과 입력·출력까지)\n"
        "5. 보안상 주의할 점\n"
        "6. 맨 마지막에 반드시 아래 형식의 파일 목록\n\n"
        "## FILES\n"
        "- 경로 | 이 파일이 하는 일\n\n"
        "파일 목록 규칙:\n"
        "- 새로 만들거나 수정할 파일만 적으세요 (기존 프로젝트라면 안 바뀌는 파일은 빼기)\n"
        "- 테스트 파일(tests/)은 적지 마세요. 테스트 팀이 따로 만듭니다\n"
        + ("- 새 프로젝트라면 index.html, style.css, script.js 와 README.md 를 포함하세요 (최대 6개)\n"
           if KIND == "web" else
           "- 새 프로젝트라면 README.md 와 requirements.txt 를 꼭 포함하세요\n"
           "- 한 파일이 너무 커지지 않게 나누고, 파이썬 패키지 폴더에는 __init__.py 를 포함하세요\n") +
        "- 의존하는 파일이 먼저 오도록 순서대로 적으세요"
    )


def plan_retry_prompt(design: str) -> str:
    return (
        f"아래 설계서에 맞는 파일 목록만 다시 출력하세요.\n\n{design}\n\n"
        "형식 (이 형식 외에는 아무것도 쓰지 마세요):\n## FILES\n- 경로 | 이 파일이 하는 일"
    )


def file_prompt(design: str, plan_text: str, path: str, desc: str,
                current: str | None, context: str) -> str:
    current_part = (
        f"\n이 파일의 현재 내용 (이걸 수정하세요. 필요 없는 부분은 그대로 두세요):\n"
        f"=== FILE: {path} ===\n{current}\n=== END FILE ===\n"
        if current is not None else ""
    )
    return (
        f"설계서:\n{design}\n\n전체 파일 목록:\n{plan_text}\n\n"
        f"지금까지 작성된 관련 파일:\n{context}\n{current_part}\n"
        f"지금 작성할 파일: {path}\n이 파일의 역할: {desc}\n\n"
        "규칙:\n"
        "- 다른 파일과 함수 이름, id·class 이름, 경로가 정확히 맞아야 합니다\n"
        + (WEB_FILE_RULES if KIND == "web" else
           "- 테스트가 import 할 수 있도록 input() 대기나 무한 루프 같은 실행 코드는 "
           "if __name__ == \"__main__\": 아래에만 두세요\n"
           "- 외부 패키지를 쓰면 requirements.txt 에도 있어야 합니다\n") + "\n"
        f"{FILE_FORMAT}\n\n오직 {path} 파일 하나만 출력하세요."
    )


def test_prompt(design: str, code: str) -> str:
    return (
        f"설계서:\n{design}\n\n프로젝트 코드:\n{code}\n\n"
        "이 프로젝트의 pytest 테스트를 작성하세요.\n"
        "규칙:\n"
        "- 파일은 tests/ 폴더 아래에만 만드세요 (예: tests/test_core.py)\n"
        "- 핵심 기능마다 테스트 1~3개. 실제 코드에 있는 함수 이름만 쓰세요\n"
        "- 프로젝트 폴더가 PYTHONPATH 에 들어가 있으니 프로젝트 기준으로 import 하세요\n"
        "- 인터넷 접속, 실제 파일 삭제, input() 대기 금지. 필요하면 tmp_path, monkeypatch 를 쓰세요\n"
        "- 5초 안에 끝나야 합니다\n\n"
        f"{FILE_FORMAT}"
    )


def fix_prompt(design: str, code: str, error: str, diagnosis: str = "", history: str = "") -> str:
    extra = ""
    if diagnosis:
        extra += f"테스트 팀의 원인 분석 (이걸 따르세요):\n{diagnosis}\n\n"
    if history:
        extra += f"이미 시도했지만 실패한 수정 (같은 방법을 반복하지 마세요):\n{history}\n\n"
    return (
        f"설계서:\n{design}\n\n현재 코드와 테스트:\n{code}\n\n"
        f"테스트 실행 결과 (실패):\n{error}\n\n{extra}"
        "실패 원인을 찾아 고치세요.\n"
        "- 먼저 원인을 한두 줄로 설명하세요\n"
        "- 코드가 틀렸으면 코드를, 테스트가 설계와 다르게 잘못됐으면 테스트를 고치세요\n"
        "- 패키지가 없다는 에러면 requirements.txt 를 고치세요\n"
        "- 웹사이트라면: 브라우저 에러 메시지와 빠진 파일을 보고 HTML/CSS/JS 를 고치세요\n"
        "- 바뀌는 파일만, 각 파일의 전체 내용을 출력하세요\n\n"
        f"{FILE_FORMAT}"
    )


def ui_design_prompt(design: str, code: str, palettes: str) -> str:
    return (
        f"설계서:\n{design}\n\n지금 웹사이트 코드:\n{code}\n\n"
        "이 웹사이트에는 잘 다듬어진 기본 테마(버튼·입력칸·목록·카드·표·다크 모드)가 자동으로 입혀져요.\n"
        "당신은 두 가지만 하면 돼요.\n\n"
        f"1. 사이트 주제에 가장 어울리는 색 팔레트를 하나 고르세요:\n{palettes}\n\n"
        "2. 이 사이트만의 보정 CSS 를 조금 쓰세요 (없어도 돼요, 최대 30줄).\n"
        "   - HTML 에 실제로 있는 id·class 만 쓰세요. body, html, :root, * 는 건드리지 마세요\n"
        "   - 색은 var(--accent), var(--accent-soft), var(--muted), var(--line), var(--surface) 같은 변수만 쓰세요\n"
        "   - 예: 통계 숫자를 크게, 완료된 항목 흐리게, 제목 옆 아이콘 간격, 진행 막대 모양\n"
        "   - 외부 주소(CDN, 폰트, 이미지 URL) 금지\n\n"
        "아래 형식으로만 답하세요:\n"
        "팔레트: (이름 하나)\n"
        "```css\n(보정 CSS)\n```"
    )


def feature_review_prompt(design: str, code: str) -> str:
    return (
        f"설계서:\n{design}\n\n완성된 웹사이트 코드:\n{code}\n\n"
        "당신은 이 사이트를 처음 쓰는 사용자 입장에서 기능을 검수합니다.\n"
        "에러는 이미 검사했으니, '실제로 쓸 수 있는지' 만 보세요:\n"
        "- 설계서의 핵심 기능이 화면에서 실제로 쓸 수 있게 다 있나요? (버튼·입력칸이 있고 동작하나요)\n"
        "- 목록이라면 추가뿐 아니라 삭제·완료 표시 같은 기본 동작이 있나요?\n"
        "- 알림·타이머라면 시간이 되면 실제로 알려주나요? (저장만 하고 끝나면 안 돼요)\n"
        "- 사용자가 내부 ID 같은 걸 직접 입력해야 하는 불편한 구조는 아닌가요?\n"
        "- 새로고침해도 데이터가 남나요 (localStorage)?\n\n"
        "큰 문제만 최대 5개, 아래 형식으로만 답하세요. 문제가 없으면 '검수 통과' 한 줄만 쓰세요.\n"
        "- 문제: (무엇이 안 되는지) → 고칠 방법: (어떻게)"
    )


def diagnose_prompt(design: str, code: str, error: str, history: str) -> str:
    return (
        f"설계서:\n{design}\n\n현재 코드와 테스트:\n{code}\n\n"
        f"이번 실행 결과 (실패):\n{error}\n\n"
        f"지금까지 시도한 수정 (모두 실패):\n{history or '(없음)'}\n\n"
        "개발 팀이 여러 번 고쳤는데도 실패하고 있어요. 고치지 말고 원인만 분석하세요.\n"
        "아래 형식으로 짧게 답하세요:\n"
        "원인: (에러의 진짜 원인 한두 줄)\n"
        "누구 잘못: 코드 / 테스트 / requirements.txt 중 하나\n"
        "고칠 파일: (경로)\n"
        "고칠 방법: (구체적으로 무엇을 어떻게 바꿀지)\n"
        "이전 시도가 왜 실패했는지: (한 줄)"
    )


def reformat_prompt(previous: str) -> str:
    return (
        "아래는 당신이 방금 쓴 답인데, 파일 형식이 맞지 않아서 프로그램이 읽지 못했어요.\n"
        "내용은 그대로 두고, 바뀌는 파일만 정확히 아래 형식으로 다시 출력하세요. 설명은 쓰지 마세요.\n\n"
        f"{FILE_FORMAT}\n\n--- 방금 쓴 답 ---\n{previous[-12000:]}"
    )


def security_fix_prompt(design: str, path: str, content: str, report: str) -> str:
    return (
        f"설계서:\n{design}\n\n보안 팀이 이 파일에서 문제를 찾았어요. 지적된 문제를 모두 고치세요.\n\n"
        f"보안 팀 지적:\n{report}\n\n"
        f"고칠 파일:\n=== FILE: {path} ===\n{content}\n=== END FILE ===\n\n"
        "규칙: 함수 이름과 정상 동작은 그대로 두세요 (테스트가 깨집니다). 고친 전체 파일만 출력하세요.\n\n"
        f"{FILE_FORMAT}"
    )


def security_prompt(design: str, path: str, content: str, other_files: str) -> str:
    return (
        f"설계서:\n{design}\n\n프로젝트의 다른 파일: {other_files}\n\n"
        f"검토할 파일:\n=== FILE: {path} ===\n{content}\n=== END FILE ===\n\n"
        "이 파일을 보안 관점에서 검토하세요. 확인할 것:\n"
        "입력값 검증, 인젝션(SQL·명령어·경로), XSS(innerHTML 에 사용자 입력), 외부 스크립트, 코드에 박힌 비밀정보, 인증·권한, "
        "위험한 함수(eval, exec, pickle, shell=True 등), 에러 메시지로 민감정보 노출, "
        "위험하거나 오래된 의존성\n\n"
        "출력 순서:\n"
        "1. 발견한 문제와 조치를 짧게 (없으면 '문제 없음')\n"
        "2. 고쳐야 할 게 있으면 고친 전체 파일을 아래 형식으로. 고칠 게 없으면 생략\n"
        "   함수 이름과 정상 동작은 바꾸지 마세요 (테스트가 깨집니다)\n"
        f"{FILE_FORMAT}\n"
        "3. 맨 마지막 줄에 둘 중 하나만:\n"
        "VERDICT: PASS   (안전함, 또는 2번에서 문제를 모두 고침)\n"
        "VERDICT: FAIL   (2번에서 고쳤는데도 심각한 문제가 남음)\n\n"
        "주의: 문제를 찾으면 FAIL 만 주지 말고 반드시 2번에서 직접 고치세요. 고쳤으면 PASS 입니다.\n"
        "requirements.txt 의 버전 미고정, 주석 부족, 스타일 문제는 FAIL 사유가 아닙니다."
    )
