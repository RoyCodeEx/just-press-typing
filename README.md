# 일단 눌러보는 타자

> 뭐라도 해야 하는데… 그래서 일단 눌러봤습니다.

설치·로그인·외부 라이브러리 없이 브라우저에서 바로 시작하는 한국어 타자 연습 웹앱입니다.
「일단 눌러보는 40대」 세계관의 따뜻한 밤 실내 톤(다크 기본 / 라이트 전환)으로, **단문 · 낱말 · 장문 · 🛡️ 멘탈 방어전** 네 가지 모드를 제공합니다.

순수 정적 파일(`index.html` + `css/` + `js/` + `data/`)이라 어디서든 그대로 호스팅할 수 있습니다.

---

## 주요 기능

- **4가지 연습 모드**
  - **단문 연습** — 40대 일상·자조 유머 한 줄 15문장 (`deckId: dad-daily`)
  - **낱말 연습** — 집안일 · 회사 · 장보기 · 아이 학교 주제별 낱말 묶음
  - **장문 연습** — 저작권 안전 고전/공유저작물(애국가 1~4절, 윤동주 〈서시〉, 김소월 〈진달래꽃〉, 이육사 〈청포도〉) + 자체 수필
  - **🛡️ 멘탈 방어전** — 위에서 떨어지는 스트레스 단어를 쳐서 날려 버리는 카타르시스 모드
- **한글 IME 조합 처리** — 숨김 `<input>` + `compositionstart/update/end` 로 조합 중 글자는 파랑("입력 중")으로만 표시하고, 음절이 확정될 때 정오를 판정합니다. 오타가 확정된 자리에서 입력이 멈추고 빨간 표시가 뜨면 `Backspace` 로 지우고 다시 입력합니다.
- **타수(CPM) 자소 기준** — NFD 자소 1개 = 1타 (공백·문장부호·숫자 포함). 정확도는 *정타 확정 수 ÷ (정타 확정 수 + 최초 오타 수)*.
- **계기판 HUD 2종** — 숫자 카드 `심플` / 자동차 속도계 `🏎️ 게이지`(0–700 CPM, 워밍업 → 크루즈 → 고속 → 🔥 레드존)
- **타건음 4종 (Web Audio API 자체 합성)** — 무음 / 도각도각 / 찰칵찰칵 / 타자기(Enter '딩')
- **가상 키보드** — 2벌식, 물리 키 `e.code` 매핑, 눌림 POP 애니메이션(1 → 1.22 → 0.95 → 1), 모바일 기본 숨김 + 토글
- **커스텀 덱** — 단문 / 낱말 / 멘탈 단어를 직접 추가. 1차 필터(금칙어·허용 목록·반복 글자·자음 도배·길이)와 한 줄 사유 안내, JSON 내보내기 백업
- **기록 저장** — `localStorage` (`schemaVersion: 1`, epoch ms, 최근 500건 롤링). 결과 카드에서 `[기록 복사] · [다음 문장] · [다시 도전]`
- **광고 슬롯 자리 예약** — 상단 고정 높이(모바일 54px / PC 90px)와 결과 카드 하단(버튼과 24px 이상 간격). 하단 `position: fixed` 앵커 없음
- **외부 의존성 0** — CDN·웹폰트 로딩·분석 도구·이미지 없음. 폰트는 `Pretendard, "Noto Sans KR", system-ui, sans-serif` 폴백

---

## 모드별 조작

| 모드 | 하는 일 | 끝나면 |
| --- | --- | --- |
| 단문 연습 | 한 문장을 끝까지 정확히 입력 | 결과 카드 → 다음 문장 |
| 낱말 연습 | 주제 낱말 목록을 순서대로 입력 (낱말 사이 공백은 건너뜀) | 결과 카드 → 다음 낱말 판 |
| 장문 연습 | 작품의 줄을 한 줄씩 차례로 입력 (Enter 는 눌러도 무시) | 결과 카드 → 다음 작품 |
| 🛡️ 멘탈 방어전 | 떨어지는 스트레스 단어를 완성해 격파, 20개를 날려 스트레스 0% 달성 | 클리어/종료 결과 카드 |

