# 일단 눌러보는 타자 — v1 SPEC

- 정리일: 2026-12-25 (003-3 반영: 배너·타건음 4종·단문 덱 분할·공유/OG·테스트 포함 · 003-4 반영: 아이 잔소리 타파 덱·멘탈 방어전 역할 분리 · 003-5 반영: 장문 3줄+`… 외 N줄`·멘탈 방어전 5단계+∞ 무한 모드·인증 카드 PNG · 003-6 반영: 멘탈 방어전 인트로 축약·`? 규칙` 패널·UI 마감(disabled·토스트·로딩)·다크 배너 크롭 보정·문서 정합성 · 003-7 반영: 장문 마지막 줄 Enter 결과 카드 표시(IME Enter·이중 소비 가드·`block:"start"` 스크롤·열림 강조)·`다음 줄 ⏭`/`다음 작품 ⏭` 분리)
- 상태: v1 구현 완료 (정적 웹 · 빌드 없음)
- 문서 목적: 구현된 v1 의 동작 규칙과 데이터·저장 스키마·디자인 토큰을 한 곳에 고정한다.

---

## 1. 한 줄 컨셉 및 목표

- 설치·로그인 없이 브라우저에서 바로 시작하는 레트로·클린 웹 타자 연습.
- 기존 타자 연습의 재미(낱말·단문·장문·낙하 단어 게임)는 살리되, 연습 문장을 **40대 가장의 일상·자조 유머**와 **저작권 안전 고전/공유저작물**로 구성한다.
- 「일단 눌러보는 40대」 시리즈와 같은 세계관(따뜻한 밤 실내 · 레트로 클린)을 쓰며, 쇼츠 소재(타수 측정, 멘탈 방어전 점수 등)와 자연스럽게 연계한다. 쇼츠 공유용 **기록 복사** 버튼을 결과 카드에 둔다.
- 서비스명: **일단 눌러보는 타자**

## 2. 공개·배포 및 수익화 원칙

- 유료 광고 탑재를 고려해 **커스텀 도메인 / 자체 호스팅** 환경에 배포할 수 있는 정적 웹 구조(`index.html` + `css/` + `js/` + `data/`)로 유지한다.
- GitHub 는 소스 버전 관리·리뷰 및 테스트 미리보기 용도로 활용한다. (GitHub Pages: `main` / `/ (root)`)
- 외부 CDN·웹폰트 로딩·분석 도구·이미지에 의존하지 않는다.
- 레이아웃 단계에서 타자 입력 영역·가상 키보드·멘탈 방어전 캔버스를 침범하지 않는 **광고 슬롯**을 미리 예약한다(§8).

## 3. 모드 구성 (4종)

| 모드 | 내부 mode | deckId | 내용 |
| --- | --- | --- | --- |
| 🔤 낱말 연습 (기본 탭) | `word` | `home` · `work` · `market` · `school` · `kid-nagging` (+ `custom-word`) | 주제별 낱말 묶음 (003-4 `kid-nagging` 24낱말 추가) |
| 💬 단문 연습 | `short` | `dad-daily-<slug>` (카테고리 분할) · `dad-daily` (기존 전체 15문장, 호환용) · `kid-nagging-<slug>` (아이 잔소리 타파 분할 3종) · `kid-nagging` (아이 전체 15문장) (+ 커스텀 시 `custom-short`) | 40대 일상·자조 유머 15문장 + 003-4 아이 입장 잔소리 타파 15문장을 카테고리별 5문장 덱으로 분할, 판마다 셔플 |
| 📜 장문 연습 | `long` | `anthem-kr` · `seosi` · `azalea` · `green-grapes` · `dad-essay-01` | 저작권 안전 고전/공유저작물 + 자체 수필 |
| 🛡️ 멘탈 방어전 | `mental` | `stress-defense` (40대 가장, 기본) · `stress-defense-kid` (자녀, 003-4) (+ 커스텀 멘탈 단어 포함 풀) | 역할 선택(`[👨 40대 가장]` / `[🎒 자녀]`) 후 떨어지는 스트레스 단어 격파 게임 |

- **탭 순서**: `낱말 연습` → `단문 연습` → `장문 연습` → `🛡️ 멘탈 방어전` (각 탭에 맞는 아이콘 `🔤` `💬` `📜` `🛡️` + `aria-label`, 초기 로드 시 낱말 연습이 활성).
- **`deckId` 통일**: `sentences.json` · `words.json` · `longTexts.json` · `stressWords.json` 모두 `deckId` 를 가지며, 기록은 `(mode, deckId)` 단위로 집계한다.
- 모드 탭은 `<button role>` 없이 `aria-pressed` 로 현재 모드를 표시한다.

### 3-1. 단문 연습
- **카테고리별 분할 덱 (003-3)**: `data/sentences.json` 의 `categories [{ slug, category, title }]` 를 기준으로 15문장을 6개 덱으로 나눈다(육아 2 · 회사 3 · 가계 2 · 집안일 2 · 건강 2 · 일상 4). 새 **`deckId` 규칙은 `dad-daily-<slug>`** — `dad-daily-parenting` · `dad-daily-work` · `dad-daily-money` · `dad-daily-chores` · `dad-daily-health` · `dad-daily-daily`. 기본 단문 덱은 목록 첫 번째(`dad-daily-parenting`).
- **판마다 셔플**: `loadShortDeck()` 이 덱의 문장 순서를 Fisher–Yates 로 섞어 고정 순서 암기를 막는다(분할 덱·전체 덱·커스텀 덱 모두). 분할 덱은 최대 4문장이라 한 판이 가볍고 바로 결과 카드에 도달한다.
- **기존 기록 호환**: 과거에 저장된 `deckId: "dad-daily"` 기록과 충돌하지 않도록 전체 15문장 덱은 `deckId: "dad-daily"` 그대로, 제목 `40대 일상 단문 · 전체 15문장` 으로 덱 목록 **맨 뒤**에 유지한다. 과거 기록은 그대로 `getRecordsFor("short", "dad-daily")` / `getSummary("short", "dad-daily")` 로 조회·표시되며, 새 분할 덱 기록은 각자의 `dad-daily-<slug>` 로 저장된다.
- **아이 입장 단문 (003-4)**: `data/sentences.json` 의 `additionalDecks[0]`(`deckId: kid-nagging`, 15문장, 카테고리별 5문장)을 같은 규칙으로 분할합니다 — `kid-nagging-counter`(잔소리 반격) · `kid-nagging-school`(학교·학원) · `kid-nagging-vacation`(방학·일상) · 전체 `kid-nagging`(15문장). 덱 목록 순서는 아빠 분할 6 → 아이 분할 3 → (커스텀) → `kid-nagging` → `dad-daily`(맨 뒤)이며, 아이 덱 기록은 `kid-nagging*` 으로 저장되어 `dad-daily*` 기록과 충돌하지 않습니다.
- 덱의 문장 전체를 한 판으로 이어서 연습한다. 진행 칩·힌트에 `문장 3 / 3` 처럼 현재 위치를 보여 준다. `다음 문장` 건너뛰기 / `다시 도전` / 드롭다운으로 덱 변경(카테고리 단문 6종 + 전체 15문장 + `내 커스텀 단문`).
- 문장을 끝까지 입력해 완료(ready) 상태가 되면, `Space` 또는 `Enter` 로 다음 문장으로 넘어간다. **오타가 남았거나 일부만 입력한 상태에서도** 1글자 이상 쳤다면 `Enter`(언제든) · `Space`(문장 끝까지 친 뒤 또는 완료 상태)로 다음 문장으로 넘어갈 수 있고, 틀린 글자와 건너뛴 남은 글자는 오타 수에 반영되어 정확도가 내려간다. **마지막 문장에서 `Space`/`Enter` 를 누르면** 맑은 완료 알림음('띵')과 함께 결과 카드가 나타난다(문장 1개마다 결과 카드가 먼저 뜨지 않는다). 결과 카드에서는 `Enter` 또는 다음 덱 버튼으로 다음 단문 덱을 이어서 시작한다 — 단문 덱이 1개뿐일 때(커스텀·분할 덱이 없고 전체 덱만 있는 상태) 버튼이 `단문 덱 다시 하기`, 안내가 `Enter로 같은 단문 덱(40대 일상 단문)을 처음부터 다시 시작해요 · 지금은 단문 덱이 이 1개뿐이에요.` 로 표시된다.
- **인라인 표시**: 별도 입력창 상자(`.type-input-bar`) 없이 `#typingTarget` 박스 안에서 정타(밝음)·오타(빨강 + 물결 밑줄 + 옅은 배경)·조합 중(파랑)·대기(흐림)와 캐럿이 그려지고, 완료 시 타깃 박스가 초록빛으로 맥박친다. 완료 안내는 아래 힌트 줄이 담당하며 타깃 문자열 안에 배지를 넣지 않는다(중앙 정렬 밀림 방지).

### 3-2. 낱말 연습
- 덱의 낱말을 **무작위 순서**로 한 판(덱 전체 10~12개) 진행한다. 진행 칩·힌트에 `낱말 4 / 10` 을 보여 준다.
- 낱말을 끝까지 치면 완료(ready) 상태가 되고 `Space` 또는 `Enter` 로 다음 낱말로 넘어간다. **오타가 있거나 일부만 입력한 상태에서도** 1글자 이상 쳤으면 `Space`/`Enter` 로 다음 낱말로 넘어갈 수 있고, 틀린 글자와 건너뛴 남은 글자는 오타 수에 반영되어 정확도가 내려간다. **낱말 앞의 공백은 무시**한다(습관적으로 누른 스페이스 대응).
- 덱의 **모든 낱말**을 마치면 그때 판이 끝나며(무한 반복하지 않는다) 결과 카드(타수·정확도·오타·최고 콤보·최고/직전 대비)가 나타난다. 결과 카드의 다음 버튼은 `다음 낱말 덱: 🎒 아이 학교 ▶` 처럼 **다음 덱 이름**을 표시하고, 하단 안내(`#resultNextHint`)가 `Enter로 다음 낱말 덱 🎒 아이 학교 (낱말 11개) 이어서` 를 보여 준다. `Enter`/버튼은 **다음 덱**으로 이동해 바로 시작하고(`집안일 → 결과 → 회사 → 결과 …`), `다시 도전` 은 같은 덱을 다시 시작한다.
- 인라인 표시는 단문과 같다(타깃 박스 안에서 바로 입력, 완료 시 초록 테두리 맥박, 타깃 문자열 안 배지 없음).

