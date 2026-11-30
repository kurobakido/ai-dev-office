# 🤖 AI 개발팀 오피스

만들고 싶은 웹사이트를 적으면, 픽셀 사무실의 AI 직원들이
**기획 → 개발 → 테스트 → 보안 → 디자인 → 포장**까지 해서 완성본을 줘요.

- 테스트 팀이 사이트를 실제로 띄워서 써 보고, 문제가 있으면 개발 팀이 스스로 고쳐요
- 디자인 팀이 깔끔한 모던 앱 디자인을 입혀요 (휴대폰·다크 모드 지원)
- 결과물은 zip 으로 받아서 `index.html` 을 더블클릭하면 바로 열려요

쓰는 방법은 두 가지예요. 편한 쪽을 고르세요.

| | 📱 웹앱 + Claude / ChatGPT API | 🌐 웹앱 + 내 컴퓨터 Ollama | 🖥 PC 프로그램 |
|---|---|---|---|
| 어디서 | 폰·컴퓨터 브라우저 | Ollama 깔린 컴퓨터의 브라우저 | 윈도우 컴퓨터 |
| 설치 | 없음 | Ollama + 설정 한 줄 | 자동 설치 도우미 |
| 비용 | 쓴 만큼 API 요금 | **0원** | **0원** |
| 필요한 것 | Claude 또는 OpenAI API 키 | 그래픽카드 메모리 8GB 이상 권장 | 그래픽카드 메모리 8GB 이상 권장 |

> 처음 열면 **어떤 API 키가 있는지** 물어봐요. Claude 키·ChatGPT 키 둘 다 없으면 **'키가 없어요, 무료로 쓸래요'** 를 눌러 내 컴퓨터 Ollama 로 무료로 써요.

---

## 📱 웹앱으로 쓰기

1. **https://kurobakido.github.io/ai-dev-office/** 를 열어요
2. **⚙ 설정**에서 AI 엔진을 골라요
   - **Claude API**: 내 API 키를 넣고 '목록 불러오기'로 모델 고르기 → **저장하고 시작**
     (키 발급: [Claude Console](https://platform.claude.com/) → API Keys. 키는 **내 브라우저에만** 저장되고 Claude API 로만 보내져요)
   - **ChatGPT API**: 내 OpenAI API 키(sk-...)를 넣고 '목록 불러오기'로 모델 고르기 → **저장하고 시작**
     (키 발급: [OpenAI Platform](https://platform.openai.com/api-keys) → Create new secret key. ChatGPT Plus 구독과는 별개로 크레딧이 필요해요. 키는 **내 브라우저에만** 저장되고 OpenAI API 로만 보내져요)
   - **내 컴퓨터 Ollama (무료, 키 필요 없음)**: 설정 화면의 '처음 한 번만 준비하기' 5단계를 따라 해요
     1. [Ollama](https://ollama.com/download) 설치
     2. cmd 에서 `ollama pull qwen2.5-coder:7b`
     3. cmd 에서 `setx OLLAMA_ORIGINS "https://kurobakido.github.io"` (이 사이트만 Ollama 를 쓰게 허용)
     4. 작업 표시줄의 Ollama 아이콘 → Quit → 다시 실행
     5. **연결 확인** → 브라우저가 '로컬 네트워크 접근' 을 물으면 **허용** → **저장하고 시작**
3. 노란 입력창에 만들 웹사이트를 적으면 시작!
4. 끝나면 미리보기에서 써 보고 **⬇ 다운로드**
5. 폰에서는 브라우저 메뉴 → **홈 화면에 추가** 하면 앱처럼 써요

> 💡 Claude Console 에서 **사용 한도(spend limit)** 를 정해 두면 요금 걱정이 없어요. 화면 위쪽에 이번 작업에서 쓴 토큰 수가 보여요.

## 🖥 PC 프로그램으로 쓰기 (무료)

1. 이 페이지 위쪽 초록색 **Code → Download ZIP** 으로 받아서 압축을 풀어요
2. **`pc`** 폴더를 열고 **`setup.bat`** 더블클릭
   - Python, Ollama(무료 AI), Git, GitHub CLI 가 없으면 하나씩 "설치할까요?" 물어봐요
   - AI 모델(약 5GB) 받기, 바탕화면 아이콘 만들기까지 해줘요
3. 바탕화면의 **AI Dev Team** 아이콘을 더블클릭 → 로봇 사무실이 열려요
4. 노란 입력창에 만들 것을 적으면 시작!

자세한 설명은 [`pc/README.md`](pc/README.md) 를 보세요.

---

## 폴더 구조

```
ai-dev-office/
├── index.html            웹앱 (로봇 사무실 + AI 팀 전체)
├── manifest.webmanifest  홈 화면에 추가할 때의 이름·아이콘
├── sw.js                 웹앱 화면 저장 (API 키·요청은 저장 안 함)
├── icons/                앱 아이콘
├── publish.bat / .sh     이 저장소를 깃허브에 올리고 Pages 켜기 (만든 사람용)
└── pc/                   PC 프로그램 (Python + Ollama)
    ├── setup.bat         자동 설치 도우미
    ├── start.bat         실행
    ├── main.py           전체 흐름
    └── ...
```

## 안전하게 쓰기

- 이 저장소에는 API 키나 비밀번호가 들어 있지 않아요
- 웹앱에서 만든 사이트의 미리보기는 격리된 창에서 돌아서, 그 코드가 내 API 키에 접근할 수 없어요
- 공용 컴퓨터에서는 웹앱 설정의 '이 기기에 기억하기'를 끄세요
- 키가 새어 나간 것 같으면 Claude Console 에서 그 키를 삭제하고 새로 만드세요
