# 일단 눌러보는 타자

> 뭐라도 해야 하는데… 그래서 일단 눌러봤습니다.

설치·로그인·외부 라이브러리 없이 브라우저에서 바로 시작하는 한국어 타자 연습 웹앱입니다.
「일단 눌러보는 40대」 세계관의 따뜻한 밤 실내 톤(다크 기본 / 라이트 전환)으로, **낱말 · 단문 · 장문 · 🛡️ 멘탈 방어전** 네 가지 모드를 제공합니다.

순수 정적 파일(`index.html` + `css/` + `js/` + `data/` + `assets/`)이라 어디서든 그대로 호스팅할 수 있습니다.

---

## 주요 기능

- **4가지 연습 모드** (모드 탭 순서: `🔤 낱말 연습` → `💬 단문 연습` → `📜 장문 연습` → `🛡️ 멘탈 방어전`, 기본 탭은 **낱말 연습**)
  - **🔤 낱말 연습** — 집안일 · 회사 · 장보기 · 아이 학교 · 🙉 아이 잔소리 타파(`kid-nagging`) 주제별 낱말 묶음. 덱의 모든 낱말을 마치면 **결과 카드 → `Enter`/`다음 낱말 덱: ○○ ▶`** 로 다음 덱을 이어서 진행 (`집안일 → 결과 → 회사 → 결과 … → 아이 학교 → 아이 잔소리 타파 → 집안일 …`)
  - **💬 단문 연습** — 40대 일상·자조 유머 한 줄 15문장을 **카테고리별 덱**으로 분할(육아 2 · 회사 3 · 가계 2 · 집안일 2 · 건강 2 · 일상 4, `deckId: dad-daily-<slug>`). 여기에 **아이 입장 '잔소리 스트레스 타파' 15문장**(`kid-nagging-counter` 5 · `kid-nagging-school` 5 · `kid-nagging-vacation` 5, `deckId: kid-nagging-<slug>`)이 더해집니다(003-4). 판이 시작될 때마다 문장 순서를 섞어 고정 순서 암기를 막고, 한 판이 가볍게 결과 카드에 도달합니다. 기존 전체 15문장 덱(`deckId: dad-daily`)은 과거 기록 호환용으로 목록 맨 뒤에, 아이 전체 덱(`deckId: kid-nagging`)은 그 바로 앞에 남아 있습니다(아래 ‘단문 덱 분할 규칙’ 참고).
  - **📜 장문 연습** — 저작권 안전 고전/공유저작물(애국가 1~4절, 윤동주 〈서시〉, 김소월 〈진달래꽃〉, 이육사 〈청포도〉) + 자체 수필
  - **🛡️ 멘탈 방어전** — 위에서 떨어지는 스트레스 단어를 따라 치면 **앰버·골드 락온(조준선)** 표시, 그때 **`Enter` 또는 `Space`** 로 펑! 터뜨려 날리는 카타르시스 모드. 플레이 전 **역할 선택 `[👨 40대 가장]` / `[🎒 자녀]`**(003-4, 기본 40대 가장, 마지막 선택은 `settings.mentalRole` 에 저장)이 분리되어 역할마다 떨어지는 단어·보스·특수 아이템·속마음 팝업·인트로/클리어 문구·강조 색감이 바뀝니다. 40대 가장은 반짝이는 **특수 아이템 단어**(`칼퇴` 슬로우 · `연차` 전체 소거 · `보너스` 회복), HP 2~3의 **보스 단어**(`연말정산` 등), **40대 속마음 팝업**; 자녀는 `휴강` · `자유시간` · `용돈인상` 아이템, `시험기간` · `성적표발표` · `방학숙제폭탄` · `학부모상담` · `휴대폰압수` 보스, 잔소리·학교·학원·방학 단어 40개와 자녀 속마음 팝업을 씁니다. 5콤보 **🔥 FEVER TIME(×3)**, 목숨 1개 붉은 심장박동·`DANGER` 위기 연출까지!