### 3-3. 장문 연습
- 작품의 줄(`lines`)을 한 줄씩 차례로 입력한다. 줄을 끝까지 치면 완료(ready) 상태가 되고 `Space` 또는 `Enter` 로 다음 줄로 넘어간다. 오타·미완성 상태에서도 1글자 이상 쳤으면 `Enter`(언제든) · `Space`(줄 끝까지 친 뒤)로 다음 줄로 넘어갈 수 있다. 진행 칩·힌트에 `줄 3 / 16` 을 보여 준다.
- **3줄 표시 + 박스 바깥 `… 외 N줄` (003-5)**: 본문 박스(`#poemBox`) 안에는 **현재 줄 + 다음 2줄 = 최대 3줄**만 보여 준다(남은 줄이 3줄 미만이면 있는 만큼만, 이전 완료 줄은 박스에서 뺌). **`… 외 N줄`** 문구는 박스 **바깥쪽** `#poemMore`(`.poem-more`, 박스 바로 아래 오른쪽 정렬)에 표시하고 남은 줄이 없으면 숨긴다(N = `전체 줄 − (현재 줄 번호 + 2)`). 상단 진행 칩도 `줄 X / Y · 남은 N줄` 로 남은 줄 수(현재 줄 뒤 남은 줄)를 함께 보여 준다. 박스 안에는 순수 타이핑할 3줄만 남는다.
- `Space`/`Enter` 는 완료 상태에서 `preventDefault()` 로 기본 동작(공백·줄바꿈 삽입)을 막고, 다음 줄 첫 글자 앞에 공백이 스며들지 않는다(IME/모바일 잔여 공백도 엔진이 제거).
- `Enter`/줄바꿈 입력은 글자로 취급하지 않는다(진행 키). 활성 줄은 왼쪽 액센트 바(완료 시 초록빛), 다음 줄은 반투명으로 보여 준다(활성 줄이 항상 `#poemBox` 의 첫 자식). 활성 줄 안에서 정타·오타·조합·캐럿이 인라인으로 그려지고, 완료 시 `#poemBox` 가 초록빛으로 맥박친다(활성 줄에 인라인 배지 없음).
- 마지막 줄에서 `Space`/`Enter` 를 누르면 완료 알림음('띵')과 함께 결과 카드가 나타난다.
- **결과 카드 표시 보강 (003-7)**: 결과 카드가 열리면 `scrollIntoView({ behavior: "smooth", block: "start" })`(`.result-card` `scroll-margin-top: 12px`)로 카드 제목·지표부터 화면 위쪽에 맞추고, `is-fresh` 클래스로 1.4초간 테두리·글로우를 강조한다. 결과 카드가 열린 직후 `RESULT_ENTER_GUARD_MS = 400`ms 안의 `Enter` 는 이중 소비하지 않는다(한글 IME 는 Enter 한 번에 `keydown` 이 두 번 오거나 잔여 Enter 가 도착함). 조합 중 Enter 가 `keyCode 229` · `key: "Unidentified"` · 빈 `code` 로 오면 `compositionend` 에서 글자 변화 없이 조합만 닫혔을 때(`isImeImplicitAdvance`, 최근 250ms IME keydown · 입력 포커스 · `input.value === target`) 진행으로 보고, `beforeinput` 의 `insertLineBreak`/`insertParagraph` 도 Enter 로 처리한다. `isAdvanceKey` 는 `keyCode/which 13` 도 Enter 로 본다. 판이 끝난 뒤 힌트는 `완료! 결과 카드를 확인하세요`.
- **장문 전용 버튼 2개 (003-7)**: `#skipBtn` (`다음 줄 ⏭`)은 다음 줄로만 이동하고 마지막 줄에서는 `disabled`(누르면 아무 일도 없음). `#skipWorkBtn` (`다음 작품 ⏭`)은 장문 모드에서만 보이고 몇 번째 줄이든 바로 다음 장문 덱의 첫 줄로 이동한다. 단문(`다음 문장 ⏭`)·낱말(`다음 낱말 ⏭`)은 기존과 같다.
- 저작권 메타: 각 덱에 `licenseNote`, `sourceRef`, `checkedAt` 필수. 칩의 `title`(툴팁)에도 출처·확인일을 노출한다.
  - 애국가(1~4절) — `author: "작사 미상(공공저작물)"`
  - 윤동주 〈서시〉, 김소월 〈진달래꽃〉, 이육사 〈청포도〉 — 저작권 만료(퍼블릭 도메인)
  - 〈40대 가장의 주말 오전〉 — 자체 작성 오리지널 텍스트

### 3-4. 🛡️ 멘탈 방어전 (구 '산성비' 리뉴얼)
- **핵심 정서**: "오늘 받은 스트레스, 키보드로 다 쳐서 날린다."
- **전용 스트레스 단어 풀** (`data/stressWords.json`, 4개 카테고리 + 커스텀 멘탈 단어)
  - 회사: 야근 · 마감 · 회식 · 눈치 · 수정요청 · 지각 · 팀장호출 · 회의연장 · 버그 · 장애 · 긴급점검
  - 돈·고지서: 카드값 · 대출이자 · 관리비 · 공과금 · 자동차세 · 할부 · 갱신 · 물가상승
  - 집·일상: 분리수거 · 층간소음 · 설거지 · 허리통증 · 흰머리 · 택배분실 · 배터리1%
  - 가족·육아: 시험기간 · 학부모상담 · 학원비 · 준비물 · 말대꾸

- **역할 선택 (003-4)**: 멘탈 방어전 패널 맨 위 `역할` 스위치 `[👨 40대 가장]` / `[🎒 자녀]`(`#mdRoleSwitch`, `.md-role-btn`, `aria-pressed`), 현재 역할 배지(`#mdRoleBadge`), 상태 문구(`#mdRoleStatus`), 컨테이너 `#mentalPanel[data-md-role="dad"|"kid"]`. 기본값은 `dad`(기존 호환), 선택은 `settings.mentalRole` 에 저장합니다. 진행 중 역할을 바꾸면 그 판은 멈추고 새 역할의 인트로 오버레이로 돌아갑니다.
  - **40대 가장 (`dad`, `deckId: stress-defense`)**: 최상위 4개 카테고리(31단어) · 아이템 `칼퇴`(slow)·`연차`(nuke)·`보너스`(heal) · 보스 `연말정산`·`전사장애`·`총체적난국`·`감사실사`·`긴급패치` · 40대 속마음 팝업 · 기본 앰버/골드 톤.
  - **자녀 (`kid`, `deckId: stress-defense-kid`)**: `roles.kid` 의 4개 카테고리(잔소리·학교·학원·속마음 반격·집·방학, 40단어) · 아이템 `휴강`(slow, ❄ 휴강 슬로우 5.0s)·`자유시간`(nuke)·`용돈인상`(heal, 목숨+1·-15%p) · 보스 `시험기간`·`성적표발표`·`방학숙제폭탄`·`학부모상담`·`휴대폰압수` · 자녀 속마음 팝업(`quips` 28 · `bossQuips` 5 · `quipFallback` 8) · 인트로/클리어/종료 문구(`introTitle`·`introLead`·`introDesc`·`clearedTitle`·`overTitle`) · 은은한 민트/티일 강조색(`.mental-panel[data-md-role="kid"]` 에서 `--accent`·`--accent-soft`·`--hot`·`--gold` 와 캔버스 테두리만 덮어씀, 라이트/다크 테마·배너 2종 유지).
  - 두 역할 모두 `fever` 규칙과 20개 격파·목숨 3·레벨/점수 규칙은 동일하게 공유합니다. 커스텀 멘탈 단어는 어느 역할의 풀에도 함께 붙습니다.
- **규칙(구현 수치)**
  - 스트레스 지수: 100% 시작. 단어 격파 시 −5%p, 단어를 바닥에 떨어뜨리면 +4%p (최대 100%). **20개를 격파해 0% 가 되면 클리어** → *"오늘 하루, 잘 버텼다!"*
  - 목숨: 3개(♥♥♥). 단어가 바닥에 닿으면 −1, 0이면 종료 *"오늘은 여기까지…"*.
  - 레벨: 격파 5개마다 +1 (최대 10). 낙하 속도 `26 + (Lv−1)×9 px/s`(±15% 랜덤), 생성 간격 `max(650, 1500 − (Lv−1)×110) ms`, Lv1 은 4글자 이하 단어만, Lv2 는 5글자 이하, Lv3+ 전체.
  - 동시에 화면에 최대 7개.
- **타격감 4종**
  1. **파편 폭발** — 단어 완성·제거 순간 색상 파티클 26~46개 + 링 확산 + 미세한 화면 셰이크(`shake` 키프레임 · 캔버스 진동) + 섬광(`stressShatter` 키프레임)
  2. **격파 효과음** — Web Audio API 합성(버블 팝 + 파편 하이패스 노이즈 + 콤보 단계별 스파클), 놓침은 낮은 쿵, 클리어는 아르페지오 (무음 선택 가능)
  3. **스트레스 지수 게이지** — 상단 `100% → 0%`, 0% 달성 시 클리어 연출(골드 축포 + 오버레이)
  4. **콤보 진화** — 연속 격파 시 파편·콤보 배지 색이 **앰버 → 네온 오렌지 → 골드**, 점수 배수 `×1 → ×2(콤보 5+) → ×3(콤보 10+)`. 점수 = `(100 + 글자수×20) × 배수`
- **입력**: 숨김 `<input>`(한글 IME) 사용. 떨어지는 단어와 **정확히 일치하는 입력이 되면 락온(앰버/골드 타깃 글로우 + 바깥 조준선 + `Enter / Space!` 캡션)**으로 표시하고, 그 상태에서 **`Enter` 또는 `Space` 를 눌러야** 격파된다(파편 폭발·효과음·점수·스트레스 감소·콤보 증가). 타자만으로 자동 격파되지 않는다. `Space` 는 `preventDefault()` 로 입력창에 공백을 남기지 않는다(물리 키보드·가상 키보드 모두).
- **하단 컴팩트 리드아웃**: 별도 입력창 상자(`.type-input-bar`/`.md-input-bar`)를 두지 않고, `#mdCanvasWrap` 캔버스의 하단 가장자리(`.md-readout`)에 한 줄 입력 미러(`#mdMirror`)와 숨김 `#mdInput` 을 붙인다. 바닥선은 리드아웃 높이(`FLOOR_INSET 42px`)만큼 위에 그린다. 모바일 키보드가 올라와도 게임 화면이 밀리지 않는다.
- **IME 꼬리 정리(마지막 음절 잔류 버그 방지)**: 마지막 음절이 조합 중인 상태(`준비물` → `물` 이 IME 조합 버퍼에 있는 상태)에서 `Enter`/`Space` 로 격파하면 ① `preventDefault()` ② 내부 `typed`/`composing` 즉시 비움 ③ OS IME 조합 세션 강제 종료(`blur()` → `value=""` → `setTimeout` 다음 틱에 `value=""` + 제출 직전 입력창에 포커스가 있었고 Mental Defense 가 running 이며 모달이 없을 때만 `focus({preventScroll:true})`) ④ **IME 꼬리 억제 창**(450ms)을 열어 뒤따르는 `compositionend`/`input`(예: `물`)을 무시하고 다시 들어온 글자도 `input.value=""` 로 지운다. 억제 창은 시간이 지나거나, 새 `compositionstart` · 다른 키 입력 · 가상 키보드 입력이 오면 해제된다.
- 확정된 값이 어떤 단어의 앞부분도 아니면 놓친 입력(오타 +1, 콤보 리셋)으로 처리하고 입력을 비운다.
- **모바일**: 캔버스(하단 리드아웃 포함)를 누르면 숨김 input 이 포커스되어 기기 키보드가 열린다. 가상 키보드 클릭도 지원하며, 가상 키보드의 `Enter`/`Space` 도 락온 단어를 격파한다.
- **키보드 숨김 시 세로 확장**: 가상 키보드가 숨겨진 동안(`html[data-kb-visible="false"]`)에는 `#mdCanvasWrap` 높이가 데스크톱 `clamp(460px, 60vh, 580px)` · 태블릿(≤640px) `clamp(400px, 56vh, 520px)` · 좁은 모바일(≤400px) `clamp(380px, 58vh, 480px)` 로 커진다(각 `dvh` 폴백 포함). 키보드가 표시되면 기본 높이(340 / 280 / 256px)로 돌아오며, `transition: height 0.22s ease`(`prefers-reduced-motion` 에서는 즉시)로 전환한다. 전환 중·직후에는 `ResizeObserver` · `transitionend` · `app.mental.resize()` 로 캔버스를 다시 맞추고, `resize()` 는 떨어지는 단어의 세로 위치를 높이 비율로 보정해 바닥 아래로 밀려 갑자기 놓침 처리되지 않게 한다(`floor` · `dangerLine` 은 `height − FLOOR_INSET` 로 매 프레임 계산).
- **정확도**: `격파 수 ÷ (격파 수 + (놓친 입력 + 바닥에 떨어뜨린 단어)) × 100`.
- **특수 아이템 · 보스 · 속마음 팝업 · FEVER · 위기 연출**은 §3-5 참고(Lv·낙하 속도·기본 격파 규칙은 위 값을 그대로 유지).

