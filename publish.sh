#!/bin/sh
# 맥·리눅스: 이 폴더를 공개 깃허브 저장소로 올리고 GitHub Pages 를 켬
cd "$(dirname "$0")" || exit 1
printf "저장소 이름 (그냥 Enter 면 ai-dev-office): "; read REPO; REPO=${REPO:-ai-dev-office}
printf "'%s' 공개 저장소로 올릴까요? (y/N): " "$REPO"; read OK; [ "$OK" = "y" ] || exit 0
command -v gh >/dev/null || { echo "GitHub CLI 가 필요해요: https://cli.github.com"; exit 1; }
gh auth status >/dev/null 2>&1 || gh auth login --web --hostname github.com --git-protocol https
[ -d .git ] || git init -b main
git add -A
git diff --cached --quiet || git commit -m "AI 개발팀 오피스 (웹앱 + PC 프로그램)" || exit 1
git remote get-url origin >/dev/null 2>&1 || gh repo create "$REPO" --public --source . --remote origin
git push -u origin main || exit 1
OWNER=$(gh api user --jq .login)
gh api -X POST "repos/$OWNER/$REPO/pages" -f "source[branch]=main" -f "source[path]=/" >/dev/null 2>&1
echo; echo "완료! 1~2분 뒤 폰에서 여세요: https://$OWNER.github.io/$REPO/"