- **🛡️ 멘탈 방어전 업그레이드 5종** —
  - **특수 아이템 단어**: 4번 격파할 때마다 다음 생성이 반짝이는 아이템( `칼퇴` → `연차` → `보너스` 순환, 한 번에 하나, 보스와 겹치지 않음). `칼퇴`(❄)는 모든 낙하 단어를 **35% 속도로 5초간 슬로우**(청록 틴트 + `❄ 칼퇴 슬로우 5.0s` 카운트다운 배지), `연차`(💥)는 **화면의 모든 스트레스 단어를 동시 소거**(시차 파편 폭발 + 충격파 링 + 단어당 스트레스 -5%p, 0%에서 깔끔히 컷), `보너스`(💚)는 **목숨 +1(최대 3) · 스트레스 -15%p**(에메랄드 반짝임 + 차임). 놓쳐도 벌점은 없어요.
  - **보스 단어**: 8번 격파할 때마다 `연말정산` · `전사장애` · `총체적난국` · `감사실사` · `긴급패치` 중 하나가 덩치 크게 등장(HP 2~3, 단어 바로 위 HP 바·핍, 붉은 테두리·묵직한 아우라). `Enter`/`Space` 한 번 맞출 때마다 HP 1씩 깎이며(균열음·작은 파편·흔들림, IME 꼬리 억제 그대로 적용), 최후의 한 방은 대형 폭발 · 이중 충격파 · 스트레스 **-12%p** · 보너스 점수 · 승리 화음!
  - **40대 속마음 팝업**: 단어를 날리면 터진 자리 위에 한마디가 떠올라 1.2초쯤 사라져요 — `야근` → "야근? 오늘 안 해!", `카드값` → "카드값 일단 봉인!" 등. 문구는 `data/stressWords.json` 의 `quips` / `quipFallback` 에서 직접 고치거나 추가할 수 있습니다.
  - **🔥 FEVER TIME**: 5콤보를 잇닫는 순간부터 6초간 **점수 배수 ×3** · **파티클 2배(골드 스파클)** · 앨버 글로우 · `🔥 FEVER ×3` HUD 배지와 줄어드는 타이머 바(격파할 때마다 연장, 최대 10초). 실패·놓침으로 콤보가 끊기면 종료.
  - **위기 연출**: 목숨 1개가 되면 캔버스 가장자리가 붉은 **심장박동 비네트**로 맥동(`prefers-reduced-motion` 에서는 정적 틴트), 바닥 위 마지막 **22% 위험 구역**에 들어온 단어는 좌우로 바르르 떨리고 빨간 `DANGER` 태그가 붙어요.