### 3-5. 🛡️ 멘탈 방어전 업그레이드 5종

**(1) 특수 아이템 단어 (역전 쾌감)**
- `data/stressWords.json` 의 `specials` 정의(역할별로 `roles.kid.specials` 가 덮어씀). 일반 격파 4번(`SPECIAL_KILL_CADENCE`)마다 다음 생성이 특수 아이템으로 바뀌며 **화면에 하나만**, **보스와 겹치지 않게** 생성된다(순서는 40대 가장 `칼퇴` → `연차` → `보너스` / 자녀 `휴강` → `자유시간` → `용돈인상` 순환, 한 판이 새로 시작되면 다시 첫 아이템부터).
- 글램 골드/에메랄드 글로우 + 아이콘 태그(`❄` `💥` `💚`)로 표시. 락온 → **`Enter`/`Space` 명시 제출** 규칙과 IME 꼬리 억제는 일반 단어와 동일.
- **`칼퇴`(slow)**: 모든 낙하 단어를 **35% 속도(`speedFactor 0.35`)로 5초(`durationMs 5000`)** 느리게 한다. 캔버스에 찬 청록 틴트, `❄ 칼퇴 슬로우 5.0s` 카운트다운 배지(`#mdSlowBadge`), 래퍼 `.slow-mo`.
- **`연차`(nuke)**: 화면에 떠 있는 **모든 일반 스트레스 단어를 동시에 소거**(단어당 스트레스 -5%p, 0%에서 깔끔히 완료). 소거된 단어마다 70ms 시차로 파편이 연쇄 폭발(`pendingBursts`), 이중 충격파 링, 콤보·격파 수·점수 가산(콤보 가산으로 FEVER 가 연장될 수 있음).
- **`보너스`(heal)**: **목숨 +1 (최대 3)**, **스트레스 -15%p**. 에메랄드 파편·차임.
- 일반 격파처럼 격파 수·콤보에는 가산되지만, 자체로는 스트레스를 줄이지 않는다(보너스 제외). 놓쳐서 바닥에 떨어지면 **벌점 없음**(조용히 사라짐).

**(2) 보스 단어 (대형 스트레스)**
- `bosses` 목록의 단어(`연말정산` · `전사장애` · `총체적난국` · `감사실사` · `긴급패치` 순환). 격파 8번(`BOSS_KILL_CADENCE`)마다 다음 생성이 보스로 바뀜(한 번에 하나, 아이템과 겹치지 않음).
- HP는 글자 수에 따라 2~3(`5자 이상 = 3`). 더 큰 필(굵기 900, 26px, 높이 58), 붉은 테두리·아우라, **단어 바로 위 HP 바 + HP 핍**. 낙하 속도는 같은 레벨 기본 속도의 78%.
- 제출 1번 = **HP 1 데미지**(작은 파편 + 흔들림 + 균열음 `playBossHit`, 점수 50×배수). 최후의 한 방: **대형 폭발(파편 72×2층) + 이중 충격파 링 + 강한 화면 흔들림 + 스트레스 -12%p + 보너스 점수 `(600 + 글자수×40)×배수` + 승리 화음 `playBossDown` + 보스 속마음 팝업**. IME 꼬리 억제(`forceClearIme` 450ms 창)를 타격마다 적용해 마지막 음절이 남지 않는다.
- 보스가 바닥에 닿을 때: 목숨 -1, 스트레스 **+8%p**, 콤보 리셋, FEVER 종료.

**(3) 40대 속마음 팝업**
- 단어 격파 지점 위에 한마디가 떠올라 위로 흐르며 1.2초만에 사라짐(짙은 필 + 골드 테두리, 앞에 떨어지는 단어를 가리지 않음).
- 문구는 `data/stressWords.json` 의 `quips`(단어→문구) 우선, 없으면 `quipFallback` 풀에서 고름. 보스는 `bossQuips` 가 있으면 그것을 우선.
- 팝업은 캔버스에 그리며 입력을 방해하지 않는다.

**(4) 🔥 FEVER TIME**
- **5콤보(`fever.threshold 5`) 도달 시 6초(`durationMs 6000`)**, 최대 10초(`maxMs`)까지 격파할 때마다 +1.5초(`extendMs`) 연장. 실패·놓침·바닥 낙하로 콤보가 끊기면 종료, 콤보가 남은 상태에서 다시 격파하면 재진입.
- 효과: 점수 배수 **×3**(콤보 배수 대체), **파티클 2배**(골드/화이트 스파크 팔레트), 따뜻한 앰버/골드 라디얼 글로우, `🔥 FEVER ×3` HUD 배지 + 줄어드는 타이머 바(`#mdFever`, `#mdFeverFill`), 래퍼 `.fever`, 격파음에 고음 스파클 추가(`playBurst(tier, fever)`), 시작 알림음 `playFever()`.

**(5) 위기 연출**
- **목숨 1개**: 캔버스 가장자리의 붉은 심장박동 비네트(캔버스 진팅 + 래퍼 `.low-life` CSS `mdHeartbeat` 애니메이션). `prefers-reduced-motion: reduce` 에서는 맥동 없이 정적 붉은 틴트만.
- **위험 구역**: 바닥선 위 마지막 **22%**(`DANGER_ZONE_FRAC 0.22`, 최소 44px) 이상인 단어는 `danger` 플래그가 서고 좌우로 바르르 떨리며(그리기 지터) 빨간 `DANGER` 태그가 붙는다.

**디버그 스냅샷**: `mental.getDebug()` — 상태·드롭(종류·HP·danger·hide·sway·fake·revealed)·팝업·슬로우/FEVER 타이머·하트비트·마지막 버스트/아이템/보스 결과·단계(id·speedMul·concurrent·wave·revealLine)·goodPassed/goodMistakes/lastGoodSent/lastGoodMistake/lastFakeTrigger (테스트용 읽기 전용).

### 3-6. 🛡️ 멘탈 방어전 5단계 + ∞ 무한 모드 (003-5)

인트로 오버레이에서 역할별로 해금된 스테이지를 고른다(기본 선택 `Lv.1`, `settings.mentalStage.{dad,kid}` · 최고 해금 `settings.mentalUnlocked.{dad,kid}` 1~6 저장, 6 = `endless` 해금). 기존 테스트·기록 호환을 위해 **기본 시작은 Lv.1 이며 Lv.1 은 003-4 규칙과 완전히 같다**(속도 ×1.0 · 동시 2 · 가림/흔들림/함정 없음 · 특수 4격파 · 보스 8격파 · 속마음 팝업 1.2초). 스테이지 정의는 `js/mentalDefense.js` 의 `MENTAL_STAGES`.

| 단계 | id | 이름 | 속도 배율 | 동시 낙하(일반+좋은 단어) | 가림 확률(안개/점멸/뒷글자) | 흔들림 확률·진폭 | 좋은 단어 | 페이크 가속 | 보스 간격 | 특수 간격 | 생성 기본 간격 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Lv.1 | `lv1` | 워밍업 | ×1.00 | 2 | 0 | 0 | 0 | 0 | 8 | 4 | 1500 ms |
| Lv.2 | `lv2` | 가속 | ×1.30 | 3 | 0 | 28% · 10px(±30%) | 0 | 0 | 8 | 5 | 1400 ms |
| Lv.3 | `lv3` | 가려짐 | ×1.45 | 3 | 45% (40/30/30) | 12% · 8px | 0 | 0 | 8 | 5 | 1350 ms |
| Lv.4 | `lv4` | 함정·혼란 | ×1.60 | 4 | 35% (40/30/30) | 15% · 9px | 22% · +80점 | 15% | 7 | 6 | 1250 ms |
| Lv.5 | `lv5` | 보스 러시 | ×1.75 | 4 | 50% (40/30/30) | 35% · 10px (+ 가려진 단어는 항상 흔들림) | 20% · +80점 | 15% | 5 | 6 | 1150 ms |
| ∞ | `endless` | 무한 모드 | 1.75 + 0.12×(웨이브−1) | 4 → 최대 7 (2웨이브마다 +1) | 50% | 35% · 10px | 20% · +80점 | 15% | 6 | 6 | 1100 ms |

