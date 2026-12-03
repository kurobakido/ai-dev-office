# 🏢 AI 개발팀 오피스

AI 직원들이 웹사이트(또는 파이썬 프로그램)의 **뼈대**를 기획 · 개발 · 테스트 · 보안 · 디자인 · 포장까지 해 주는 픽셀 사무실이에요.
완벽한 앱이 아니라 **시작점이 되는 뼈대**를 빠르게 만드는 용도예요.

👉 바로 쓰기: https://kurobakido.github.io/ai-dev-office/

## 쓸 수 있는 AI 엔진

| 엔진 | 키 모양 | 특징 |
|---|---|---|
| Claude API | `sk-ant-` | 폰·PC 모두 · 쓴 만큼 요금 |
| ChatGPT(OpenAI) API | `sk-` | 폰·PC 모두 · 쓴 만큼 요금 |
| Groq API | `gsk_` | 폰·PC 모두 · 무료 한도 + 빠름 |
| 내 컴퓨터 Ollama | 키 없음 | PC 전용 · 무료 · 설정 필요 |

- API 키는 **내 브라우저에만** 저장되고, 선택한 AI 서비스에만 보내요.
- ⚙ 설정의 **⚡ 간단 모드**(기본 켜짐)는 질문·보안검토·기능검수·디자인 AI를 생략해서 AI 호출을 줄여요. 끄면 더 꼼꼼하게 (호출 많이) 만들어요.

## 🦙 Ollama 가 안 될 때 (Windows)

앱 설정에서 "Ollama 는 켜져 있는데 이 사이트를 아직 허용하지 않았어요" 같은 문구가 뜨면, 올라마가 **이 사이트 주소를 허용하지 않은** 거예요. 아래 순서대로 하세요.

### 1. 이 사이트 주소 허용하기
`cmd`(명령 프롬프트)에서 실행해요. 주소는 **도메인까지만** 적어요 (`/ai-dev-office/` 는 빼기). 여러 주소는 쉼표로 이어요.

```bash
setx OLLAMA_ORIGINS "https://kurobakido.github.io"
```

### 2. 올라마를 완전히 끄기
트레이 아이콘의 Quit만으로는 백그라운드에 남을 때가 있어요. **새 `cmd`** 에서:

```bash
taskkill /f /im ollama.exe
```

```bash
taskkill /f /im "ollama app.exe"
```

### 3. 올라마 다시 켜기
허용 명령(1번)을 한 **뒤에, 새로 연 `cmd`** 에서 켜야 설정이 적용돼요.

```bash
ollama serve
```

- 이 창은 올라마가 돌아가는 동안 **열어 두세요.** 닫으면 꺼져요.
- "address already in use" 가 나오면 이미 켜져 있는 거예요. 2번으로 끄고 다시 하세요.
- 시작 메뉴에서 Ollama 앱을 켜도 돼요 (1번 이후에 켜야 해요).

### 4. 적용됐는지 확인
새 `cmd` 에서:

```bash
curl -i http://localhost:11434/api/version -H "Origin: https://kurobakido.github.io"
```

결과에 `Access-Control-Allow-Origin: https://kurobakido.github.io` 가 보이면 성공이에요.
안 보이면 `echo %OLLAMA_ORIGINS%` 로 값이 들어갔는지 확인하고, 비어 있으면 1번을 **새 `cmd`** 에서 다시 하세요.

### 5. 브라우저 확인
- 사이트를 `Ctrl+Shift+R` 로 새로고침하세요.
- 크롬/엣지가 **"로컬 네트워크 접근"** 을 물으면 **허용**하세요. 거부했다면 주소창 자물쇠 → 사이트 설정에서 허용으로 바꾸세요.
- 사파리·파이어폭스는 https 사이트에서 올라마로 접속하는 걸 막아요. **크롬이나 엣지**를 쓰세요.
- 폰에서는 올라마를 쓸 수 없어요 (컴퓨터에서만).

### 6. 모델 받기
처음 한 번만 (약 5GB):

```bash
ollama pull qwen2.5-coder:7b
```

### 다른 주소에서 쓸 때
Vercel 같은 다른 주소로 열면 그 주소도 허용해야 해요.

```bash
setx OLLAMA_ORIGINS "https://kurobakido.github.io,https://myproject-seongeun.vercel.app"
```

바꾼 뒤에는 2 → 3번을 다시 하세요.

### 설정이 번거로울 때
내 컴퓨터에서 `http://localhost` 로 열면 올라마 허용 설정이 필요 없어요. 앱 폴더에서:

```bash
python -m http.server 8000
```

그다음 `http://localhost:8000` 을 여세요. (컴퓨터에서만 돼요.)

## 🔑 키가 없을 때
- **Groq** (무료): [console.groq.com/keys](https://console.groq.com/keys) → Create API Key → `gsk_…` 키 복사
- Claude: [platform.claude.com](https://platform.claude.com/) → API Keys
- ChatGPT: [platform.openai.com/api-keys](https://platform.openai.com/api-keys)