- **인라인 타자 표시 (표시 = 입력 통합)** — 낱말 · 단문 · 장문 모두 별도 입력창 상자 없이 **목표 문장이 있는 타깃 박스 안에서 바로 입력**됩니다. 정타는 밝게, 오타는 그 자리에서 빨간색(물결 밑줄 + 옅은 배경), 조합 중인 글자는 파란색, 남은 글자는 흐리게 표시되고 현재 입력 위치에 캐럿가 깜빡입니다. 완료되면 타깃 박스 자체가 초록빛 테두리로 맥박치고 완료 안내는 아래 힌트 줄(`문장 3 / 15 완료! Space 또는 Enter로 다음`)이 담당합니다 — 타깃 문자열 안에는 배지를 넣지 않아 중앙 정렬된 낱말이 좌측으로 밀리지 않습니다. 타깃 박스를 누르면 숨김 `<input>` 으로 포커스되며, 포커스된 동안 타깃 박스에 은은한 포커스 링이 보입니다.
- **한글 IME 조합 처리** — 숨김 `<input>` + `compositionstart/update/end` 로 조합 중 글자는 파랑("입력 중")으로만 표시하고, 음절이 확정될 때 정오를 판정합니다. 오타가 확정돼도 입력이 멈추지 않고 빨간 표시만 남습니다 — 그대로 이어 치거나 `Backspace` 로 지워 고칠 수 있습니다.
- **명시적 진행 (`Space` / `Enter`)** — 낱말 · 단문 · 장문 모두 목표 문자열을 끝까지 치면 타깃 박스가 초록빛으로 살짝 맥박치며 `문장 3 / 15 완료! Space 또는 Enter로 다음` 힌트를 보여 줍니다. 그 상태에서 `Space` 또는 `Enter` 를 눌러야 다음 낱말/문장/줄(마지막이면 결과 카드)로 넘어갑니다. **오타가 있거나 일부만 입력한 상태에서도** 글자를 1개 이상 쳤다면 `Enter`(문장 중간 포함) · `Space`(낱말, 또는 문장·장문의 끝까지 친 뒤)로 다음으로 넘어갈 수 있고, 틀린 글자·건너뛴 남은 글자는 오타 수에 반영되어 정확도가 정직하게 계산됩니다. **`Space` 와 `Enter` 모두 같은 소리**가 나며, 다음 구간은 부드러운 진행음, 마지막 구간은 맑은 `띵` 완료 알림음이 울립니다. 완료 상태에서는 타수(CPM) 타이머가 멈춰서 키를 누르기까지 기다린 시간이 타수를 깎지 않습니다. `Space` 진행 시 기본동작 차단 + 새 구간 앞 공백 제거로 다음 줄 첫 글자가 공백으로 오타 처리되지 않습니다. 결과 카드에서 `Enter` 로 바로 다음 덱/다시 도전으로 이어가고, 결과 카드에서의 `Space` 는 아무 동작도 하지 않습니다.
- **타수(CPM) 자소 기준** — NFD 자소 1개 = 1타 (공백·문장부호·숫자 포함). 정확도는 *정타 확정 수 ÷ (정타 확정 수 + 최초 오타 수)*.
- **계기판 HUD 2종** — 숫자 카드 `심플` / 자동차 속도계 `🏎️ 게이지`(0–700 CPM, 워밍업 → 크루즈 → 고속 → 🔥 레드존)
- **타건음 8종 (Web Audio API 자체 합성, 외부 음원 0)** — 무음 / 도각도각 / 찰칵찰칵 / 타자기(Enter '딩') + **보글보글**(버블음 2연타 320→720Hz, 420→900Hz) / **뿅뿅**(삼각파 팝 상행 chirp 700→1500Hz, 900→1800Hz) / **통통**(저역 240Hz 감쇠) / **딸깍**(짧은 노이즈 버스트 + 고역 틱). 새 4종은 키마다 ±3% 미세 피치 랜덤으로 반복 타건 피로를 줄입니다.
- **가상 키보드** — 2벌식/영문(QWERTY) 전환, 물리 키 `e.code` 매핑, 꾹 눌리며 퍼지는 링 버스트 + 글로우 누름 효과, **키보드 색상 테마 5종**(앰버 · 에메랄드 · 스카이 · 로즈 · 크림, `localStorage` 저장), 모바일 기본 숨김 + 토글. **가상 키보드를 숨기면 🛡️ 멘탈 방어전 캔버스가 세로로 더 길어져** 낙하 공간이 넓어진다(데스크톱 `clamp(460px, 60vh, 580px)` · 태블릿 `clamp(400px, 56vh, 520px)` · 좁은 모바일 `clamp(380px, 58vh, 480px)`, `0.22s` 높이 전환, `html[data-kb-visible]` · `prefers-reduced-motion` 존중). 키보드를 표시하면 기존 높이(340 / 280 / 256px)로 돌아온다.
- **한/영 입력 상태 표시·전환** — 키보드 헤더의 **`[한글]` / `[ENG]` 배지**와 `한/영` 키 하이라이트로 현재 입력 언어를 한눈에 보여 주고, 물리 `한/영` 키(`Lang1` · `HangulMode` · `AltRight` · `KanaMode`, `key` `HangulMode`/`KanjiMode`, `Process`+`keyCode 21`, `keyCode 229`+`AltRight`)를 누르는 **그 순간(`keydown`)** 가상 키보드 키캡이 2벌식(`ㅂㅈㄷㄱ…`) ↔ QWERTY(`QWERTY…`)로 즉시 바뀝니다. `keydown` 이 억제되는 브라우저/OS 에서는 `keyup` 으로 폴백 토글하고, 같은 누름의 `keydown`+`keyup` 이 둘 다 와도 한 번만 토글되도록 중복 토글 가드를 둡니다. 영문 키 입력 · `compositionstart`/한글 입력 · 가상 키보드 `한/영` 클릭도 같은 전환을 따릅니다. (브라우저는 첫 키 입력 전 OS IME 초기 상태를 읽을 수 없어 기본값은 한글입니다.)
- **멘탈 방어전 IME 꼬리 정리** — 마지막 음절이 아직 조합 중인 상태(`준비물` 의 `물`)에서 `Enter`/`Space` 로 격파해도 입력창과 내부 버퍼가 완전히 비워집니다. 제출 즉시 내부 상태를 비우고 `blur → value="" → 다음 틱 value="" + 재포커스` 로 OS IME 조합 세션을 끊은 뒤, 잠깐의 억제 창 동안 뒤따르는 `compositionend`/`input` 잔여물을 무시하고 다시 들어온 글자도 지웁니다. 캔버스 하단 가장자리에는 별도 입력창 상자 대신 컴팩트 한 줄 입력 리드아웃이 붙어 있어 모바일 키보드가 올라와도 게임 화면이 밀리지 않습니다.
- **커스텀 덱** — 단문 / 낱말 / 멘탈 단어를 직접 추가. 1차 필터(금칙어·허용 목록·반복 글자·자음 도배·길이)와 한 줄 사유 안내, JSON 내보내기 백업
- **기록 저장** — `localStorage` (`schemaVersion: 1`, epoch ms, 최근 500건 롤링). 결과 카드에서 `[기록 복사] · [다음 단문 덱 / 다음 낱말 덱 / 다음 작품] · [다시 도전]`
- **캐릭터 배너 · 광고 슬롯 자리 예약** — 광고 슬롯에 테마 맞춤 캐릭터 배너를 표시합니다(라이트 = `assets/banner-light-1792x448.webp`, 다크 = `assets/banner-dark-mental-1792x448.webp`, 상단·결과 하단 슬롯 모두 테마 전환 시 즉시 교체, `object-fit: cover`, `alt` 포함). 배너 표시 중 슬롯 높이는 CSS 변수로 분리해 모바일 108px / PC 180px, 실제 광고 연동 시 `<html data-ad-mode="live">` + `.has-banner` 해제로 원래 높이(모바일 54 / PC 90 / 결과 76px)로 되돌립니다. 하단 `position: fixed` 앵커 없음
- **외부 의존성 0** — CDN·웹폰트 로딩·분석 도구·외부 이미지·외부 음원 없음(배너·파비콘·OG 이미지는 레포 로컬 자산). 폰트는 `Pretendard, "Noto Sans KR", system-ui, sans-serif` 폴백
- **공유 준비** — 로컬 파비콘(`assets/favicon.svg`), OG/Twitter 메타(`og:title` · `og:description` · `og:image` 절대 URL `https://roycodeex.github.io/just-press-typing/assets/og-image-1200x630.png`), 결과 카드 `📤 공유` 버튼(Web Share API `navigator.share` 지원 시에만 표시, 미지원·실패 시 기록 복사로 대체). 공유 문구에는 라이브 URL과 해시태그가 들어갑니다.
- **테스트 레포 포함 + GitHub Actions** — `tests/test_logic.py` · `tests/test_app.py` 가 레포 안에 있고 `.github/workflows/test.yml` 이 `push`/`pull_request` 마다 실행합니다.