- 생성 간격은 레벨에 따라 `max(spawnMinMs, spawnBaseMs − (레벨−1)×110)` ms, 낙하 속도는 `(26 + (레벨−1)×9) × speedMul` px/s(±15%). (Lv.1 의 `1500/650/110` · `26/9` 는 기존 값 그대로.)
- **동시 낙하**: 화면에 떠 있는 일반 단어(`word`) + 좋은 단어(`good`) 수가 `concurrent` 에 도달하면 새로 생성하지 않는다(보스·특수 아이템도 슬롯이 비어야 생성, 전체 상한 `MAX_DROPS 7` 유지).
- **가려짐 (Lv.3+)**: 일반 단어의 `hide` 가 `fog`(반투명 안개가 흐르며 텍스트 알파 0.45→1 로 서서히 걷힘 · 정적 안개) / `blink`(알파 0.3~1 로 깜빡임) / `tail`(마지막 1글자를 `◼` 로 — 예: `잔소◼`). **안전장치**: 락온(정확히 일치) 또는 입력 중(접두 일치)이면 즉시 선명, **바닥선의 72% 아래(가까운 구간, `REVEAL_FRAC 0.72`)에 오면 자동으로 선명**해져 억울하게 실수하지 않는다. `prefers-reduced-motion: reduce` 에서는 안개 흐름·점멸·흔들림을 멈추고 정적인 반투명 상태로 보여 준다(가림·하단 자동 선명 규칙은 유지).
- **흔들림 (Lv.2+)**: 단어별 `sway` 진폭(px)·주기로 `x = baseX + sin(t)·sway` 지그재그 낙하(좌우 6px ~ 화면 안). Lv.5+ 는 가려진 단어가 항상 흔들리는 복합 기믹, 보스도 흔들림.
- **좋은(함정) 단어 (Lv.4+)**: `data/stressWords.json` 의 `goodWords`(40대 가장: 월급날·칭찬·조기퇴근·인센티브·로또당첨·주말휴가 / 자녀: 칭찬받음·만점·자유방학·치킨당첨·일찍하원·선물받음 — **특수 아이템·보스·일반 단어와 겹치지 않음**). 시각 디자인은 특수 아이템(골드·네온 `★`)과 분리된 **차분한 초록 보호 테두리 + `🌿` 배지 + "🌿 치지 말고 보내기" 캡션**. 락온 후 제출하면 목숨 −1 · 실수 팝업("앗! 좋은 말이었어요 — 치지 마세요!") · 실수 +1 · 콤보 리셋(점수 없음, `goodMistakes`). 잡지 않고 바닥으로 보내면 **보너스 +80점** · "잘 넘겼어요! +80" 팝업 · 충격파 링(목숨·스트레스 변화 없음, `goodPassed`). 놓쳐도 벌점 없음, `연차`(전체 소거)의 소거 대상에서도 제외.
- **페이크 가속 (Lv.4+)**: 해당 단어는 초기 속도 ×0.72 로 느리게 내려오다가 바닥선 위 42% 높이(`FAKE_TRIGGER_FRAC`)를 지나면 한 번만 ×1.7 로 훅 빨라진다(`fake` · `fakeDone`).
- **보스 러시 (Lv.5)**: 보스 간격 5격파(기본 8), 복합 가림+흔들림, **반투명 속마음 팝업** — 속마음/보스 팝업이 더 크고(15px·32px 필) 반투명(알파 0.62, 배경 55%)하며 2.2초(`THOUGHT_POPUP_MS`)간 화면 일부를 덮는다. 스트레스 0% 달성(클리어) 시 배지 `🎓 명예 졸업`.
- **∞ 무한 모드**: Lv.5 클리어로 해금(`mentalUnlocked 6`). 20격파(`ENDLESS_WAVE_WORDS`)마다 웨이브 +1(속도 +0.12씩 계속 상승, 동시 낙하는 2웨이브마다 +1 최대 7). 스트레스가 0%가 되어도 클리어하지 않고 0% 고정으로 계속 진행하며, 목숨이 0이 되어 끝나면 **생존 시간 · 웨이브 · 격파 수**를 기록한다.
- **진행·해금·버튼**: 클리어 시 다음 단계 해금(`recordMentalStageClear`, lv1→2 … lv5→6). 결과 카드에 도달 단계·배지(`잔소리 방어 Lv.N`, `🎓 명예 졸업`, `∞ 무한 모드 N초 · 격파 M`)·`#resultNextStageBtn`(`[다음 Lv.N 도전 ▶]` / Lv.5 클리어 시 `[무한 모드 도전 ▶]`, 미클리어·무한 모드 종료 시 숨김)을 보여 준다. 클리어/종료 오버레이 버튼: `[다시 도전]`(같은 단계, 첫 버튼) + 클리어 시 `[다음 Lv.N 도전]` / `[무한 모드 도전]`, 종료 시 `[스테이지 선택]`. 인트로의 스테이지 버튼 6개(`.md-stage-btn`, `data-stage`, 잠긴 단계는 `🔒` · `aria-disabled` · 실제 `disabled` 속성 · 클릭 시 잠금 토스트)와 시작 버튼(`#mdStartBtn`, 현재 선택 단계로 시작 · 003-6 인트로 카드에서는 칩·힌트 아래 마지막 버튼). **선택은 클리어해도 자동으로 바뀌지 않으며**(기존 Lv.1 흐름·기록 호환), 사용자가 `[다음 Lv.N 도전]`/스테이지 버튼을 눌렀을 때만 `settings.mentalStage` 가 바뀐다.
- **단계별 기록 deckId**: Lv.1 은 기존 호환을 위해 `stress-defense` / `stress-defense-kid` 를 그대로 쓰고 `stage: "lv1"` 을 함께 저장. Lv.2~5·∞ 는 `stress-defense-lv2` … `-lv5`, `-endless` / `stress-defense-kid-lv2` … `-lv5`, `-endless` 로 분리하며 기록에 `stage`, `destroyed`, `badge`, `wave` 를 추가 저장한다(`Storage.mentalDeckId(role, stageId)` · `nextMentalStage` · `recordMentalStageClear`).

### 3-7. 🖼️ 인증 카드 이미지(PNG) 저장·공유 (003-5)

- 결과 카드의 `#certSaveBtn`(`🖼️ 인증 카드 저장`)으로 **순수 HTML5 `<canvas>` 로 100% 로컬 생성**한 1080×1080 PNG 인증 카드를 저장한다(`js/certCard.js`, 외부 라이브러리·CDN·DB 없음, 네트워크 요청 없음).
- 구성: 브랜드 `일단 눌러보는 타자` + 모드·역할 배지(`장문 연습` / `낱말 연습` / `단문 연습` / `멘탈 방어전 · 40대 가장` / `멘탈 방어전 · 자녀`) · 헤드라인·부제 · 2열 기록 타일 4~6개 · 선택형 닉네임(비우면 `도전자`) · 날짜(`YYYY-MM-DD`) · 라이브 URL(`roycodeex.github.io/just-press-typing/`).
  - 장문: 타수(자소/분) · 정확도 · 오타 · 작품(덱 제목) · 제목 `장문 완료 · ○○`
  - 멘탈 방어전: 도달 단계(Lv.1~5 / ∞ 무한 모드) · 획득 배지 · 점수 · 격파 수 · 최대 콤보 · 타수(무한 모드는 생존 시간 · 격파 수 · 웨이브 · 최대 콤보)
- 팔레트: 다크/라이트 테마과 40대 앰버 / 자녀 민트 톤(멘탈 방어전 자녀 역할은 민트 팔레트 사용).
- 닉네임 입력 `#certNickname`(결과 카드 안, `maxlength 12`, 선택) — 입력하면 `settings.certNickname` 에 저장되고 카드에 반영되며 비우면 `도전자`.
- 저장 흐름: 모바일에서 `navigator.share` + `navigator.canShare({files})` 가 가능하고 `canvas.toBlob` 을 지원하면 PNG `File` 로 공유 시트(`app.lastCertDelivery.method = "share"`), 아니면 `canvas.toDataURL("image/png")` → `<a download="just-press-typing-cert-<mode>[-<stage>]-<YYYY-MM-DD>.png">` 자동 다운로드(`method = "download"`). 생성 모델·파일명은 `app.lastCert` 에 남는다(테스트·디버그용).

### 3-8. 멘탈 방어전 인트로 축약 · `? 규칙` · UI 마감 (003-6)

- **인트로 오버레이 축약**: `renderMentalOverlay("intro")` 의 `.md-overlay-card.is-intro` 는 **제목(`.md-title`) → 한 줄 안내(`.md-lead`, `introLead` 또는 기본 한 줄) → 스테이지 칩(`.md-stage-row`) → 한 줄 요약 힌트(`#mdStageHint`, `role="status" aria-live="polite"`) → 바로 시작 버튼(`#mdStartBtn`)** 순서로만 구성한다. 상세 규칙 문단(`introDesc`·단계 설명)은 인트로에서 빼고 `? 규칙` 패널로 옮긴다. 카드 패딩·간격·글자 크기를 줄여 좁은 모바일 캔버스(256px, 키보드 표시)에서도 스크롤 없이 한 화면에 들어간다.
- **스테이지 한 줄 힌트**: `MENTAL_STAGES[].hint` (예: `Lv.1 · 기본 속도로 몸풀기`, `Lv.3 · 일부 글자가 가려져요`) · `getMentalStageHint(id)`(미지의 id 는 Lv.1 힌트). 칩을 선택하면 선택이 저장되고 오버레이가 다시 그려지며 힌트·시작 버튼 문구(`Lv.N 이름 시작하기`)·`aria-pressed` 가 함께 갱신된다.
- **잠긴 스테이지 칩**: `🔒` 글자 + `aria-disabled="true"` + `data-unlocked="false"` 에 더해 **HTML `disabled` 속성(`b.disabled = true` · `disabled` 속성)** 을 실제로 부여한다(키보드 포커스·오클릭 방지). 잠금 클릭 가드는 보조로 남겨 두고 토스트로 안내한다.
- **`? 규칙` 도움말**: 멘탈 방어전 헤더(`.md-role-bar` 오른쪽 `.md-role-right`)의 `#mdRulesBtn`(`? 규칙`, `aria-expanded` · `aria-controls="mdRulesPanel"`)으로 캔버스 위 패널 `#mdRulesPanel`(`role="dialog" aria-modal="false" aria-labelledby="mdRulesTitle"`, 스크롤 가능)을 연다. 패널은 `#mdRulesTitle` · `#mdRulesCloseBtn` · `#mdRulesBody` 로 이루어지고 열 때 `renderMentalRules()` 가 현재 역할 기준으로 기본 규칙(`introDesc`) · 🔥 FEVER TIME · 특수 아이템 · 보스 단어 · 좋은 단어 함정 · 가림 기믹 · 페이크 가속 · 스테이지 한 줄 요약 · 5단계 + 무한 모드 · 위기 연출을 채운다. 역할을 바꾸면 열린 패널 내용을 다시 채우고, `Esc` · 닫기 버튼 · 멘탈 방어전 밖 모드로 나가면 닫힌다.
- **역할 칩 구분점 제거**: `updateChips()` 의 멘탈 방어전 칩에서 역할 앞 `· ` 를 뺀다 — `👨 40대 가장` / `🎒 자녀` 만 별도 칩으로 표시한다.
- **토스트 위치**: `toast(message, { placement: "top" })` 는 `.toast-top` 클래스를 붙여 화면 상단 중앙(`top: calc(12px + env(safe-area-inset-top))`, `bottom: auto`)에 띄운다. 역할 전환 토스트와 잠긴 스테이지 토스트가 이 방식을 써서 인트로의 `Lv.N 시작하기` 버튼을 가리지 않는다.
- **로딩 스켈레톤**: `index.html` 의 `#typingTarget` 은 처음에 `<span class="target-loading">문장을 불러오는 중…</span>` 와 `aria-busy="true"` 를 담고 있다가, 첫 `renderCharsInto()` 가 내용을 교체하면서 `aria-busy` 를 해제한다. `words.json` 등 데이터 로딩이 끝나기 전까지 타깃 박스가 비어 보이지 않는다.
- **다크 배너 크롭 보정**: `.ad-slot.has-banner .ad-banner` 에 `object-fit: cover; object-position: center top` 을 두고, 배너 모드(`html[data-ad-mode="banner"] .ad-slot.has-banner`)에는 `aspect-ratio: 1792 / 448; min-height: 0` 을 적용해 1792×448(4:1) 원본 비율을 폭에 맞춰 유지한다. 상단 말풍선("야근"·"마감")과 하단 안내 칩이 모든 폭에서 잘리지 않는다(기존 CSS 높이 변수는 실제 광고용 기본값으로 유지).
- **문서 정합성**: `README.md` 기본 테마 표기를 코드 실제 동작(저장값 없음 → `prefers-color-scheme` 추종, 없으면 다크 토큰)에 맞추고 오타(`캐럿가`·`앨버 글로우`·`잇닫는`)를 고쳤다. CI 는 `.github/workflows/test.yml` 미적용 · `ci/github-actions-test.yml` 템플릿만 있는 상태로 문서를 맞추고 수동 복사 절차를 명시했다.

## 4. 디자인 토큰 & 타이포그래피