- **PC**: 화면 아무 곳을 누르거나 페이지를 열면 바로 입력할 수 있습니다. 실제 키보드로 입력하면 가상 키보드가 팝 애니메이션과 소리로 반응합니다.
- **모바일**: 입력 막대(또는 멘탈 방어전 화면)를 누르면 기기 키보드가 열립니다. 가상 키보드는 기본 숨김이며 `키보드 표시` 버튼으로 켭니다.
- **모드 탭**: `단문 연습 · 낱말 연습 · 장문 연습 · 🛡️ 멘탈 방어전`
- **덱 선택**: 모드 탭 아래 `연습 덱 선택` 드롭다운(`deckId` 표시), `다음 ⏭` 건너뛰기 버튼
- **상단 바**: 🌙/☀️ 테마 전환, 📚 커스텀 덱
- **설정 바**: 타건음 선택, 계기판 스타일(심플 / 🏎️ 게이지)
- **단축키**: `Backspace` 오타 지우기, `Enter`/`Space` 일반 입력, `Esc` 커스텀 덱 모달 닫기

---

## 로컬에서 실행하기

이 프로젝트는 ES 모듈(`<script type="module">`)과 `fetch()` 로 JSON 데이터를 읽기 때문에, **파일을 더블클릭(`file://`)해 열면 브라우저 보안 정책에 막힙니다.** 아무 정적 서버로 폴더를 열어 주세요.

```bash
# 프로젝트 폴더에서
python3 -m http.server 8080
# → http://localhost:8080
```

또는 VS Code 의 Live Server 확장 등 아무 정적 서버를 쓰면 됩니다. 빌드 단계는 없습니다.

---

## GitHub Pages 로 공개 미리보기 띄우기

1. 저장소의 **Settings → Pages**
2. **Build and deployment → Source**: `Deploy from a branch`
3. **Branch**: `main` / `/ (root)` 선택 → Save
4. 잠시 뒤 `https://<계정>.github.io/just-press-typing/` 에서 열립니다.

---

## 폴더 구조

```text
just-press-typing/
├── index.html              # 시맨틱 레이아웃 (HUD, 광고 슬롯, 모드 탭, 스테이지, 숨김 input, 결과 카드, 가상 키보드, 커스텀 덱 모달)
├── README.md
├── SPEC.md                 # v1 통합 스펙
├── css/
│   └── styles.css          # 다크/라이트 테마 토큰, POP·셰이크 키프레임, 광고 슬롯, 반응형
├── data/
│   ├── sentences.json      # 40대 일상 단문 팩 (deckId: dad-daily)
│   ├── words.json          # 주제별 낱말 (home / work / market / school)
│   ├── stressWords.json    # 멘탈 방어전 스트레스 단어 4개 카테고리
│   └── longTexts.json      # 장문 5편 (licenseNote · sourceRef · checkedAt)
└── js/
    ├── sound.js            # Web Audio API 타건음·효과음 합성
    ├── engine.js           # IME 조합 처리, 자소 CPM, 정확도, 콤보, Backspace 복구
    ├── keyboard.js         # 2벌식 가상 키보드, e.code 매핑, POP, 클릭용 자모 조합기
    ├── hud.js              # 심플/게이지 HUD
    ├── filter.js           # 커스텀 덱 1차 필터 (프로필 · 허용 목록 · 반복/도배 검사)
    ├── storage.js          # localStorage 기록 · 설정 · 커스텀 덱, JSON 내보내기
    ├── mentalDefense.js    # 🛡️ 멘탈 방어전 (캔버스 낙하 · 파티클 · 스트레스 게이지)
    └── app.js              # 모드 전환, 엔진·UI 배선, 결과 카드, 커스텀 덱 모달
```

---

## 데이터 파일 형식 (요약)

- **`data/sentences.json`** — `{ deckId, title, description, items: [{ id, category, text }] }`
- **`data/words.json`** — `{ decks: [{ deckId, title, emoji, items: [낱말...] }] }`
- **`data/stressWords.json`** — `{ deckId: "stress-defense", title, description, categories: [{ id, title, emoji, words: [...] }] }`
- **`data/longTexts.json`** — `{ decks: [{ deckId, title, subtitle, author, licenseNote, sourceRef, checkedAt, lines: [...] }] }`

새 단문/낱말/장문을 추가하려면 해당 JSON 에 항목을 더하면 됩니다. 기록은 모두 `deckId` 단위로 집계됩니다.