---

## 모드별 조작

| 모드 | 하는 일 | 끝나면 |
| --- | --- | --- |
| 🔤 낱말 연습 | 덱의 낱말 전체를 무작위 순서로 입력 (낱말 사이 공백은 건너뜀). 낱말을 다 치면 `Space`/`Enter` 로 다음 낱말 | 덱의 **모든 낱말**을 마치면 결과 카드 → `Enter`/`다음 낱말 덱: ○○ ▶` 로 다음 덱 이어서 → 다시 결과 카드 (또는 `다시 도전`)
| 💬 단문 연습 | 카테고리별 분할 덱(2~5문장)의 문장을 **셔플된 순서**로 `1 / 5` … `5 / 5` 등으로 차례로 입력하며 `Space`/`Enter` | **마지막 문장**에서 완료음과 함께 결과 카드 → `Enter`/`다음 단문 덱`(다음 카테고리 덱, 커스텀 덱, 마지막에는 전체 15문장 덱) |
| 📜 장문 연습 | 작품의 줄을 한 줄씩 차례로 입력한 뒤 `Space`/`Enter` | 마지막 줄에서 결과 카드 → 다음 작품 |
| 🛡️ 멘탈 방어전 | **역할 선택 `[👨 40대 가장]` / `[🎒 자녀]`** 후 시작. 떨어지는 스트레스(자녀: 잔소리) 단어를 따라 치고(락온) **`Enter`/`Space`** 로 격파, 20개를 날려 스트레스 0% 달성. 역할별 특수 아이템(40대 `칼퇴`·`연차`·`보너스` / 자녀 `휴강`·`자유시간`·`용돈인상`)과 보스 단어(HP 2~3), 5콤보 🔥 FEVER TIME(×3)까지 | 클리어/종료 결과 카드 |