| 토큰 | 다크(따뜻한 밤 실내 · 저장값 없을 때 기본) | 라이트(전환 · 따뜻한 종이 · 시스템 라이트면 첫 진입) |
| --- | --- | --- |
| `--bg` | `#141821` | `#faf6f0` |
| `--surface` | `#1e2430` | `#ffffff` |
| `--surface-2` | `#262e3e` | `#f1ebe1` |
| `--fg` | `#f4efe6` | `#1f2430` |
| `--accent` | `#f59e0b` | `#d97706` |
| `--hot` | `#fb923c` | `#ea580c` |
| `--gold` | `#fde047` | `#ca8a04` |
| `--wrong` | `#f87171` | `#dc2626` |
| `--composing` | `#60a5fa` | `#2563eb` |
| `--ok` | `#4ade80` | `#15803d` |

- **FOUC 방지 · 첫 진입 기본 테마**: `<head>` 인라인 스크립트가 `localStorage.jpt.settings.theme` 을 CSS 적용 전에 `html[data-theme]` 로 붙인다. 저장값이 없으면(`theme: null`) CSS `@media (prefers-color-scheme: light) { html:not([data-theme]) { …라이트 토큰 } }` 이 시스템 설정을 따른다 — 즉 시스템이 라이트면 첫 진입이 라이트, 아니면 다크(`:root`)다. 테마 버튼으로 고른 값은 `settings.theme` 에 저장된다.
- **폰트**: `Pretendard, "Noto Sans KR", system-ui, sans-serif` (외부 로딩 없음, 시스템 폴백). 지표 숫자는 `font-variant-numeric: tabular-nums`.
- **오타 표시(색약 대응)**: 색(`--wrong`) + 물결 밑줄(`text-decoration: underline wavy`) + 옅은 배경(`--wrong-bg`) + 하단 2px 보더를 함께 사용.
- **움직임 최소화**: `prefers-reduced-motion: reduce` 에서 모든 애니메이션을 즉시 완료 처리.

## 5. 타건음 (Web Audio API 자체 합성)

| 모드 | 특성 |
| --- | --- |
| `off` 무음 | 소리 없음 |
| `thock` 도각도각 | 낮고 둥근 triangle 스위치 thock(195→62Hz, 65ms) + 짧은 밴드패스 노이즈 |
| `clicky` 찰칵찰칵 | 3.6kHz 밴드패스 클릭 + 12ms 뒤 square 바텀아웃 |
| `typewriter` 타자기 | 금속 해머 노이즈(1.85kHz) + saw 하강 + **Enter 시 2093Hz '딩' 벨** |
| `bogeul` 보글보글 | 피치가 오르는 버블음 2연타 (sine 320→720Hz, 420→900Hz) + 짧은 노이즈 |
| `ppyong` 뿅뿅 | 귀여운 팝 상행 chirp 2연타 (triangle 700→1500Hz, 900→1800Hz) |
| `tongtong` 통통 | 속 빈 나무 두드리는 소리 — 저역 240Hz 감쇠 (sine + triangle + lowpass 노이즈) |
| `ttalkkak` 딸깍 | 스위치 클릭 — 짧은 노이즈 버스트 2겹(4.2kHz · 1.8kHz) + 고역 square 틱 |

- **저장값 확장**: `settings.sound` 허용값은 `SOUND_MODES`(`js/sound.js`) · `VALID_SOUNDS`(`js/storage.js`) — `off | thock | clicky | typewriter | bogeul | ppyong | tongtong | ttalkkak` 8종. 설정 바의 `.sound-btn[data-sound]` 버튼 8개가 같은 목록을 반영한다.
- **미세 피치 랜덤(±3%)**: 새 4종은 키마다 `pitchJitter() = 0.97 + Math.random()×0.06` 를 기본 주파수에 곱해 반복 타건 피로를 줄인다.

- 추가 효과음: `playBurst(tier, fever)` 격파(팝+파편+스파클, fever 시 고음 스파클 추가), `playMiss()` 놓침, `playClear()` 클리어 아르페지오, `playUiTick()` 복사 완료.
- 멘탈 방어전 확장 효과음: `playSpecial(type)` — `slow`(↓아이스 차임) · `nuke`(큰 폭발) · `heal`(에메랄드 아르페지오), `playBossHit()`(균열음+묵직한 타격), `playBossDown()`(승리 화음+대형 폭발), `playFever()`(치솟은 아르페지오). 모두 무음 설정을 따름.
- **진행/완료 알림음(공용)**: `playAdvance()` — 완료 상태에서 다음 낱말/문장/줄로 넘어갈 때의 부드러운 진행음. `playComplete()` — 한 판(덱 전체)을 마쳤을 때의 맑은 '띵' 벨(E6→C7). **`Space` 와 `Enter` 어느 쪽으로 진행/마무리해도 같은 소리**가 난다(무음 모드 제외).
- AudioContext 는 첫 사용자 제스처에서 생성·resume. 외부 음원 파일 없음.

## 6. 가상 키보드 (`js/keyboard.js`)

- **2벌식/영문(QWERTY) 토글 배열** 4줄: `ㅂㅈㄷㄱㅅㅛㅕㅑㅐㅔ Backspace` / `ㅁㄴㅇㄹㅎㅗㅓㅏㅣ Enter` / `Shift ㅋㅌㅊㅍㅠㅜㅡ Shift` / `한/영 Space` (영문 모드에서는 같은 키캡이 `QWERTYUIOP` / `ASDFGHJKL` / `ZXCVBNM` 으로 바뀐다).
- 물리 키는 **`e.code`** 로 매핑해 누름 애니메이션과 소리를 낸다. 누름 효과: `keyPop`(살짝 떠오르며 1.16 → 꾹 눌리며 0.92 → 1.04 → 1) + `::after` 링 버스트(`keyRing`, scale 1 → 1.75) + 테마 색 글로우/내부 그림자.
- **색상 테마 5종**: `앰버`(기본 `#f59e0b`) · `에메랄드`(`#10b981`) · `스카이`(`#38bdf8`) · `로즈`(`#fb7185`) · `크림`(`#e7dcc8`). 키보드 헤더의 스와치 버튼으로 즉시 전환하며 `settings.keyboardTheme` 에 저장(`kb-wrap[data-kb-theme]` CSS 변수 `--kb-accent` 등).
- **입력 언어 표시·전환 (`ko` ↔ `en`)**: 키보드 헤더의 **`[한글]` / `[ENG]` 배지**(`#kbLangBadge`, `data-lang`, `aria-live`)와 `한/영` 키 하이라이트(`.lang-key.lang-en`)로 현재 상태를 한눈에 보여 준다. 기본값은 `ko`. 감지 규칙:
  - 물리 `keydown`: `Ctrl/Meta/Alt` 없는 ASCII 영문 글자(`e.key` a–z/A–Z) → `en`. 한글(`[ㄱ-ㅎㅏ-ㅣ가-힣]`) → `ko`.
  - `compositionstart` 또는 입력 텍스트에 한글 포함 → `ko`.
  - **한/영 전환 키 → 누르는 즉시(`keydown`) `ko ↔ en` 토글** (`isLangToggleEvent`): `e.code` `Lang1` · `HangulMode` · `AltRight` · `KanaMode`, `e.key` `HangulMode` · `KanjiMode`, `e.key === "Process"` + `e.keyCode`/`which === 21`, `e.keyCode === 229` && `e.code === "AltRight"`. 토글과 동시에 배지·키캡·`한/영` 키 하이라이트·`kbWrap[data-input-lang]` 이 바로 갱신되고 `한/영` 가상 키가 눌림 애니메이션을 낸다.
  - **`keyup` 폴백 + 중복 토글 가드**: 일부 브라우저/OS 는 `HangulMode`/`Lang1` 의 `keydown` 을 억제하고 `keyup` 만 보낸다. `window` 의 `keyup` 도 `keyboard.js` 로 보내 `keydown` 없이 온 `keyup` 이면 그때 토글한다. `keydown` 에서 이미 토글한 같은 누름의 `keyup` 은 눌림 해제만 하고 다시 토글하지 않는다(`heldToggleKey`). 같은 키의 중복 `keydown`(500ms 이내)·중복 `keyup`(120ms 이내)도 무시한다. 가상 키보드의 `한/영` 키 클릭도 같은 토글.
  - 브라우저는 첫 키 입력 전 OS IME 초기 상태를 읽을 수 없어 기본 `ko` 로 시작한다(README 명시).
- 키보드 크기: 컨테이너 `.kb-rows` `max-width: 720px` 중앙 정렬, 행 간격 8px, 키캡 높이 48px · 일반 키 최대 56px · 넓은 키 92px · Space 300px 로 데스크톱에서 균형 잡히게 배치. 모바일에서는 가로 스크롤.
- 가상 키 클릭(`pointerdown`, 기본동작 차단으로 숨김 input 포커스 유지)은 간단한 두벌식 자모 조합기로 음절을 만들어 엔진에 `setVirtualValue(text, composingStart)` 로 전달한다(겹모음·겹받침 결합/분리 지원). 영문 모드에서는 해당 키의 영문 글자를 그대로 붙인다(`pressChar`).
- 완료(ready) 상태에서는 가상 키보드의 `Space` / `Enter` 도 다음 구간 진행으로 동작하며, 물리 키와 같은 진행/완료 알림음을 낸다.
- **모바일 기본 숨김**: `(pointer: coarse)` 또는 폭 ≤ 640px 이면 접힌 상태로 시작, `키보드 표시` 버튼으로 토글. 선택은 `settings.keyboardVisible` 에 저장. 표시/숨김 상태는 루트 `html[data-kb-visible="true"|"false"]` 에도 반영되며(`app.js` `applyKbVisibility`), 토글 시 `app.mental.resize()` · 전환 종료 보정 · 260ms 폴백 타이머가 실행된다. `html[data-kb-visible="false"]` 이면 멘탈 방어전 캔버스가 세로로 확장된다(§3-4).

## 7. HUD 2종 (`js/hud.js`)

- **심플**: 타수(자소/분) · 정확도 · 오타 · 콤보 4칸 카드.
- **🏎️ 게이지**: 반원 SVG 속도계(0–700 CPM). 바늘 각도 `−90° + (cpm/700)×180°`, 호 길이 289 의 `stroke-dashoffset` 을 비율에 맞춰 조절.
  - 구간: 워밍업 `0–179` → 안정 크루즈 `180–379` → ⚡ 고속 주행 `380–519`(앰버 테두리·글로우) → 🔥 레드존 `520+`(붉은 펄스 `redPulse`).
  - 보조 바: 정확도(%), 콤보 부스터(`콤보/50` → 100%), 오타 경고(`오타×10%`).
- 계기판 선택은 `settings.hud` 에 저장(`simple` | `gauge`). 멘탈 방어전에서도 같은 HUD 에 타수·정확도·오타(오입력+놓침)·콤보를 반영한다.

## 8. 광고 슬롯 & 세이프존