### 장문 텍스트 저작권 메모

| deckId | 제목 | 비고 |
| --- | --- | --- |
| `anthem-kr` | 애국가 (1~4절) | 작사 미상(공공저작물), 가사 텍스트 |
| `seosi` | 서시 | 윤동주, 저작권 만료(1945년 작고) |
| `azalea` | 진달래꽃 | 김소월, 저작권 만료(1934년 작고) |
| `green-grapes` | 청포도 | 이육사, 저작권 만료(1944년 작고) |
| `dad-essay-01` | 40대 가장의 주말 오전 | 이 프로젝트에서 직접 작성한 오리지널 텍스트 |

각 항목에는 `licenseNote` 와 함께 출처(`sourceRef`)·확인일(`checkedAt`)을 기록합니다. 원문 판본을 바꿀 때는 `sourceRef`·`checkedAt` 도 함께 갱신해 주세요.

---

## 커스텀 덱

- 상단 **📚 커스텀 덱** → 종류(단문 / 낱말 / 멘탈 단어)를 고르고 한 줄에 하나씩 입력 → **추가**
- 반려되면 이유를 한 줄로 알려 주고, **반려된 줄은 입력창에 그대로 남아** 수정할 수 있습니다.
- 필터 규칙: 빈 값/기호만, 길이 제한(단문 2–80자 · 낱말/멘탈 2–12자), 허용 문자셋, 같은 글자 4회 이상 반복(`ㅋㅋㅋ` 3회까지 허용), 자음만 나열한 도배, 금칙어(단어 경계 + 허용 목록으로 `시발점`·`수박`·`새끼손가락` 같은 정상 단어 오탐 방지)
- 커스텀 덱은 **이 브라우저의 `localStorage` 에만** 저장됩니다. 브라우저 데이터를 지우거나 기기를 바꾸면 사라지니 **⬇ JSON 내보내기**로 가끔 백업하세요.

---

## 저장소(localStorage) 키

| 키 | 내용 |
| --- | --- |
| `jpt.settings` | `{ schemaVersion, theme, sound, hud, keyboardVisible }` |
| `jpt.records` | `{ schemaVersion: 1, updatedAt, records: [...] }` 최근 500건 |
| `jpt.customDecks` | `{ schemaVersion, updatedAt, sentences: [], words: [], stressWords: [] }` |

기록 1건: `{ mode, deckId, cpm, accuracy, errorCount, timestamp(epoch ms), streak, sessionDuration, isCustomDeck, charErrors?, score? }`

---

## 로드맵

### v1 (현재)
- 단문 · 낱말 · 장문 · 🛡️ 멘탈 방어전
- 한글 IME 조합 판정, 자소 CPM, 정확도, 콤보, Backspace 복구
- HUD 2종(심플 / 속도계 게이지), 타건음 4종, 가상 키보드 POP
- 결과 요약 카드(+ 기록 복사), `localStorage` 기록(최근 500건)
- 커스텀 덱 + 1차 필터 + JSON 내보내기
- 광고 슬롯 자리 예약(상단 / 결과 하단), 다크·라이트 테마

### v2 (예정)
- 자리 연습(기본→윗→아랫→전체) 및 손가락 색 가이드
- 자소 분리 기반 다음 입력 키 하이라이트
- 최근 기록 추이 그래프, 자주 틀리는 글자 모아보기
- 개발 코드(C / C++ / Pro*C / SQL) 스니펫 연습 모드 (`deckType: "code"` 프로필 훅 준비됨)
- 아이 시험 범위 단어 변환기, 영타 모드, 오늘의 문장
- 커스텀 덱 JSON 가져오기·공유 및 서버 검증

---

## 라이선스 · 출처

- 코드와 자체 문장·수필: 이 프로젝트에서 직접 작성한 오리지널 결과물입니다.
- 장문 수록작: 저작권이 만료된 퍼블릭 도메인 문학 및 공유저작물(애국가 가사)이며, 각 데이터에 `licenseNote`·`sourceRef`·`checkedAt` 을 기록했습니다.
- 사운드: 외부 음원 없이 **Web Audio API 로 실시간 합성**합니다.
- 외부 CDN·추적 도구·이미지 파일을 사용하지 않습니다.