- **PC**: 화면 아무 곳을 누르거나 페이지를 열면 바로 입력할 수 있습니다. 실제 키보드로 입력하면 가상 키보드가 팝 애니메이션과 소리로 반응합니다.
- **모바일**: 목표 문장(타깃 박스) 또는 멘탈 방어전 화면을 누르면 기기 키보드가 열립니다. 가상 키보드는 기본 숨김이며 `키보드 표시` 버튼으로 켭니다. 좁은 화면(360~390px)에서도 세로 리듬이 조밀해 타깃·HUD 가 한 화면에 남고, 하단에는 `env(safe-area-inset-bottom)` 안전 여백을 둡니다.
- **모드 탭**: `🔤 낱말 연습 · 💬 단문 연습 · 📜 장문 연습 · 🛡️ 멘탈 방어전` (기본 선택: 낱말 연습)
- **멘탈 방어전 역할**: 단계 맨 위 `역할` 스위치 `[👨 40대 가장]` / `[🎒 자녀]` + 현재 역할 배지·상태 문구. 바꾸면 진행 중인 판은 멈추고 새 역할의 인트로로 돌아갑니다(기본 `40대 가장`, `settings.mentalRole` 저장)
- **덱 선택**: 모드 탭 아래 `연습 덱 선택` 드롭다운(`deckId` 표시), `다음 ⏭` 건너뛰기 버튼
- **상단 바**: 🌙/☀️ 테마 전환, 📚 커스텀 덱
- **설정 바**: 타건음 선택, 계기판 스타일(심플 / 🏎️ 게이지)
- **가상 키보드 헤더**: 색상 테마 스와치 5종(앰버 · 에메랄드 · 스카이 · 로즈 · 크림), 키보드 표시/숨김
- **단축키**: `Backspace` 오타 지우기, 완료 상태 또는 오타·미완성 상태(1글자 이상 입력)에서 `Space`/`Enter` 다음으로(문장 중간은 `Enter`), 결과 카드에서 `Enter` 다음 덱·다시 도전, `Esc` 커스텀 덱 모달 닫기, `Lang1`/`HangulMode`/`AltRight`/`KanaMode` 또는 가상 키보드 `한/영` 으로 English/한글 키캡 즉시 전환

---

## 테스트 실행

```bash
pip install quickjs lxml
python3 tests/test_logic.py   # 로직 (storage/filter/engine/keyboard/hud/sound)
python3 tests/test_app.py     # index.html + js/app.js (DOM 스텁)
```