- **캐릭터 배너 (003-3)** — 광고 슬롯에 테마 맞춤 배너를 표시한다.
  - 라이트 테마: `assets/banner-light-1792x448.webp` (시안 2 · 크림 톤 키캡, 주인공+방글이)
  - 다크 테마: `assets/banner-dark-mental-1792x448.webp` (시안 3 · 멘탈 방어전, 주인공+방글이)
  - 상단 슬롯(`.top-ad`)과 결과 하단 슬롯(`#resultAd.result-ad`) 양쪽에 `.ad-banner.ad-banner-light` / `.ad-banner.ad-banner-dark` 두 `<img>` 를 두고, CSS 로 테마에 맞는 한 장만 `display: block` 한다 — `html[data-theme="light"]` 규칙과 `@media (prefers-color-scheme: light) html:not([data-theme])` 규칙을 둘 다 둬서 테마 버튼 전환과 시스템 테마 추종 모두 즉시 교체된다. `object-fit: cover; object-position: center top` + `alt` 텍스트 포함, 이미지는 레포 로컬 자산(외부 CDN 0). 003-6: 배너 모드의 `.has-banner` 슬롯에 `aspect-ratio: 1792 / 448; min-height: 0` 을 적용해 원본 4:1 비율을 유지하므로 상단 말풍선("야근"·"마감")이 잘리지 않는다.
  - **슬롯 높이 CSS 변수**: `:root` 기본값은 실제 광고용 원래 높이(`--ad-top-h: 54px`, `--ad-top-h-pc: 90px`, `--ad-result-h: 76px`, `--ad-result-h-pc: 76px`). `html[data-ad-mode="banner"]`(index.html 기본값)일 때 `--ad-top-h: 108px`, `--ad-top-h-pc: 180px`, `--ad-result-h: 108px`, `--ad-result-h-pc: 180px` 로 커진다. 실제 광고를 연동할 때는 `<html data-ad-mode="live">`(또는 속성 제거) + 슬롯의 `.has-banner` 제거만 하면 원래 높이로 돌아간다.
- **상단 슬롯** (`aside.top-ad`, `role="complementary" aria-label="캐릭터 배너"`, `aria-hidden` 미사용)
  - 배너 모드에서는 `.has-banner` 의 `aspect-ratio: 1792 / 448` 로 폭에 비례한 높이(모바일 360px 폭이면 약 90px, PC 960px 폭이면 약 232px)를 CSS 만으로 예약해 CLS 를 막는다. 배너 없이 광고만 넣는 경우의 변수 높이는 모바일 `var(--ad-top-h)`(108px) · PC `var(--ad-top-h-pc)`(180px) 이다.
  - 입력 영역과 `16px` 이상 간격(`.wrap` gap 16px).
- **결과 요약 하단 슬롯** (`aside#resultAd.result-ad`) — 종료 카드 바깥 하단, `[다시 도전]` 등 버튼과 **`margin-top: 24px`** (오클릭 방지). 상단과 같은 테마 규칙·높이 변수(`--ad-result-h` / `--ad-result-h-pc`)를 쓴다(배너 108 / 180px, 광고 전환 시 76px).
- **하단 `position: fixed` 앵커 광고 금지** (모바일 OS 키보드 충돌 방지). 토스트만 fixed 사용.
- 실제 광고 삽입 시: `data-ad-mode="live"`, `.has-banner` 해제, 배너 `<img>` 제거 후 예약 박스 안의 임시 문구를 광고로 교체, `role="complementary" aria-label="광고"` 유지, `aria-hidden` 은 사용하지 않는다.

## 9. 입력 판정 규칙 (`js/engine.js`)

### 9-1. 한글 IME 조합
- 숨김 `<input>` 이 `compositionstart / compositionupdate(input, isComposing=true) / compositionend` 를 그대로 받는다. 낱말·단문·장문 모두 별도 입력창 상자 없이 타깃 박스(`#typingTarget` / `#poemBox` 활성 줄) 안에 인라인으로 표시한다.
- **조합 중 글자는 표시용으로만** `ch-composing`(파랑 · "입력 중")으로 보여 주고 판정하지 않는다 → 오타 깜빡임 방지.
- **음절 확정 시** 판정: 조합이 끝나(공백·문장부호·비한글 입력) `input` 값이 확정되면 확정된 글자를 목표와 비교한다.
- **마지막 조합 자동 확정 + 완료(ready)**: 조합 글자가 목표의 남은 부분을 정확히 덮으면(줄 끝이 조합 중인 채로 남는 경우) 그 자리에서 확정으로 판정하고 **완료(ready) 상태**로 들어간다. 이때 다음 구간으로 자동 이동하지 않고 `input.value` 도 비우지 않는다(조합 중인 IME 를 보호).
- **명시적 진행**: 완료 상태 또는 오타·미완성 상태(1글자 이상 입력)에서 `Space`/`Enter`(물리·가상 키보드)를 눌러야 다음 구간으로 가거나 마지막이면 판이 끝난다(결과 카드). 완료 순간 타수 타이머를 일시정지해 대기 시간이 CPM 을 깎지 않는다. 완료 시 타깃 박스(`.typing-target.done-target` / `.poem-box.done-target`)가 초록 테두리로 맥박치고(`readyPulse`), 완료 안내는 아래 힌트 줄이 담당한다 — 타깃 문자열 안에 `완료! Space / Enter` 인라인 배지(`.ready-badge`)를 넣지 않는다(낱말이 좌측으로 밀리는 현상 방지).
- **오타·미완성 상태 진행**: 1글자 이상 입력했으면(조합 중 포함) `Enter` 로 언제든 다음 구간으로 진행할 수 있다. `Space` 는 완료 상태 / 공백 없는 목표(낱말) / 목표 끝까지 입력한 경우(오타 포함)에 진행하고, 문장 중간의 `Space` 는 단어 사이 공백 입력으로 둔다. 진행 시 조합 중이던 글자는 확정 판정하고 남은(건너뛴) 글자는 `missed` 로 표시해 오타 수(`errorCount`)와 `charErrors` 에 반영하므로 정확도가 정직하게 내려간다(0글자면 진행하지 않는다).
- **IME 잔여물 가드**: 완료 상태에서 IME 조합 중 `Space`/`Enter` 로 진행하면 `input.value` 를 바로 지우지 않고(`advance({keepInput:true})`), 뒤따라오는 `compositionend`/`input` 잔여 텍스트를 버린 뒤 비운다. 이로써 기존 자동 이동 시 발생하던 `알알림장` / `알림림장` 중복 입력을 막는다. 멘탈 방어전은 §3-4 의 별도 꼬리 억제 창(강제 blur + 450ms 창)으로 `물` 잔류를 막는다.
- **새 구간 앞 공백 방어**: 모든 타이핑 모드가 `ignoreLeadingSpace` 로 새 구간(`committed.length === 0`) 첫 글자 앞 공백을 `handleInput` · `updateComposition` · `setVirtualValue` 에서 제거한다. `Space` 진행 직후 IME/모바일 키보드가 공백을 한 번 더 보내도 첫 글자가 오타로 찍히지 않는다.
- 조합 중 백스페이스는 조합 글자만 줄이고, 확정 글자까지 지워지면 그 글자의 상태를 `pending` 으로 되돌린다.
- 입력값이 목표 길이를 넘으면 초과분은 버리고 `input.value` 를 확정 부분으로 맞춘다. `\r\n\t` 는 무시.

### 9-2. 오타 규칙
- 오타가 확정돼도 **입력이 멈추지 않는다**(`status[i] = "wrong"`, 빨간 표시). 그대로 이어서 칠 수 있고, 틀린 글자는 빨간 표시로 남는다.
- 사용자는 `Backspace` 로 틀린 글자를 지워 `pending` 으로 되돌린 뒤 다시 입력하거나, 고치지 않고 `Enter`(문장 중간 포함) · `Space`(낱말, 또는 목표 끝까지 친 뒤)로 다음 구간으로 진행할 수 있다(힌트: "빨간 글자가 있어요. Backspace로 고치거나 Space 또는 Enter로 다음 낱말").
- **미입력(건너뛴) 글자도 오타로 계산**: 오타·미완성 상태로 진행하면 조합 중이던 글자를 확정 판정하고, 남은 글자는 `missed` 로 표시해 각각 오타 수에 더한다 → 정확도 = 정타 확정 수 ÷ (정타 확정 수 + 오타 수).
- **최초 오타 1회 기록**: 같은 자리에서 반복해 틀려도 오타 수는 1회만 증가. (`errorIdx` Set, 글자별 오타 맵 `charErrors` 도 수집)
- 오타 확정 시 콤보 0, 정타 확정 시 콤보 +1 · 최고 콤보 갱신. 건너뛴 글자가 있으면 콤보 0.

### 9-3. 타수(CPM)
- **국내 표준 자소(타) 단위**: `Array.from(str.normalize("NFD")).length` — 한글 음절은 초성+중성(+종성) 자소 수, 공백·문장부호·숫자·영문은 각 1타.
- `CPM = round(누적 타수 ÷ 경과 분)`, 경과 시간은 첫 입력~현재(완료 시 마지막 입력). 최소 경과 1.2초로 나눗셈 폭주를 막는다.
- HUD 숫자는 실제 CPM, 속도계 바늘·호는 700 에서 상한(clamp).

### 9-4. 정확도
- `정확도 = 정타 확정 수 ÷ (정타 확정 수 + 최초 오타 수) × 100` (소수 1자리). 입력이 없으면 100%.

### 9-5. 다중 구간(segments)
- **단문 = 덱 전체 문장 배열, 낱말 = 덱의 낱말 배열(무작위 순서), 장문 = 작품의 줄 배열.** 구간을 이어서 한 판으로 측정하고, 마지막 구간에서 완료(ready) 또는 오타·미완성 상태로 `advance()` 하면 한 번만 종료되어 결과를 낸다(종료 후 `advance()` 는 `false`, 0글자 상태의 `advance()` 도 `false`).
- 구간 완료 시에는 완료(ready) 상태만 표시하고, `Space`/`Enter` 로 진행할 때 입력값·조합 상태를 비우고 다음 구간으로 이동한다. 오타가 있거나 일부만 입력한 상태에서 진행하면 조합 글자를 확정 판정하고 남은 글자를 오타로 셈한다. 진행 중에는 `playAdvance()`, 마지막 구간을 마치면 `playComplete()`('띵') 가 `Space`·`Enter` 모두에 동일하게 울린다. `건너뛰기` 는 현재 구간만 넘긴다(마지막 구간이면 다음 덱/작품, 단문은 덱 처음부터).
- 결과 카드에서 `Enter` 를 누르면 포커스가 모달/텍스트 입력/버튼이 아닐 때 바로 다음 덱(단문·낱말·장문) 또는 멘탈 방어전 다시 도전으로 이어진다. 결과 카드에서의 `Space` 는 스크롤·공백 삽입만 막고 아무 동작도 하지 않는다(누를 때마다 새 판이 도는 오해 방지).

