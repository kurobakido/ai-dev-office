"""AI 개발팀 v2 — 실행: python main.py

흐름
  1. 기획·설계 팀: 질문 → 사용자 답변 → 설계서 + 파일 목록
  2. 개발 팀: 파일을 하나씩 작성 (큰 프로그램도 가능)
  3. 테스트 팀: 테스트 작성 → 실행 → 실패하면 개발 팀이 고치고 다시 실행
  4. 보안 팀: 파일별 검토·수정 → 고친 게 있으면 테스트 다시
  5. 깃허브 업로드 팀: 비밀정보 검사 → 사용자 확인 → 업로드 (기존 저장소는 PR)
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import agents
import launchers
import dashboard
import status
import theme
import files as F
import llm
import publisher
import ui
import web_check
from tester import TestRunner

OUT = Path("output")
MAX_FIX_ROUNDS = int(os.getenv("AGENT_FIX_ROUNDS", "5"))
MAX_SECURITY_FIX = 2  # 보안 FAIL 일 때 고치고 다시 검사하는 횟수

STATUS_LABEL = {
    "PASS": ui.green("통과 ✔"),
    "FAIL": ui.red("실패 ✖"),
    "SKIPPED": ui.yellow("건너뜀"),
    "UNKNOWN": ui.yellow("판정 없음"),
}


# ── 1. 기획·설계 ────────────────────────────────────────
def plan(idea: str, existing: dict[str, str]) -> tuple[str, str, list[tuple[str, str]]]:
    tree = "\n".join(existing)
    code = F.bundle(existing, llm.CONTEXT_CHARS // 2) if existing else ""

    q_text = agents.PLANNER.ask(agents.questions_prompt(idea, tree, code), "질문 준비")
    questions = re.findall(r"^\s*\d+[.)]\s*(.+)$", q_text, re.MULTILINE)[:5]
    qa_lines = []
    if questions:
        print()
        ui.info("기획·설계 팀이 궁금한 게 있대요. " + ui.dim("(모르겠으면 그냥 Enter → 팀이 알아서 정해요)"))
        for i, q in enumerate(questions, 1):
            print(f"\n  {ui.blue(f'Q{i}.')} {q}")
            a = ui.answer(f"Q{i}. {q}") or "알아서 정해 주세요"
            qa_lines.append(f"Q: {q}\nA: {a}")
        print()
    qa = "\n".join(qa_lines)

    design = agents.PLANNER.ask(agents.design_prompt(idea, qa, tree, code), "설계서 작성")
    file_plan = F.parse_plan(design)
    if not file_plan:
        retry = agents.PLANNER.ask(agents.plan_retry_prompt(design), "파일 목록 다시 정리")
        file_plan = F.parse_plan(retry)
        design += "\n\n" + retry
    return qa, design, file_plan


# ── 2. 개발 (파일 하나씩) ─────────────────────────────────
def develop(design: str, file_plan, existing: dict[str, str], current: dict[str, str],
            changed: dict[str, str]) -> None:
    plan_text = "\n".join(f"- {p} | {d}" for p, d in file_plan)
    total = len(file_plan)
    for i, (path, desc) in enumerate(file_plan, 1):
        context = F.bundle(
            {p: c for p, c in current.items() if p != path},
            llm.CONTEXT_CHARS // 2,
            first=list(changed),  # 방금 만든 파일을 우선해서 보여줌
        )
        prompt = agents.file_prompt(design, plan_text, path, desc, existing.get(path), context)
        label = f"({i}/{total}) {path}"
        content = F.extract_one(agents.DEVELOPER.ask(prompt, label), path)
        if content is None:  # 형식을 어기면 한 번 더 시킴
            ui.warn("형식이 맞지 않아서 한 번 더 시킬게요.")
            content = F.extract_one(agents.DEVELOPER.ask(prompt, label + " 재시도"), path)
        if content is None:
            ui.warn(f"{path} 를 만들지 못했어요. 건너뜁니다.")
            continue
        current[path] = changed[path] = content


# ── 3. 테스트 + 수정 반복 ────────────────────────────────
def ask_for_files(prompt: str, label: str, current: dict[str, str]) -> dict[str, str]:
    """개발 팀에게 파일을 받습니다. 형식이 틀리면 느슨하게 찾아보고, 그래도 없으면 다시 정리시킵니다."""
    reply = agents.DEVELOPER.ask(prompt, label)
    files = F.parse_files(reply) or F.parse_loose(reply, list(current))
    for _ in range(2):
        if files:
            break
        ui.warn("형식이 맞지 않아서 다시 정리해 달라고 할게요.")
        reply = agents.DEVELOPER.ask(agents.reformat_prompt(reply), "형식 다시 맞추는 중")
        files = F.parse_files(reply) or F.parse_loose(reply, list(current))
    return files


def _key_error(output: str) -> str:
    """같은 에러가 반복되는지 보려고 핵심 한 줄을 뽑습니다."""
    lines = [l.strip() for l in output.splitlines() if l.strip()]
    for l in reversed(lines):
        if re.search(r"(Error|Exception|assert|FAILED)", l):
            return l[:200]
    return lines[-1][:200] if lines else ""


def python_tests(runner: TestRunner):
    """파이썬: 가상환경에서 pytest 실행. 거절하면 None."""
    def run_once(round_no: int):
        if runner.prepare():
            with ui.Spinner("테스트 팀", f"테스트 실행 {round_no + 1}회차"):
                return runner.run()
        if runner.install_error:              # 패키지 설치 실패 → 고칠 거리로 넘김
            err, runner.install_error = runner.install_error, None
            return False, err
        return None
    return run_once


MAX_REVIEWS = 2   # 기능 검수 횟수 (문제가 있으면 개발 팀이 보완 → 다시 검수)


def web_tests(root: Path, current: dict[str, str], design: str):
    """웹사이트: 빠진 파일·id·문법 검사 + 사무실 화면에서 실제로 써 보기 + 기능 검수"""
    state = {"reviews": 0}

    def run_once(round_no: int):
        with ui.Spinner("테스트 팀", f"브라우저 테스트 {round_no + 1}회차"):
            ok, out = web_check.run_checks(root, current)
        if not ok or state["reviews"] >= MAX_REVIEWS:
            return ok, out
        # 에러가 없으면: 설계서대로 '실제로 쓸 수 있는지' 기능 검수
        state["reviews"] += 1
        code = F.bundle({p: c for p, c in current.items() if p.endswith((".html", ".htm", ".js"))},
                        llm.CONTEXT_CHARS // 2, first=["index.html"])
        review = agents.TESTER.ask(agents.feature_review_prompt(design, code), f"기능 검수 {state['reviews']}차")
        issues = [l.strip() for l in review.splitlines() if l.strip().startswith(("-", "•", "*")) and "문제" in l]
        if not issues or "검수 통과" in review and not issues:
            ui.ok("기능 검수 통과!")
            return True, out + "\n기능 검수: 통과"
        ui.warn(f"기능 검수에서 빠진 기능 {len(issues)}개를 찾았어요 → 개발 팀이 보완할게요.")
        for l in issues[:5]:
            print(f"      {ui.dim(l[:100])}")
        return False, "기능 검수에서 찾은 문제 (실제로 쓸 수 있게 고치세요):\n" + "\n".join(issues[:5]) + "\n\n" + out
    return run_once


def test_and_fix(run_once, root: Path, design: str,
                 current: dict[str, str], changed: dict[str, str], log: list[str]) -> str:
    """테스트 → 실패하면 고치기를 반복합니다. 'PASS' / 'FAIL' / 'SKIPPED'"""
    history: list[str] = []
    for round_no in range(MAX_FIX_ROUNDS + 1):
        result = run_once(round_no)
        if result is None:
            log.append("테스트를 실행하지 않았어요 (사용자 거절).")
            return "SKIPPED"
        ok, output = result
        log.append(f"### 실행 {round_no + 1}회차: {'통과' if ok else '실패'}\n```\n{output}\n```")
        if ok:
            ui.ok(ui.green("모든 테스트 통과!"))
            return "PASS"
        if history:
            history[-1] += f" → 결과: 여전히 실패 ({_key_error(output)})"
        ui.error("테스트 실패")
        for l in [l for l in output.splitlines() if l.strip()][-3:]:
            print(f"      {ui.dim(l[:100])}")
        if round_no == MAX_FIX_ROUNDS:
            break

        code = F.bundle(current, llm.CONTEXT_CHARS // 2, first=list(changed))
        hist = "\n".join(history)
        diagnosis = ""
        if round_no >= 1:  # 두 번째 실패부터는 테스트 팀이 원인 분석 회의
            diagnosis = agents.TESTER.ask(agents.diagnose_prompt(design, code, output, hist), "원인 분석 회의")
            first = next((l for l in diagnosis.splitlines() if l.strip()), "")
            ui.info("테스트 팀 분석: " + first[:90])
            log.append(f"#### 원인 분석\n{diagnosis}")
        fixes = ask_for_files(agents.fix_prompt(design, code, output, diagnosis, hist),
                              f"고치는 중 ({round_no + 1}/{MAX_FIX_ROUNDS})", current)
        if not fixes:
            history.append(f"{round_no + 1}회차: 수정안을 형식에 맞게 못 냄")
            log.append("개발 팀이 수정안을 형식에 맞게 내지 못했어요. 다음 회차에 다시 시도해요.")
            ui.warn("이번 수정안은 못 읽었어요. 다음 회차에 다시 시도할게요.")
            continue
        ui.info("고친 파일: " + ", ".join(fixes))
        history.append(f"{round_no + 1}회차: {', '.join(fixes)} 수정")
        current.update(fixes)
        changed.update(fixes)
        F.write_files(root, fixes)
    return "FAIL"


def write_tests(root: Path, design: str, current: dict[str, str], changed: dict[str, str]) -> bool:
    code = F.bundle(current, llm.CONTEXT_CHARS // 2, first=list(changed))
    reply = agents.TESTER.ask(agents.test_prompt(design, code), "테스트 작성")
    tests = {p: c for p, c in F.parse_files(reply).items() if p.startswith("tests/")}
    if not tests:
        ui.warn("테스트 팀이 테스트 파일을 만들지 못했어요.")
        return False
    ui.info("테스트 파일: " + ", ".join(tests))
    current.update(tests)
    changed.update(tests)
    F.write_files(root, tests)
    return True


# ── 4. 보안 검토 (파일 하나씩, FAIL 이면 고치고 다시 검사) ─────────────
def _review(design: str, path: str, current: dict[str, str], label: str) -> tuple[str, str, str | None]:
    """(판정, 보고 요약, 고친 내용 또는 None)"""
    others = ", ".join(p for p in current if p != path)
    reply = agents.SECURITY.ask(agents.security_prompt(design, path, current[path], others), label)
    found = re.findall(r"VERDICT:\s*(PASS|FAIL)", reply, re.IGNORECASE)
    verdict = found[-1].upper() if found else "UNKNOWN"
    fixed = F.parse_files(reply) or F.parse_loose(reply, [path])
    new = fixed.get(path) or (next(iter(fixed.values())) if len(fixed) == 1 else None)
    summary = F.FILE_BLOCK.sub("(고친 코드 생략)", reply).strip()
    return verdict, summary, new


def security_review(root: Path, design: str, current: dict[str, str],
                    changed: dict[str, str]) -> tuple[str, str, bool]:
    """(판정, 보고서, 고친 파일이 있는지)"""
    report, verdicts, modified = [], [], False
    targets = [p for p in changed if not p.startswith("tests/")
               and p != ".gitignore" and not p.endswith((".md", ".bat", ".sh", ".command"))]
    for i, path in enumerate(targets, 1):
        label = f"({i}/{len(targets)}) {path}"
        verdict, summary, new = _review(design, path, current, label)
        notes = [f"1차 검토: {verdict}\n\n{summary}"]
        if new and new != current[path]:
            current[path] = changed[path] = new
            F.write_files(root, {path: new})
            modified = True
            ui.info(ui.magenta(f"보안 팀이 {path} 를 고쳤어요."))
        # FAIL 이면: 개발 팀이 지적 사항을 고치고 → 보안 팀이 다시 검사
        for attempt in range(1, MAX_SECURITY_FIX + 1):
            if verdict != "FAIL":
                break
            ui.warn(f"{path}: 보안 문제 → 개발 팀이 고치고 다시 검사할게요 ({attempt}/{MAX_SECURITY_FIX})")
            fixes = ask_for_files(agents.security_fix_prompt(design, path, current[path], summary),
                                  f"보안 지적 고치는 중 {path}", current)
            new = fixes.get(path) or (next(iter(fixes.values())) if len(fixes) == 1 else None)
            if new and new != current[path]:
                current[path] = changed[path] = new
                F.write_files(root, {path: new})
                modified = True
            verdict, summary, new = _review(design, path, current, f"다시 검사 {path}")
            if new and new != current[path]:
                current[path] = changed[path] = new
                F.write_files(root, {path: new})
                modified = True
            notes.append(f"{attempt + 1}차 검토 (수정 후): {verdict}\n\n{summary}")
        if verdict == "FAIL":
            ui.error(f"{path}: 고쳐 봤지만 심각한 문제가 남아 있어요.")
        elif len(notes) > 1:
            ui.ok(f"{path}: 고쳐서 보안 검사 통과!")
        verdicts.append(verdict)
        report.append(f"## {path} — {verdict}\n\n" + "\n\n".join(notes))
    if "FAIL" in verdicts:
        overall = "FAIL"
    elif "UNKNOWN" in verdicts:
        overall = "UNKNOWN"
    else:
        overall = "PASS"
    return overall, "\n\n".join(report), modified


# ── 5. 디자인 (웹사이트만): 예쁘게 다듬고 → 다시 테스트 → 고장나면 되돌리기 ──
JS_IDS = re.compile(r"""(?:getElementById\(\s*['"]([\w-]+)['"]|querySelector(?:All)?\(\s*['"]#([\w-]+))""")


def _ids_used_by_js(files: dict[str, str]) -> set[str]:
    ids = set()
    for p, c in files.items():
        if p.endswith(".js"):
            for a, b in JS_IDS.findall(c):
                ids.add(a or b)
    return ids


PALETTE_LINE = re.compile(r"팔레트\s*[:：]\s*`?([A-Za-z]+)", re.I)


def design_pass(root: Path, design: str, current: dict[str, str], changed: dict[str, str],
                run_once, log: list[str]) -> str | None:
    """기본 테마 + 팔레트 + 보정 CSS 를 입히고 → 다시 테스트 → 고장나면 되돌립니다.
    바뀐 테스트 결과를 돌려주고, 되돌렸으면 None."""
    web = {p: c for p, c in current.items() if p.endswith((".html", ".htm", ".css", ".js"))}
    code = F.bundle(web, llm.CONTEXT_CHARS // 2, first=["index.html"])
    reply = agents.DESIGNER.ask(agents.ui_design_prompt(design, code, theme.palette_menu()), "팔레트 고르는 중")
    m = PALETTE_LINE.search(reply)
    palette = m.group(1).lower() if m and m.group(1).lower() in theme.PALETTES else None
    if palette is None:   # 형식을 어겼으면 답 안에서 팔레트 이름을 찾아봄
        palette = next((p for p in theme.PALETTES if p in reply.lower()), theme.DEFAULT_PALETTE)
    fences = re.findall(r"```(?:css)?\s*\n(.*?)```", reply, re.S)
    extra = fences[0] if fences else ""
    new = theme.apply(current, palette, extra, f"({theme.PALETTES[palette][0].split(' (')[0]})")
    snapshot = dict(current)
    current.update(new)
    changed.update(new)
    F.write_files(root, new)
    ui.info(ui.pink(f"디자인 팀: '{palette}' 팔레트 + 기본 테마를 입혔어요 ({', '.join(new)})"))
    log.append(f"\n## 디자인 적용 (팔레트 {palette}) 후 재테스트")
    result = test_and_fix(run_once, root, design, current, changed, log)
    if result != "FAIL":
        ui.ok(ui.pink("디자인 완료! 예뻐졌어요 ✨"))
        return result
    ui.warn("디자인을 바꿨더니 사이트가 고장나서, 디자인 전 상태로 되돌릴게요.")
    for p in list(current):
        if p not in snapshot:
            (root / p).unlink(missing_ok=True)
            current.pop(p, None)
            changed.pop(p, None)
    restore = {p: c for p, c in snapshot.items() if current.get(p) != c}
    current.update(restore)
    changed.update(restore)
    F.write_files(root, restore)
    log.append("디자인 변경이 사이트를 고장내서 되돌렸어요.")
    status.team("디자인 팀", "error", "되돌림")
    return None


# ── 6. 배송실: 업로드 (실패하면 원인을 알려주고 다시 시도) ───────────────
def deliver(action, label: str, tries: int = 3) -> bool:
    for attempt in range(1, tries + 1):
        status.team("깃허브 팀", "working", label)
        try:
            action()
            status.team("깃허브 팀", "done", "업로드 완료")
            return True
        except publisher.PublishError as e:
            status.team("깃허브 팀", "error", "업로드 실패")
            ui.error(f"업로드 실패: {e}")
            if attempt == tries or not ui.ask_yes("문제를 해결했으면 다시 시도할까요? (로그인·이름 문제는 자동으로 도와줘요)"):
                ui.info("결과물은 output 폴더에 그대로 있어요. 다운로드 버튼으로 받을 수도 있어요.")
                return False
    return False


# ── 전체 흐름 ─────────────────────────────────────────────
def prepare_folder(path: Path) -> bool:
    if path.exists():
        if not ui.ask_yes(f"'{path}' 폴더가 이미 있어요. 지우고 새로 시작할까요?"):
            return False
        F.remove_dir(path)
    return True


def main() -> int:
    ui.banner(llm.MODEL)
    status.set_info(model=llm.MODEL)
    url = dashboard.start()
    if url:
        ui.info(f"사무실 화면을 브라우저에 열었어요 → {ui.bold(url)}")
        ui.info("이제부터 입력은 사무실 화면 위쪽의 노란 입력창에 하면 돼요.")
        ui.info(ui.dim("(브라우저가 안 열렸으면 위 주소를 직접 열어 주세요)"))
    print()
    llm.ensure_model()                 # AI 모델이 있는지 확인 (없으면 받을지 물어봄)
    status.set_info(model=llm.MODEL)
    mode = ui.choose("무엇을 할까요?", ["새 프로젝트 만들기", "기존 깃허브 저장소에 기능 추가·수정"])

    if mode == "2":
        repo = ui.ask("저장소 (예: 내아이디/my-app):")
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
            ui.stop("'아이디/저장소이름' 형식으로 적어 주세요.")
            return 1
        name = repo.split("/")[1]
        root = OUT / name
        if not prepare_folder(root):
            return 1
        OUT.mkdir(exist_ok=True)
        publisher.clone(repo, root)
        existing = F.snapshot(root)
        ui.ok(f"기존 파일 {len(existing)}개를 읽었어요.")
    else:
        name = ui.ask("새 깃허브 저장소 이름 (영문, 예: my-todo-app):")
        if not re.fullmatch(r"[A-Za-z0-9._-]+", name):
            ui.stop("저장소 이름은 영문, 숫자, - _ . 만 쓸 수 있어요.")
            return 1
        root = OUT / name
        if not prepare_folder(root):
            return 1
        root.mkdir(parents=True)
        existing = {}

    status.set_info(project=name)
    kind = ui.choose("무엇을 만들까요?", ["웹사이트 (브라우저에서 바로 열림, 추천)", "파이썬 프로그램"])
    agents.KIND = "python" if kind == "2" else "web"
    status.set_info(kind=agents.KIND)
    idea = ui.ask("무엇을 만들거나 바꿀까요?\n ")
    if not idea:
        ui.stop("요청이 비어 있어요.")
        return 1

    reports_dir = OUT / f"{name}-reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    status.set_result(root, reports_dir, name)
    current = dict(existing)      # 지금 프로젝트의 모든 파일
    changed: dict[str, str] = {}  # 이번에 새로 만들거나 바꾼 파일

    # 1. 기획·설계
    ui.step(1)
    qa, design, file_plan = plan(idea, existing)
    (reports_dir / "1_기획설계서.md").write_text(
        f"# 요청\n{idea}\n\n# 질의응답\n{qa}\n\n{design}", encoding="utf-8")
    if not file_plan and not existing:
        # 파일 목록을 못 찾아도 멈추지 않고 기본 구성으로 진행 (설계서 내용은 그대로 개발 팀에 전달)
        file_plan = list(F.DEFAULT_PLANS[agents.KIND])
        ui.warn("설계서에서 파일 목록을 못 찾아서 기본 구성으로 진행할게요.")
    if not file_plan:
        ui.stop("설계서에서 바꿀 파일 목록을 찾지 못했어요. 바꿀 내용을 조금 더 구체적으로 적어 보세요.")
        return 1
    ui.ok(f"설계 완료. 파일 {len(file_plan)}개를 만들 거예요.")
    for p, d in file_plan:
        ui.item(f"{ui.bold(p)}  {ui.dim(d)}")

    # 2. 개발
    ui.step(2)
    develop(design, file_plan, existing, current, changed)
    if not changed:
        ui.stop("코드 파일을 하나도 만들지 못했어요.")
        return 1
    if not existing and ".gitignore" not in changed:
        current[".gitignore"] = changed[".gitignore"] = publisher.DEFAULT_GITIGNORE
    F.write_files(root, changed)
    ui.ok(f"파일 {len(changed)}개 작성 완료")

    # 3. 테스트
    ui.step(3)
    test_log: list[str] = []
    runner = TestRunner(root, OUT / ".venvs" / name)
    run_once = web_tests(root, current, design) if agents.KIND == "web" else python_tests(runner)
    if agents.KIND == "web":
        test_status = test_and_fix(run_once, root, design, current, changed, test_log)
    elif not any(p.endswith(".py") for p in current):
        test_status = "SKIPPED"
        test_log.append("파이썬 파일이 없어서 자동 테스트를 건너뛰었어요.")
        ui.warn("파이썬 프로젝트가 아니라서 자동 테스트는 건너뛸게요.")
    elif write_tests(root, design, current, changed):
        test_status = test_and_fix(run_once, root, design, current, changed, test_log)
    else:
        test_status = "SKIPPED"
        test_log.append("테스트 파일을 만들지 못했어요.")

    # 4. 보안
    ui.step(4)
    verdict, sec_report, modified = security_review(root, design, current, changed)
    if modified and test_status != "SKIPPED":
        ui.info("보안 팀이 코드를 고쳐서 테스트를 다시 돌릴게요.")
        test_log.append("\n## 보안 수정 후 재테스트")
        test_status = test_and_fix(run_once, root, design, current, changed, test_log)

    # 5. 디자인 (웹사이트만)
    ui.step(5)
    if agents.KIND == "web" and test_status != "SKIPPED":
        result = design_pass(root, design, current, changed, run_once, test_log)
        if result is not None:
            test_status = result
    elif agents.KIND == "web":
        ui.warn("테스트를 못 해서 디자인 변경은 건너뛸게요 (고장 나도 알 수가 없어서요).")
    else:
        ui.info("파이썬 프로그램이라 디자인 단계는 건너뛸게요.")

    # 실행 파일 (run.bat 등) 넣기 — 이미 있는 파일은 건드리지 않음
    launch = {p: c for p, c in launchers.make(name, current).items() if p not in existing}
    if launch:
        current.update(launch)
        changed.update(launch)
        F.write_files(root, launch)
        if agents.KIND == "web":
            ui.ok("웹사이트 완성! index.html 을 더블클릭하면 열려요 (HOW_TO_RUN.txt 안내 포함)")
        else:
            ui.ok(f"더블클릭 실행 파일을 넣었어요: {', '.join(launch)} (실행할 파일: {launchers.find_entry(current)})")
    else:
        ui.warn("실행할 파이썬 파일을 찾지 못해서 run.bat 은 넣지 않았어요.")

    (reports_dir / "3_테스트결과.md").write_text(
        f"# 테스트 결과: {test_status}\n\n" + "\n\n".join(test_log), encoding="utf-8")
    (reports_dir / "4_보안검토보고서.md").write_text(
        f"# 보안 판정: {verdict}\n\n{sec_report}", encoding="utf-8")

    # 6. 업로드
    ui.step(6)
    summary_color = ui.green if (test_status == "PASS" and verdict == "PASS") else ui.yellow
    ui.box(
        [
            f"📁 결과물   {root.resolve()}",
            f"📄 보고서   {reports_dir.resolve()}",
            f"📝 바뀐 파일 {len(changed)}개",
            "",
            f"🧪 테스트   {test_status}",
            f"🔒 보안     {verdict}",
        ],
        color=summary_color,
        title="결과 요약",
    )
    print(f"  테스트 {STATUS_LABEL[test_status]}   보안 {STATUS_LABEL[verdict]}\n")
    status.finish(test_status, verdict)

    if verdict == "FAIL":
        ui.stop("보안 팀이 FAIL 판정을 했어요. 4_보안검토보고서.md 를 확인하세요.")
        return 1
    secrets = publisher.scan_secrets(changed)
    if secrets:
        ui.stop("비밀정보로 보이는 내용이 있어서 올리지 않아요.")
        for path, line, kind in secrets:
            ui.item(f"{path} {line}번째 줄: {kind}")
        return 1
    if verdict == "UNKNOWN":
        ui.warn("보안 팀이 일부 파일에 판정을 내리지 못했어요. 보고서를 꼭 직접 읽어 보세요.")
    if test_status != "PASS":
        ui.warn(f"테스트가 {test_status} 상태예요. 코드가 제대로 동작하지 않을 수 있어요.")

    if mode == "2":
        if not ui.ask_yes(f"'{repo}' 에 새 브랜치로 올리고 Pull Request 를 만들까요?"):
            ui.info("업로드하지 않았어요. 결과물은 output 폴더에 있어요.")
            return 0
        title = f"AI 개발팀: {idea[:60]}"
        body = reports_dir / "pr_body.md"
        body.write_text(
            f"## 요청\n{idea}\n\n## 결과\n- 테스트: {test_status}\n- 보안: {verdict}\n"
            f"- 바뀐 파일: {', '.join(changed)}\n\n## 보안 검토\n{sec_report[:50000]}",
            encoding="utf-8",
        )
        if not deliver(lambda: publisher.publish_pr(root, sorted(changed), title, body), "Pull Request 만드는 중"):
            return 1
        ui.ok("Pull Request 를 만들었어요!")
        print()
        ui.box(["🎉 Pull Request 를 만들었어요!", "깃허브에서 확인하고 직접 Merge 하세요."],
               color=ui.green, title="완료")
    else:
        if not ui.ask_yes(f"비공개 저장소 '{name}' 를 만들어 올릴까요?"):
            ui.info("업로드하지 않았어요. 결과물은 output 폴더에 있어요.")
            return 0
        used = {}
        if not deliver(lambda: used.setdefault("name", publisher.publish_new(root, name)), "깃허브에 업로드 중"):
            return 1
        final = used.get("name", name)
        ui.ok(f"깃허브에 {final} 를 올렸어요!")
        print()
        ui.box([f"🎉 깃허브에 '{final}' 를 올렸어요!", "비공개 저장소라 나만 볼 수 있어요."], color=ui.green, title="완료")
    return 0


if __name__ == "__main__":
    code = 1
    try:
        code = main()
    except KeyboardInterrupt:
        print()
        ui.warn("중단했어요.")
        code = 130
    except RuntimeError as e:
        ui.stop(str(e).splitlines()[0])
        for line in str(e).splitlines()[1:]:
            print(f"  {ui.dim(line)}")
    except subprocess.CalledProcessError as e:
        ui.stop(f"명령이 실패했어요: {' '.join(map(str, e.cmd))}")
    except publisher.PublishError as e:
        ui.stop(str(e))
    dashboard.hold()  # 끝난 뒤에도 사무실 화면을 볼 수 있게
    sys.exit(code)