`.github/workflows/test.yml` 이 `push` / `pull_request` 마다 두 테스트를 자동 실행합니다. iOS Safari · 삼성 키보드 실기기 IME 확인은 자동 테스트 범위 밖이며, 결과 문서의 실기기 체크리스트로 따로 확인합니다.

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
├── index.html              # 시맨틱 레이아웃 (HUD, 캐릭터 배너 슬롯, 모드 탭, 스테이지, 인라인 타자 영역 + 숨김 input, 결과 카드, 가상 키보드, 커스텀 덱 모달) + favicon/OG 메타
├── README.md
├── SPEC.md                 # v1 통합 스펙
├── .github/workflows/test.yml  # push/PR 시 테스트 자동 실행
├── assets/
│   ├── banner-light-1792x448.webp        # 라이트 테마 캐릭터 배너 (시안 2)
│   ├── banner-dark-mental-1792x448.webp  # 다크 테마 캐릭터 배너 (시안 3)
│   ├── favicon.svg                        # 파비콘
│   └── og-image-1200x630.png              # OG/Twitter 공유 이미지
├── tests/
│   ├── test_logic.py       # 로직 테스트 (quickjs)
│   └── test_app.py         # 앱/DOM 스텁 테스트 (quickjs + lxml)
├── css/
│   └── styles.css          # 다크/라이트 테마 토큰, POP·셰이크 키프레임, 광고 슬롯/배너, 반응형
├── data/
│   ├── sentences.json      # 40대 일상 단문 팩 (deckId: dad-daily · 분할 dad-daily-<slug>) + additionalDecks: 아이 잔소리 타파 (kid-nagging · 분할 kid-nagging-<slug>)
│   ├── words.json          # 주제별 낱말 (home / work / market / school / kid-nagging)
│   ├── stressWords.json    # 멘탈 방어전 스트레스 단어 (최상위 4개 카테고리 = 40대 가장, roles.kid = 자녀)
│   └── longTexts.json      # 장문 5편 (licenseNote · sourceRef · checkedAt)
└── js/
    ├── sound.js            # Web Audio API 타건음 8종·효과음 합성
    ├── engine.js           # IME 조합 처리, 자소 CPM, 정확도, 콤보, Backspace 복구
    ├── keyboard.js         # 2벌식/영문(QWERTY) 가상 키보드, e.code 매핑, 누름 효과(링 버스트), 한/영 감지, 클릭용 자모 조합기
    ├── hud.js              # 심플/게이지 HUD
    ├── filter.js           # 커스텀 덱 1차 필터 (프로필 · 허용 목록 · 반복/도배 검사)
    ├── storage.js          # localStorage 기록 · 설정 · 커스텀 덱, JSON 내보내기
    ├── mentalDefense.js    # 🛡️ 멘탈 방어전 (캔버스 낙하 · 파티클 · 스트레스 게이지 · 특수 아이템 · 보스 · 속마음 팝업 · FEVER · 위기 연출)
    └── app.js              # 모드 전환, 엔진·UI 배선, 결과 카드, 커스텀 덱 모달