### 9-6. 결과 요약 카드
- 제목(모드 · 덱), 부제(`deckId` · 문장/낱말/줄 정보), **타수 · 정확도 · 오타 · 최고 콤보** 4지표 + 직전 기록/최고 기록 대비 델타(신기록 표시).
- 버튼: **`[기록 복사]`** — `[일단 눌러보는 타자] 제목 / deckId · 타수 CPM · 정확도 · 오타 · 최고 콤보 / https://roycodeex.github.io/just-press-typing/ / #일단눌러보는타자 #타자연습` 텍스트를 클립보드에 복사(실패 시 `execCommand` 폴백, 토스트 안내), **`[📤 공유]`**(Web Share API `navigator.share` 지원 시에만 표시 — `{ title, text }` 로 OS 공유 시트를 열고, 사용자가 닫은 `AbortError` 는 조용히 무시, 그 밖의 실패는 기록 복사로 대체), **`[다음 낱말 덱: ○○ ▶]` / `[다음 단문 덱: ○○ ▶]` / `[다음 작품: ○○ ▶]`** (다음 덱 이름을 붙여 표시, 다음 덱으로 이동), **`[resultNextStageBtn]`**(멘탈 방어전 클리어 시 `[다음 Lv.N 도전 ▶]` / Lv.5 클리어 시 `[무한 모드 도전 ▶]`, 그 외 숨김), **`[다시 도전]`** (같은 덱/같은 단계를 다시 시작). 다음 덱이 같은 덱뿐이면 `[단문 덱 다시 하기]` 등으로 바뀐다.
- 버튼 아래 `#certNickname` + `🖼️ 인증 카드 저장`(`#certSaveBtn`) 줄 — §3-7 인증 카드 이미지(PNG).
- 버튼 아래 `#resultNextHint`(`.result-next-hint`)에 `Enter로 다음 낱말 덱 🎒 아이 학교 (낱말 11개) 이어서` 같은 다음 덱 안내를 보여 준다. 멘탈 방어전은 `도달 단계: Lv.3 가려짐 · 배지: 잔소리 방어 Lv.3. Enter 또는 [다음 Lv.4 도전]으로 이어서 도전해요.` 처럼 도달 단계·배지·다음 단계 안내를 보여 준다. (Enter 는 다음 단계 버튼이 보이면 그 단계로, 아니면 같은 단계 다시 도전.)
- 조수 캐릭터 **방글이** 슬롯(🐱 아이콘 + 이름 배지)을 카드 우상단에 둔다.
- 멘탈 방어전 결과 카드 부제: `[Lv.N 이름] 배지 · 점수 · 격파 N개 · Lv.X · deckId: <단계별 deckId>` (무한 모드는 `생존 N초 · 웨이브 W · 격파 N개 · deckId: stress-defense-endless`). `다음` 버튼(`#nextBtn`)은 숨긴다.

## 10. 저장 스키마 (`js/storage.js`, `localStorage`)

- 최상위 **`schemaVersion: 1`**, 모든 `timestamp` 는 **epoch ms**. `JSON.parse` 실패·형식 불일치 시 안전 폴백(빈 배열/기본값). localStorage 사용 불가 시 메모리 폴백.

### 10-1. `jpt.records`
```json
{
  "schemaVersion": 1,
  "updatedAt": 1766550000000,
  "records": [
    {
      "mode": "short",
      "deckId": "dad-daily",
      "cpm": 342,
      "accuracy": 97.5,
      "errorCount": 2,
      "timestamp": 1766550000000,
      "streak": 28,
      "sessionDuration": 18400,
      "isCustomDeck": false,
      "charErrors": { "전": 1 },
      "score": 1240
    }
  ]
}
```
- v1 필수: `mode`, `deckId`, `cpm`, `accuracy`, `errorCount`, `timestamp`
- v2 확장 예약(지금부터 저장): `charErrors`(글자별 오타 맵), `sessionDuration`(ms), `streak`(최고 콤보), `isCustomDeck` (+ 멘탈 방어전 `score`)
- 003-5 추가: `stage`(`lv1`~`lv5`·`endless`), `destroyed`(격파 수), `badge`(획득 배지), `wave`(무한 모드 웨이브) — 멘탈 방어전 기록에만 붙는다.
- **최근 500건 롤링 보관** (`slice(-500)`), `addRecord` 는 직전 기록·이전 최고를 함께 반환.

### 10-2. `jpt.settings`
`{ schemaVersion: 1, theme: null|"dark"|"light", sound: "off"|"thock"|"clicky"|"typewriter"|"bogeul"|"ppyong"|"tongtong"|"ttalkkak", hud: "simple"|"gauge", keyboardVisible: null|boolean, keyboardTheme: "amber"|"emerald"|"sky"|"rose"|"cream", mentalRole: "dad"|"kid", mentalStage: { dad, kid }, mentalUnlocked: { dad, kid }, certNickname: string }`
- `theme: null` 은 시스템 설정 따름, `keyboardVisible: null` 은 기기 기본(모바일 숨김 / PC 표시), `keyboardTheme` 기본값은 `amber`.
- `mentalStage`: 역할별 선택 스테이지(`lv1`~`lv5`·`endless`), 잠긴 단계가 저장돼 있으면 로드 시 `lv1` 로 보정. `mentalUnlocked`: 역할별 최고 해금 단계 1~6(6 = `endless`). `certNickname`: 인증 카드 닉네임(공백 정리 후 최대 12자, 비우면 `도전자`).

### 10-3. `jpt.customDecks`
`{ schemaVersion: 1, updatedAt, sentences: [{id,text,createdAt}], words: [...], stressWords: [...] }` (종류별 최대 300개)
- 덱 id 매핑: `custom-short` / `custom-word` / `custom-mental`
- **기기 변경 유실 안내**를 모달 상단에 상시 표시하고, **JSON 내보내기** 버튼을 제공한다:
  `{ app: "just-press-typing", kind: "custom-decks", schemaVersion: 1, exportedAt, notice, sentences: [text], words: [text], stressWords: [text] }`

## 11. 커스텀 덱 필터 정책 (`js/filter.js`)

- **1차(v1, 클라이언트)**: 정규화 → 길이 → 문자셋 → 반복/도배 → 금칙어 순서. 반려 시 **친절한 한 줄 사유**를 반환하고 **입력 내용은 지우지 않는다**(반려된 줄만 입력창에 남겨 수정 가능).
- **정규화**: NFC, 제로폭·제어문자 제거, 탭/줄바꿈 → 공백, 연속 공백 1칸, 앞뒤 trim.
- **길이 / 문자셋 (프로필 분리)**: `DECK_PROFILES.default` — 단문 2–80자, 낱말·멘탈 단어 2–12자, 한글(완성형/자모)·영문·숫자·일반 문장부호·공백만. `DECK_PROFILES.code`(v2 코드 덱 예약) — 기호 제한 해제, 최대 300자.
- **반복 자모**: 같은 글자 **4회 이상 차단**(`/(.)\1{3,}/u`), `ㅋㅋㅋ` 는 3회까지 허용.
- **자음 도배**: 자음만 3자 이상 나열 차단(예: `ㅁㄴㅇㄹ`). 같은 자음 3회 이하 반복(`ㅋㅋㅋ`)은 통과.
- **금칙어**: 공백 단위 토큰 안에서만 부분 일치 검사(단어 경계). **허용 목록(allowlist)** `시발점 · 수박 · 수박씨 · 수박화채 · 새끼손가락 · 새끼줄 · 새끼고양이` 는 검사 전에 제거해 정상 단어 오탐을 막는다.
- **글자 없음**: 공백·기호만으로는 등록 불가.
- **안내 문구 예**: "같은 글자가 너무 많이 반복돼요. 'ㅋㅋㅋ'까지 3번만 허용돼요.", "사용할 수 없는 표현이 들어 있어요. 다른 내용으로 바꿔 주세요.", "자음만 나열한 입력은 사용할 수 없어요."
- **2차(확장 예약)**: 공용/추천 덱 공유 도입 시 서버/Edge 검증, 신고·검수 큐.

## 12. 접근성 · 모바일

- 모드 탭·토글 버튼은 `aria-pressed`, 모달은 `role="dialog" aria-modal="true" aria-labelledby`, 오버레이는 버튼에 포커스, 상태 안내는 `role="status" aria-live="polite"`(힌트·토스트·커스텀 피드백·완료 배지).
- 숨김 `<input>` 은 `aria-label` 을 갖고, 멘탈 방어전 미러(`#mdMirror`)는 `aria-hidden="true"`.
- **인라인 포커스**: 타깃 스테이지(`#stage` — 타깃 박스·시문 박스·낱말 큐·범례·힌트) 아무 곳을 탭/클릭하면 숨김 `#typeInput` 으로 포커스된다(버튼·셀렉트·링크·input/textarea 제외). 포커스된 동안 `.typing-panel.is-focused` 가 붙어 타깃 박스(`#typingTarget` / `#poemBox`)에 은은한 액센트 포커스 링(`box-shadow: 0 0 0 3px var(--accent-soft)`)이 보인다. 완료(초록 테두리) 상태가 포커스 링보다 우선한다.
- `:focus-visible` 2px 액센트 아웃라인. 터치 대상 최소 38–46px.
- 모바일: `viewport-fit=cover`, 하단 `env(safe-area-inset-bottom)` 패딩(`body`, `.wrap`, `.toast`), OS 키보드 자동 확대 방지를 위해 input `font-size: 16px`.
- 레이아웃 폭 ≤640px 에서 HUD 2×2, 캔버스 높이 280px(가상 키보드 숨김 시 `clamp(400px, 56vh, 520px)` 로 확장), 가상 키보드 기본 숨김, 타깃·시문 간격·패딩을 좌밀하게 조정. 좁은 모바일(≤400px, 360~390px 기기)에서는 `.wrap` 간격 12px·타깃 최소 높이 58px·시문 최소 높이 92px·캔버스 256px(가상 키보드 숨김 시 `clamp(380px, 58vh, 480px)` 로 확장)·배지 11px 로 줄여 모바일 키보드가 올라와도 타깃·HUD 가 화면 안에 남도록 한다.
- 별도 입력창 상자(`.type-input-bar`) 제거로 수직 리듬이 줄었다: 타깃(또는 시문·낱말 큐) + 범례 + 힌트 + 모드 탭만 남는다. 멘탈 방어전은 캔버스 하단 가장자리의 한 줄 리드아웃(`.md-readout`)만 사용한다.

## 13. 저작권 및 브랜딩 체크리스트

- **사용 가능**: 게임 규칙, 가상 키보드 UI 구조, 타수·정확도 계산 로직, 표준 두벌식 배열, 직접 작성한 문장·수필, 만료 고전/공유저작물, Web Audio 합성음.
- **주의·회피**
  - 소설·가사·뉴스 무단 복붙 금지 → 직접 작성, 만료 고전/공유저작물, 자체 수필만 수록.
  - 기존 타자 서비스의 **상표명·로고·명칭을 코드·데이터·문서 어디에도 쓰지 않는다**(비교 문구 포함).
  - 타 사이트의 HTML/CSS/이미지·음원을 복제하지 않는다 → 전부 자체 구현.
  - 폰트는 시스템 폴백(외부 로딩 없음), 사운드는 Web Audio API 합성.
- **장문 메타데이터 필수 필드**: `licenseNote`, `sourceRef`, `checkedAt`.
- **개인정보 없음**: 실제 이름·지역명·연락처 등 개인 식별 정보를 문장·데이터·문서에 넣지 않는다.

## 14. 파일 구조

```text
just-press-typing/
├── README.md
├── SPEC.md
├── index.html
├── ci/github-actions-test.yml   # GitHub Actions 테스트 워크플로 템플릿 (.github/workflows/test.yml 로 수동 복사 · 미적용)
├── assets/
│   ├── banner-light-1792x448.webp        # 라이트 테마 캐릭터 배너 (시안 2)
│   ├── banner-dark-mental-1792x448.webp  # 다크 테마 캐릭터 배너 (시안 3)
│   ├── favicon.svg                        # 파비콘
│   └── og-image-1200x630.png              # OG/Twitter 공유 이미지
├── css/styles.css
├── data/
│   ├── sentences.json      # 카테고리 분할 메타(categories · splitRule) + 15문장 + additionalDecks(kid-nagging 15문장)
│   ├── words.json          # home / work / market / school / kid-nagging
│   ├── stressWords.json    # 최상위 = 40대 가장(dad), roles.kid = 자녀
│   └── longTexts.json
├── tests/
│   ├── test_logic.py       # 로직 테스트 (quickjs)
│   └── test_app.py         # 앱/DOM 스텁 테스트 (quickjs + lxml)
└── js/
    ├── sound.js
    ├── engine.js
    ├── keyboard.js
    ├── hud.js
    ├── filter.js
    ├── storage.js
    ├── mentalDefense.js
    ├── certCard.js
    └── app.js
```

## 14-1. 공유 준비 (003-3)

- **파비콘**: `<link rel="icon" type="image/svg+xml" href="assets/favicon.svg">` (로컬 SVG — 키캡 "타").
- **OG/Twitter 메타**: `og:type` · `og:site_name` · `og:title` · `og:description` · `og:url`(`https://roycodeex.github.io/just-press-typing/`) · `og:image`(`https://roycodeex.github.io/just-press-typing/assets/og-image-1200x630.png`, 1200×630) · `og:image:width/height/alt` · `og:locale` · `twitter:card=summary_large_image` · `twitter:title/description/image`.
- **공유 버튼**: 결과 카드 `#shareBtn` — `navigator.share` 지원 시에만 표시, 공유 문구는 기록 복사와 같은 `buildShareText()`(공유 URL · 해시태그 포함).

## 14-2. 테스트 · CI (003-3)

- `tests/test_logic.py`(로직) + `tests/test_app.py`(HTML/DOM 스텁 앱)가 레포에 포함되어 로컬에서 `python3 tests/test_logic.py && python3 tests/test_app.py` 로 재현한다. 경로는 `Path(__file__).resolve().parent.parent` 로 레포 루트를 찾는다.
- 의존성: Python 3 + `quickjs` + `lxml`.
- **CI 적용 상태 (003-6 기준)**: 레포에는 `ci/github-actions-test.yml` 템플릿만 있고 `.github/workflows/test.yml` 은 아직 적용되지 않았다. 자동 실행을 켜려면 `ci/github-actions-test.yml` 을 `.github/workflows/test.yml` 로 **수동 복사**해 커밋해야 한다(워크플로 파일 푸시에는 워크플로 쓰기 권한이 필요해 자동화 환경에서 직접 푸시하지 못했다). 템플릿은 `push` / `pull_request` 마다 `python tests/test_logic.py` 와 `python tests/test_app.py` 를 실행한다(ubuntu-latest · Python 3.11 · `quickjs` `lxml` 설치).
- **실기기 IME 검증은 자동 테스트 범위 밖** — iOS Safari · 삼성 키보드 실기기 체크리스트(중복 입력·IME 꼬리·멘탈 방어전 입력/제출)는 003-3 결과 문서에 별도 기록한다.

## 15. 멀티플랫폼 로드맵 · v2 백로그

### 멀티플랫폼 확장 로드맵 (순서대로)
1. **웹 (PC · 모바일 반응형 연동)** — 현재 v1. 정적 번들(`index.html` + `css/` + `js/` + `data/`) 하나로 PC·모바일 반응형 웹에서 동작한다.
2. **피클 스토어 (미니앱 버전)** — 외부 CDN·외부 음원·웹폰트·분석 도구 의존성이 0 인 정적 코어를 Pickle 미니앱 화면으로 그대로 탑재한다.
3. **토스 미니앱 (앱 버전)** — 같은 정적 코어를 Toss 미니앱(WebView) 컨테이너에 맞춰 패키징한다.
4. **Android / iOS 네이티브 앱 (추후 연습)** — WebView 래퍼 또는 네이티브 포팅으로 확장한다.

- 이식 대비 원칙: 정적 번들 자체로 완결(상대 경로만 사용), 외부 요청 0, `fetch()` 로 `data/*.json` 로드, `localStorage` 폴백 내장, 모바일 `env(safe-area-inset-bottom)` 대응. WebView/미니앱 래퍼에서 `file://` 이 아닌 로컬 호스팅 URL 로 열면 그대로 동작한다.

### v2 백로그

- 자리 연습(기본→윗→아랫→전체) 및 손가락 색 가이드
- 자소 분리 기반 다음 입력 키 하이라이트
- 최근 기록 추이 그래프, 자주 틀리는 글자 모아보기 (`charErrors` 활용)
- 개발 코드(C / C++ / Pro*C / SQL) 스니펫 연습 모드 (`deckType: "code"` 프로필 훅)
- 아이 시험 범위 단어 변환기, 영타 모드, 오늘의 문장
- 커스텀 덱 JSON 가져오기·공유, 서버 검증

## 16. v1 검증 체크리스트

- [x] 외부 CDN·외부 음원·웹폰트 로딩 없음 (`Pretendard, "Noto Sans KR", system-ui, sans-serif`)
- [x] 경쟁 타자 서비스 상표명 0건 (코드 · 데이터 · README · SPEC)
- [x] 모든 JS 모듈 구문 검증, 모든 JSON 파싱 검증
- [x] 인라인 표시 — 별도 `.type-input-bar` 제거(낱말·단문·장문), 타깃 박스 안 정타·오타·조합·대기·캐럿·`완료! Space / Enter` 배지 표시, 완료 타깃 초록 맥박, 타깃 스테이지 클릭 → 숨김 input 포커스 + `.is-focused` 링, 멘탈 방어전 하단 컴팩트 리드아웃
- [x] 엔진 로직 단위 검증 — IME 조합(조합 중 미판정·확정 판정·끝 조합 자동 확정→완료 상태), 최초 오타 1회, Backspace 복구, 자소 CPM, 정확도, 완료 상태 타이머 정지, `Space`/`Enter` 진행, 구간 전환, 새 구간 앞 공백 방어, 덱 전체 완료 후 재진행 불가, `알림장` IME 시퀀스 중복 없음, 영문 모드 `pressChar`
- [x] 가상 키보드 — 2벌식/영문(QWERTY) 키캡 전환, `[한글]`/`[ENG]` 배지, `한/영` 키 하이라이트·클릭 토글, 영문 키·`compositionstart`·한글 입력 감지, **한/영 키 즉시 토글**(`Lang1`·`HangulMode`·`AltRight`·`KanaMode`·`key` `HangulMode`/`KanjiMode`·`Process`+`keyCode 21`·`keyCode 229`+`AltRight`, `keyup` 폴백, `keydown`+`keyup` 중복 토글 방지), 자모 조합기(음절·겹모음·겹받침·백스페이스·스페이스 확정), 색상 테마 5종 전환·저장
- [x] 사운드 — `playAdvance()`/`playComplete()` 가 `Space`·`Enter` 모두에서 동일하게 호출됨, 무음 모드 안전
- [x] 필터 검증 — 허용 목록(`시발점`·`수박`·`새끼손가락`), `ㅋㅋㅋ` 허용 / 4회 차단, 자음 도배, 금칙어, 길이, 문자셋, code 프로필
- [x] 저장 검증 — schemaVersion 1, epoch ms, 500건 롤링, 손상 JSON 폴백, 설정·커스텀 덱·내보내기
- [x] 멘탈 방어전 IME 꼬리 검증 — `준비물`(마지막 음절 `물` 조합 중) + `Enter`/`Space` 제출 → 잔여 `compositionend("물")`·`input("물")` 후에도 입력창·내부 상태 `""`(빈 문자열), 오타 수 증가 없음, 이후 새 조합 정상 동작
- [x] 멘탈 방어전 업그레이드 5종 검증 — 특수 아이템(`칼퇴` 슬로우 5000ms·×0.35·배지/만료 / `연차` 전원 동시 소거·단어당 -5%p·시차 파편·콤보 가산 / `보너스` 목숨 2→3·상한 3·-15%p), 보스(HP 2~3 · 제출당 1 HP · IME 잔여음 억제 · 최후의 한 방 -12%p·보너스 점수·이중 링·파편 72+), 속마음 팝업(단어별 문구·fallback·1.2초 자동 소멸), FEVER(5콤보 발동·×3 점수·파편 2배·6초 만료·재진입), 위기 연출(목숨 1 하트비트·`.low-life`, 하단 22% `danger` 플래그·`DANGER` 태그)
- [x] 앱 흐름 스모크 검증 — 탭 순서·아이콘·기본 탭(낱말), 초기화, 단문 덱 전체(15/15) 완주·진행 칩·마지막 완료음·결과 카드·기록 복사·결과 카드 `Enter` 다음 덱, 오타·Backspace, 건너뛰기, 낱말(집안일 10개 전부 완료→결과 카드, `Space`/`Enter` 번갈아 진행음, 잔여 공백 무해, 결과 `Enter` 다음 덱), 장문(`Space` 진행음·`preventDefault`·공백 미삽입·마지막 완료음), `알림장` 중복 없음, 커스텀 덱 추가/반려/내보내기, 테마·HUD·사운드·키보드 테마·한/영 토글, 멘탈 방어전 락온→Enter/Space 격파·클리어·게임 오버, 가상 키보드 토글
- [x] **003-4** — `kid-nagging` 낱말 24개(요청 16단어 포함) · `kid-nagging-counter/school/vacation` 각 5문장 + 전체 15문장(요청 8문장 포함, 12~15문장) · 멘탈 방어전 역할 분리(`dad` 기본값 호환 · `kid` 40단어·보스 5·아이템 3·팝업·문구·색감, `settings.mentalRole` 저장, 자녀 `deckId: stress-defense-kid`, 진행 중 역할 전환 시 인트로 복귀) — `test_logic.py` 194 · `test_app.py` 440 전부 통과
- [x] **003-5** — 장문 3줄 표시 + 박스 바깥 `… 외 N줄`, 멘탈 방어전 5단계(Lv.1~Lv.5) + ∞ 무한 모드(해금·단계별 gimick·단계별 기록 deckId·도달 단계/배지/다음 단계 버튼), 인증 카드 PNG 로컬 생성·공유, `test_logic.py` 216 · `test_app.py` 532 전부 통과
- [x] **003-6** — 멘탈 방어전 인트로 축약(제목·한 줄 안내·스테이지 칩·한 줄 힌트·바로 시작)과 `? 규칙` 패널 분리, 잠긴 칩 `disabled` 속성, 역할 칩 구분점 제거, 멘탈 토스트 상단 배치, 타깃 로딩 스켈레톤, 다크 배너 4:1 비율 보정(`object-position: center top`), README·SPEC 정합성/오타 정리 · `test_logic.py` 222 · `test_app.py` 추가분 포함 전부 통과
- [x] 모바일 반응형 — 360~390px 좁은 화면 타격 조정, `.wrap`·`body`·`.toast` `env(safe-area-inset-bottom)`
- [ ] 실제 브라우저(Chrome/모바일 Safari) 에서의 한글 IME 조합·레이아웃 육안 확인 — 배포 후 확인 항목