```

---

## 데이터 파일 형식 (요약)

- **`data/sentences.json`** — `{ deckId, title, description, splitRule: { deckIdPattern, note }, categories: [{ slug, category, title }], items: [{ id, category, text }], additionalDecks: [ 같은 형식의 추가 단문 팩 ... ] }`

### 단문 덱 분할 규칙 (003-3 · 003-4)

- 15문장을 문장에 이미 있는 `category` 로 6개 덱으로 나눕니다. 새 `deckId` 는 **`dad-daily-<slug>`** 규칙입니다.

| 카테고리 | slug | deckId | 문장 수 |
| --- | --- | --- | --- |
| 육아 | `parenting` | `dad-daily-parenting` (기본) | 2 |
| 회사 | `work` | `dad-daily-work` | 3 |
| 가계 | `money` | `dad-daily-money` | 2 |
| 집안일 | `chores` | `dad-daily-chores` | 2 |
| 건강 | `health` | `dad-daily-health` | 2 |
| 일상 | `daily` | `dad-daily-daily` | 4 |
| (기존 전체 덱 · 호환용) | — | `dad-daily` | 15 |

**아이 입장 '잔소리 스트레스 타파' 단문 (003-4, `additionalDecks[0]`, 전체 `deckId: kid-nagging`)** — 15문장, 공감형·유쾌한 반격형, 건전한 수위.

| 카테고리 | slug | deckId | 문장 수 |
| --- | --- | --- | --- |
| 잔소리 반격 | `counter` | `kid-nagging-counter` | 5 |
| 학교·학원 | `school` | `kid-nagging-school` | 5 |
| 방학·일상 | `vacation` | `kid-nagging-vacation` | 5 |
| (전체 덱) | — | `kid-nagging` | 15 |

- 덱 목록 순서: 아빠 분할 6 → 아이 분할 3 → (커스텀) → 아이 전체 `kid-nagging` → 기존 `dad-daily`(맨 뒤). 아이 덱 기록은 `kid-nagging-*` / `kid-nagging` 으로 저장되어 `dad-daily*` 기록과 충돌하지 않습니다.

- 각 판은 시작할 때마다 문장 순서를 **셔플**(Fisher–Yates)합니다.
- **기존 기록 호환**: `deckId: "dad-daily"` 로 저장된 예전 기록은 지우거나 바꾸지 않으며, 전체 15문장 덱(`40대 일상 단문 · 전체 15문장`)을 덱 목록 맨 뒤에서 고르면 그대로 조회·표시됩니다. 새 분할 덱의 기록은 각자의 `dad-daily-<slug>` 로 저장됩니다.
- 카테고리를 바꾸거나 늘리려면 `sentences.json` 의 `categories` 와 문장의 `category` 값만 고치면 됩니다(항목이 없는 카테고리는 목록에서 빠짐).
- **`data/words.json`** — `{ decks: [{ deckId, title, emoji, items: [낱말...] }] }` — 003-4 에서 `kid-nagging`(🙉 아이 잔소리 타파, 24낱말: 요청서 16단어 포함) 추가.
- **`data/stressWords.json`** — `{ deckId: "stress-defense", title, description, categories: [{ id, title, emoji, words: [...] }], specials: [{ word, type: "slow"|"nuke"|"heal", icon, label, durationMs?, speedFactor?, heal?, stressDrop?, stressPerWord? }], bosses: [보스 단어...], quips: { 단어: 속마음 한마디 }, quipFallback: [...], fever: { threshold, durationMs, extendMs, maxMs, multiplier }, roles: { dad, kid } }` — 최상위 categories·specials·bosses·quips·quipFallback 은 **40대 가장(dad, 기본값)** 이 그대로 쓰고, `roles.kid` 가 같은 키를 덮어써 **자녀(kid)** 역할(잔소리·학교·학원·방학 단어 40개 · 보스 `시험기간`·`성적표발표`·`방학숙제폭탄`·`학부모상담`·`휴대폰압수` · 아이템 `휴강`·`자유시간`·`용돈인상` · 속마음 팝업 · 문구 `badge/statusText/introTitle/introDesc/clearedTitle/overTitle`)을 구성합니다. 속마음 문구는 `quips` / `quipFallback` 만 고치면 바로 반영됩니다.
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
| `jpt.settings` | `{ schemaVersion, theme, sound, hud, keyboardVisible, keyboardTheme, mentalRole }` (`sound`: `off` · `thock` · `clicky` · `typewriter` · `bogeul` · `ppyong` · `tongtong` · `ttalkkak`, `mentalRole`: `dad` · `kid`, 기본 `dad`) |
| `jpt.records` | `{ schemaVersion: 1, updatedAt, records: [...] }` 최근 500건 |
| `jpt.customDecks` | `{ schemaVersion, updatedAt, sentences: [], words: [], stressWords: [] }` |

기록 1건: `{ mode, deckId, cpm, accuracy, errorCount, timestamp(epoch ms), streak, sessionDuration, isCustomDeck, charErrors?, score? }`

---

## 로드맵

### 멀티플랫폼 확장 로드맵 (순서대로)
1. **웹 (PC · 모바일 반응형 연동)** — 현재 v1. 정적 번들(`index.html` + `css/` + `js/` + `data/`) 하나로 PC·모바일 브라우저에서 동작합니다.
2. **피클 스토어 (미니앱 버전)** — 외부 CDN 없이 정적으로 동작하는 코어를 그대로 Pickle 미니앱 화면으로 탑재합니다.
3. **토스 미니앱 (앱 버전)** — 같은 정적 코어를 Toss 미니앱 WebView 컨테이너에 맞춰 패키징합니다.
4. **Android / iOS 네이티브 앱 (추후 연습)** — WebView 래퍼 또는 네이티브 포팅으로 확장합니다.

> 코어는 외부 CDN·외부 음원·웹폰트·분석 도구 의존성이 0 이라, 위 2~4 단계에서 정적 번들을 그대로 감싸는 방식으로 이식할 수 있습니다.

### v1 (현재)
- 낱말 · 단문 · 장문 · 🛡️ 멘탈 방어전 (탭 순서 · 아이콘 · 기본 탭 낱말)
- **인라인 타자 표시(표시 = 입력 통합)** — 별도 입력창 상자 제거, 타깃 박스 안에서 정타·오타·조합·캐럿·완료 배지 표시, 타깃 박스 클릭 → 포커스 링
- 한/영 키 **즉시 토글**(`keydown` + `keyup` 폴백 + 중복 토글 가드), 멘탈 방어전 IME 꼬리(`물` 잔류) 제거
- 한글 IME 조합 판정, 자소 CPM, 정확도, 콤보, Backspace 복구
- 완료 후 `Space`/`Enter` 명시적 진행 + 타수 타이머 일시정지, 진행음/완료 '띵' 벨, 결과 카드 `Enter` 다음 덱
- 단문 카테고리 분할 덱(2~4문장 · 셔플) 완주형 진행(6차), 기존 전체 15문장 덱 호환 유지, 낱말 덱 전체 완료 시 결과 카드
- 멘탈 방어전 락온(앰버/골드 조준선) → `Enter`/`Space` 격파
- 멘탈 방어전 업그레이드 — 특수 아이템(`칼퇴` 슬로우 35%·5초 / `연차` 전체 소거 / `보너스` 목숨+1(최대 3)·스트레스 -15%p), 보스 단어(HP 2~3 · HP 바·핍 · 최후의 한 방 스트레스 -12%p · 보너스 점수), 40대 속마음 팝업(`data/stressWords.json` 편집), 🔥 FEVER TIME(5콤보 · 6초 · ×3 · 파티클 2배 · 연장 · 재점화), 위기 연출(목숨 1 심장박동 비네트 · 하단 22% DANGER 흔들림·태그)
- 5차 개선 — 덱 완료 → 결과 카드 → `Enter`로 다음 덱 이어서(다음 덱 이름·개수 안내 문구 `#resultNextHint`, 단문 덱 1개일 때 재시작 안내), 가상 키보드 숨김 시 멘탈 방어전 캔버스 세로 확장(높이 전환 중에도 `resize()` · 떨어지는 단어 비율 보정)
- **6차 개선 (003-3)** — 테마 맞춤 캐릭터 배너(라이트 시안 2 / 다크 시안 3, 슬롯 높이 CSS 변수 분리), 타건음 4종(보글보글 · 뿅뿅 · 통통 · 딸깍, ±3% 피치 랜덤), 단문 카테고리 분할 덱(`dad-daily-<slug>`) + 셔플(기존 `dad-daily` 기록 호환), 파비콘 · OG/Twitter 메타 · 결과 카드 `📤 공유`(Web Share API), 테스트 레포 포함 + GitHub Actions
- **7차 개선 (003-4)** — 아이 입장 '잔소리 스트레스 타파' 덱 추가(낱말 `kid-nagging` 24개 · 단문 `kid-nagging-counter/school/vacation` 각 5문장 + 전체 `kid-nagging` 15문장), 멘탈 방어전 **역할 선택 `[👨 40대 가장]` / `[🎒 자녀]`** 분리(역할별 단어 풀·보스·특수 아이템·속마음 팝업·인트로/클리어 문구·HUD 배지·강조 색감, 기본 `dad` 호환 유지, `settings.mentalRole` 저장, 자녀 기록 `deckId: stress-defense-kid`)
- HUD 2종(심플 / 속도계 게이지), 타건음 4종 → 8종(6차), 가상 키보드 누름 효과 + 색상 테마 5종 + 한/영 키캡 전환/배지
- 결과 요약 카드(+ 기록 복사), `localStorage` 기록(최근 500건)
- 커스텀 덱 + 1차 필터 + JSON 내보내기
- 캐릭터 배너 광고 슬롯(상단 / 결과 하단, 6차), 다크·라이트 테마
- 모바일 반응형(360~390px 좁은 화면 리듬, `env(safe-area-inset-bottom)`)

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
- 외부 CDN·추적 도구·외부 이미지를 사용하지 않습니다(배너·파비콘·OG 이미지는 레포 `assets/` 로컬 자산).
