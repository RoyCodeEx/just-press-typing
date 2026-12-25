// mentalDefense.js — 🛡️ 멘탈 방어전 (구 '산성비' 리뉴얼)
//  "오늘 받은 스트레스, 키보드로 다 쳐서 날린다."
//  - 위에서 떨어지는 스트레스 단어를 그대로 치면 앰버/골드 락온 표시 → Enter 또는 Space 로 격파
//    (자동 격파 금지: 정확히 일치해도 Enter/Space 를 눌러야 파편·효과음·점수·스트레스 감소가 일어난다)
//  - Space 는 preventDefault 로 공백 문자를 남기지 않는다 (물리 키보드·가상 키보드 모두)
//  - 캔버스 렌더링 + 파티클
//  - 스트레스 지수 100% → 0% 달성 시 "오늘 하루, 잘 버텼다!" 클리어
//  - 목숨 3개: 단어가 바닥에 닿으면 목숨 -1, 스트레스 +4%
//  - 타격감 4종: 파편 폭발 · 격파 효과음 · 스트레스 게이지 · 콤보 진화(앰버→네온 오렌지→골드, ×2/×3)
//  - 레벨이 오를수록 낙하 속도·생성 빈도·단어 길이가 올라간다
//  - 특수 아이템 단어: 칼퇴(슬로우 35%·5초) · 연차(전체 소거) · 보너스(목숨 +1·스트레스 -15%p)
//  - 보스 단어: HP 2~3, 단어 바로 위 HP 바·핍. 한 번 맞출 때마다 1 데미지, 최후의 한 방은 대형 폭발
//  - 40대 속마음 팝업: 격파 지점 위에 찰진 한마디가 떠올라 사라진다 (data/stressWords.json 에서 편집)
//  - FEVER TIME: 5콤보 달성 시 6초간 ×3 점수 · 2배 파티클 · 골드 글로우
//  - 위기 연출: 목숨 1개면 붉은 심장박동 비네트, 바닥 위험 구역(하단 22%) 단어는 흔들림 + DANGER 태그

import { countJamo } from "./engine.js";

const MAX_STRESS = 100;
const WORDS_TO_CLEAR = 20;
const STRESS_PER_WORD = MAX_STRESS / WORDS_TO_CLEAR; // 5
const STRESS_PENALTY_DROP = 4;
const LIVES_MAX = 3;
const WORDS_PER_LEVEL = 5;
const MAX_LEVEL = 10;
const MAX_DROPS = 7;
const FONT_STACK = 'Pretendard, "Noto Sans KR", system-ui, sans-serif';
const PLACEHOLDER = '단어를 따라 치고 Enter / Space로 펑! 💥';
const FLOOR_INSET = 42; // 캔버스 하단 가장자리의 컴팩트 입력 리드아웃 영역 (px)
const IME_TAIL_WINDOW_MS = 450; // 격파 직후 잔여 compositionend/input 을 버리는 억제 창

// ---- 특수 아이템 / 보스 / FEVER / 위기 연출 수치 ----
const SPECIAL_KILL_CADENCE = 4; // 일반 격파 4번마다 다음 생성은 특수 아이템 (화면에 하나만)
const BOSS_KILL_CADENCE = 8; // 격파 8번마다 다음 생성은 보스 단어 (보스·아이템과 겹치지 않음)
const BOSS_STRESS_DROP = 12; // 보스 최후의 한 방: 스트레스 -12%p
const BOSS_PENALTY_DROP = 8; // 보스가 바닥에 닿으면 스트레스 +8%p
const BOSS_SCORE_BONUS = 600; // 보스 격파 보너스 점수 (× 배수)
const DANGER_ZONE_FRAC = 0.22; // 바닥선 위 마지막 22% 구역 = 위험 구역
const DANGER_MIN_PX = 44;
const POPUP_DURATION_MS = 1200; // 속마음 팝업이 떠 있다 사라지는 시간
const DEFAULT_SLOW_MS = 5000;
const DEFAULT_SLOW_FACTOR = 0.35;

const TIER_COLORS = [
  ["#f59e0b", "#fbbf24", "#f4efe6"],
  ["#fb923c", "#fdba74", "#fff7ed", "#f59e0b"],
  ["#fde047", "#facc15", "#fff7ed", "#f59e0b"]
];
const FEVER_COLORS = ["#fde047", "#fbbf24", "#fff7ed", "#f59e0b", "#fef08a"];
const SLOW_COLORS = ["#67e8f9", "#a5f3fc", "#22d3ee", "#ecfeff"];
const NUKE_COLORS = ["#fde047", "#fb923c", "#fff7ed", "#f59e0b"];
const HEAL_COLORS = ["#34d399", "#6ee7b7", "#a7f3d0", "#ecfdf5"];
const BOSS_COLORS = ["#f87171", "#fbbf24", "#fca5a5", "#fff1f2"];

const SPECIAL_COLORS = {
  slow: { fill: "#0c4a5e", stroke: "#67e8f9", glow: "#22d3ee", text: "#ecfeff" },
  nuke: { fill: "#5b3a06", stroke: "#fde047", glow: "#fbbf24", text: "#fefce8" },
  heal: { fill: "#065f46", stroke: "#34d399", glow: "#10b981", text: "#ecfdf5" }
};

const DEFAULT_SPECIALS = [
  { word: "칼퇴", type: "slow", icon: "❄", label: "칼퇴 슬로우", durationMs: DEFAULT_SLOW_MS, speedFactor: DEFAULT_SLOW_FACTOR },
  { word: "연차", type: "nuke", icon: "💥", label: "연차", stressPerWord: 5 },
  { word: "보너스", type: "heal", icon: "💚", label: "보너스", heal: 1, stressDrop: 15 }
];
const DEFAULT_BOSSES = ["연말정산", "전사장애", "총체적난국", "감사실사", "긴급패치"];
const DEFAULT_QUIP_FALLBACK = ["휴, 하나 날렸다!", "속이 다 시원하네!", "오늘도 버틴다!", "멘탈 방어 성공!"];
const DEFAULT_FEVER = { threshold: 5, durationMs: 6000, extendMs: 1500, maxMs: 10000, multiplier: 3 };

// ---- 003-5: 5단계 + 무한 모드 (기존 Lv.1 은 003-4 규칙 그대로) ----
const GOOD_BONUS_DEFAULT = 80; // 좋은 단어를 치지 않고 바닥으로 보내면 주는 보너스 점수
const REVEAL_FRAC = 0.72; // 바닥선의 72% 아래(가까운 구간)에 오면 가려짐 자동 해제
const HIDE_FADE_START = 0.52; // 가림이 서서히 걷히기 시작하는 높이 비율
const FAKE_TRIGGER_FRAC = 0.42; // 페이크 가속이 터지는 높이 비율 (느리다 훅 빨라짐)
const FAKE_SLOW_FACTOR = 0.72; // 페이크 구간 초기 속도
const FAKE_FAST_MUL = 1.7; // 페이크 가속 시 속도 배수
const THOUGHT_POPUP_MS = 2200; // Lv.5+ 반투명 속마음 팝업 유지 시간
const ENDLESS_WAVE_WORDS = 20; // 무한 모드: 20격파마다 웨이브 +1 (속도·동시 낙하 상승)
const ENDLESS_BASE_MUL = 1.75;
const ENDLESS_MUL_STEP = 0.12;
const ENDLESS_BASE_CONCURRENT = 4;
const ENDLESS_MAX_CONCURRENT = 7;

const HIDE_MIX = { fog: 0.4, blink: 0.3, tail: 0.3 };

/**
 * 단계별 파라미터. Lv.1 은 003-4 이전 규칙과 완전히 같다(테스트·기존 기록 호환).
 *  speedMul     : 기본 낙하 속도 배율 (levelSpeed × speedMul)
 *  concurrent   : 동시에 떠 있을 수 있는 일반 단어 수(특수·보스도 같은 슬롯이 비어야 생성)
 *  hideRate     : 일반 단어가 가려질 확률 / hideMix = fog·blink·tail 비율
 *  swayRate     : 좌우 흔들림(지그재그) 확률 / swayAmp = 진폭(px)
 *  goodRate     : 좋은(함정) 단어 등장 확률 (Lv.4+)
 *  fakeAccelRate: 페이크 가속 확률 (Lv.4+)
 *  bossCadence  : 보스 등장 간격(격파 수) / specialCadence : 특수 아이템 등장 간격(격파 수)
 *  thoughtPopups: 반투명 속마음 팝업 (Lv.5+) / compositeSway: 가려진 단어도 흔들림 (Lv.5+)
 */
export const MENTAL_STAGES = [
  {
    id: "lv1", num: 1, name: "워밍업", label: "Lv.1 워밍업",
    hint: "Lv.1 · 기본 속도로 몸풀기",
    speedMul: 1.0, concurrent: 2,
    hideRate: 0, hideMix: null, swayRate: 0, swayAmp: 0,
    goodRate: 0, goodBonus: GOOD_BONUS_DEFAULT, fakeAccelRate: 0,
    bossCadence: BOSS_KILL_CADENCE, specialCadence: SPECIAL_KILL_CADENCE,
    thoughtPopups: false, compositeSway: false, bossSway: false,
    spawnBaseMs: 1500, spawnMinMs: 650, spawnStepMs: 110,
    badge: "잔소리 방어 Lv.1"
  },
  {
    id: "lv2", num: 2, name: "가속", label: "Lv.2 가속",
    hint: "Lv.2 · 빨라지고 단어가 좌우로 흔들려요",
    speedMul: 1.3, concurrent: 3,
    hideRate: 0, hideMix: null, swayRate: 0.28, swayAmp: 10,
    goodRate: 0, goodBonus: GOOD_BONUS_DEFAULT, fakeAccelRate: 0,
    bossCadence: 8, specialCadence: 5,
    thoughtPopups: false, compositeSway: false, bossSway: false,
    spawnBaseMs: 1400, spawnMinMs: 620, spawnStepMs: 110,
    badge: "잔소리 방어 Lv.2"
  },
  {
    id: "lv3", num: 3, name: "가려짐", label: "Lv.3 가려짐",
    hint: "Lv.3 · 일부 글자가 가려져요",
    speedMul: 1.45, concurrent: 3,
    hideRate: 0.45, hideMix: HIDE_MIX, swayRate: 0.12, swayAmp: 8,
    goodRate: 0, goodBonus: GOOD_BONUS_DEFAULT, fakeAccelRate: 0,
    bossCadence: 8, specialCadence: 5,
    thoughtPopups: false, compositeSway: false, bossSway: false,
    spawnBaseMs: 1350, spawnMinMs: 600, spawnStepMs: 110,
    badge: "잔소리 방어 Lv.3"
  },
  {
    id: "lv4", num: 4, name: "함정·혼란", label: "Lv.4 함정·혼란",
    hint: "Lv.4 · 좋은 단어 함정과 페이크 가속이 나와요",
    speedMul: 1.6, concurrent: 4,
    hideRate: 0.35, hideMix: HIDE_MIX, swayRate: 0.15, swayAmp: 9,
    goodRate: 0.22, goodBonus: GOOD_BONUS_DEFAULT, fakeAccelRate: 0.15,
    bossCadence: 7, specialCadence: 6,
    thoughtPopups: false, compositeSway: false, bossSway: false,
    spawnBaseMs: 1250, spawnMinMs: 560, spawnStepMs: 110,
    badge: "잔소리 방어 Lv.4"
  },
  {
    id: "lv5", num: 5, name: "보스 러시", label: "Lv.5 보스 러시",
    hint: "Lv.5 · 보스가 몰려오고 속마음이 들려요",
    speedMul: 1.75, concurrent: 4,
    hideRate: 0.5, hideMix: HIDE_MIX, swayRate: 0.35, swayAmp: 10,
    goodRate: 0.2, goodBonus: GOOD_BONUS_DEFAULT, fakeAccelRate: 0.15,
    bossCadence: 5, specialCadence: 6,
    thoughtPopups: true, compositeSway: true, bossSway: true,
    spawnBaseMs: 1150, spawnMinMs: 520, spawnStepMs: 110,
    badge: "명예 졸업", graduate: true
  },
  {
    id: "endless", num: 6, name: "무한 모드", label: "∞ 무한 모드",
    hint: "∞ · 클리어 없이 속도가 계속 올라가요",
    speedMul: ENDLESS_BASE_MUL, concurrent: ENDLESS_BASE_CONCURRENT,
    hideRate: 0.5, hideMix: HIDE_MIX, swayRate: 0.35, swayAmp: 10,
    goodRate: 0.2, goodBonus: GOOD_BONUS_DEFAULT, fakeAccelRate: 0.15,
    bossCadence: 6, specialCadence: 6,
    thoughtPopups: true, compositeSway: true, bossSway: true,
    spawnBaseMs: 1100, spawnMinMs: 480, spawnStepMs: 110,
    endless: true, badge: "무한 모드"
  }
];

/** id 로 스테이지 설정 찾기 (없으면 Lv.1) */
export function getMentalStage(stageId) {
  for (let i = 0; i < MENTAL_STAGES.length; i++) {
    if (MENTAL_STAGES[i].id === stageId) return MENTAL_STAGES[i];
  }
  return MENTAL_STAGES[0];
}

/** UI 용 복사본 목록 */
export function getMentalStages() {
  return MENTAL_STAGES.map(function (s) { return Object.assign({}, s); });
}

/** 인트로 스테이지 칩 선택 시 보여 주는 한 줄 요약 힌트 (003-6) */
export function getMentalStageHint(stageId) {
  const s = getMentalStage(stageId);
  return s.hint || (s.label + " · 기본 규칙");
}

const GOOD_COLORS = { badge: "🌿", fill: "#064e3b", fillLocked: "rgba(6,78,59,0.94)", stroke: "#34d399", glow: "#10b981", text: "#ecfdf5", cap: "#a7f3d0" };

function clamp(v, a, b) {
  return Math.max(a, Math.min(b, v));
}

/** OS의 움직임 최소화(prefers-reduced-motion) 설정이면 캔버스 맥동·흔들림을 멈춘다 */
function prefersReducedMotion() {
  try {
    return !!(globalThis.matchMedia && globalThis.matchMedia("(prefers-reduced-motion: reduce)").matches);
  } catch (e) {
    return false;
  }
}

function roundRectPath(ctx, x, y, w, h, r) {
  const rr = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + rr, y);
  ctx.arcTo(x + w, y, x + w, y + h, rr);
  ctx.arcTo(x + w, y + h, x, y + h, rr);
  ctx.arcTo(x, y + h, x, y, rr);
  ctx.arcTo(x, y, x + w, y, rr);
  ctx.closePath();
}

export function createMentalDefense(options) {
  const opts = options || {};
  const canvas = opts.canvas;
  const wrap = opts.wrap;
  const input = opts.input;
  const mirror = opts.mirror;
  const els = opts.els || {};
  const getPool = opts.getPool || function () { return []; };
  const getExtras = opts.getExtras || function () { return null; };
  const sound = opts.sound || {};
  const showOverlay = opts.showOverlay || function () {};
  const onStats = opts.onStats || function () {};
  const onEnd = opts.onEnd || function () {};
  const isModalOpen = opts.isModalOpen || function () { return false; };

  const ctx = canvas.getContext("2d");
  let colors = readColors();

  let state = "idle"; // idle | running | cleared | over
  let rafId = 0;
  let lastTs = 0;
  let width = 0;
  let height = 0;
  let dpr = 1;
  let drops = [];
  let particles = [];
  let rings = [];
  let popups = [];
  let pendingBursts = [];
  let typed = "";
  let composing = false;
  // 격파 직후 IME 꼬리(마지막 음절 '물' 등) 억제 상태
  let tailWord = null;
  let tailSuppress = false;
  let tailSuppressUntil = 0;
  let tailTimer = 0;
  let refocusTimer = 0;
  let spawnTimer = 0;
  let lastStatsAt = 0;
  let shakeUntil = 0;
  let shakeMag = 0;
  let game = null;
  let dropSeq = 0;
  let resizeObserver = null;

  // ---- 확장 연출 상태 ----
  let clockMs = 0; // update(dt) 로만 흐르는 게임 시계 (지연 파편용)
  let slowRemainingMs = 0;
  let activeSlowFactor = DEFAULT_SLOW_FACTOR;
  let feverRemainingMs = 0;
  let feverCount = 0;
  let killsSinceSpecial = 0;
  let killsSinceBoss = 0;
  let pendingBoss = false;
  let specialsSpawned = 0;
  let bossesSpawned = 0;
  let bossHits = 0;
  let bossDefeats = 0;
  let lastBurst = null;
  let lastItem = null;
  let lastHeal = null;
  let lastNuke = null;
  let lastBossHit = null;
  let lastBossDown = null;
  let lastDangerTags = 0; // 마지막 draw 에서 DANGER 태그를 그린 단어 수
  // ---- 003-5 단계 상태 ----
  let stage = MENTAL_STAGES[0];
  let lastGoodSent = null;
  let lastGoodMistake = null;
  let lastFakeTrigger = null;

  /* ---------------- 스테이지 파라미터 ---------------- */

  function currentWave() {
    if (!stage.endless || !game) return 1;
    return 1 + Math.floor(game.destroyed / ENDLESS_WAVE_WORDS);
  }

  function stageSpeedMul() {
    if (stage.endless) return ENDLESS_BASE_MUL + ENDLESS_MUL_STEP * (currentWave() - 1);
    return stage.speedMul;
  }

  function stageConcurrent() {
    if (stage.endless) return Math.min(ENDLESS_MAX_CONCURRENT, ENDLESS_BASE_CONCURRENT + Math.floor((currentWave() - 1) / 2));
    return stage.concurrent;
  }

  function stageBossCadence() {
    return stage.bossCadence || BOSS_KILL_CADENCE;
  }

  function stageSpecialCadence() {
    return stage.specialCadence || SPECIAL_KILL_CADENCE;
  }

  function stageSpawnInterval(level) {
    return Math.max(stage.spawnMinMs || 650, (stage.spawnBaseMs || 1500) - (level - 1) * (stage.spawnStepMs || 110));
  }

  function stageGoodBonus() {
    return typeof stage.goodBonus === "number" ? stage.goodBonus : GOOD_BONUS_DEFAULT;
  }

  function stageBadge(clearedNow) {
    if (stage.endless) {
      const secs = Math.round((game ? Math.max(0, (game.endTime || Date.now()) - game.startTime) : 0) / 1000);
      return "∞ 무한 모드 " + secs + "초 · 격파 " + (game ? game.destroyed : 0);
    }
    if (clearedNow) return stage.graduate ? "🎓 명예 졸업" : (stage.badge || ("잔소리 방어 Lv." + stage.num));
    return "도달 " + stage.label;
  }

  /* ---------------- 설정 (data/stressWords.json 확장 키) ---------------- */

  function extras() {
    return getExtras() || {};
  }

  function specialDefs() {
    const s = extras().specials;
    return Array.isArray(s) && s.length ? s : DEFAULT_SPECIALS;
  }

  function specialDefFor(type) {
    const list = specialDefs();
    for (let i = 0; i < list.length; i++) {
      if (list[i] && list[i].type === type) return list[i];
    }
    return null;
  }

  function bossWords() {
    const b = extras().bosses;
    return Array.isArray(b) && b.length ? b : DEFAULT_BOSSES;
  }

  function feverCfg() {
    const f = extras().fever || {};
    function num(v, d) {
      return typeof v === "number" && isFinite(v) && v > 0 ? v : d;
    }
    return {
      threshold: num(f.threshold, DEFAULT_FEVER.threshold),
      durationMs: num(f.durationMs, DEFAULT_FEVER.durationMs),
      extendMs: num(f.extendMs, DEFAULT_FEVER.extendMs),
      maxMs: num(f.maxMs, DEFAULT_FEVER.maxMs),
      multiplier: num(f.multiplier, DEFAULT_FEVER.multiplier)
    };
  }

  function quipFallback() {
    const list = extras().quipFallback;
    return Array.isArray(list) && list.length ? list : DEFAULT_QUIP_FALLBACK;
  }

  function readColors() {
    let cs;
    try {
      cs = globalThis.getComputedStyle(canvas || globalThis.document.documentElement);
    } catch (e) {
      cs = null;
    }
    function v(name, fallback) {
      if (!cs) return fallback;
      const val = cs.getPropertyValue(name);
      return val && val.trim() ? val.trim() : fallback;
    }
    return {
      surface: v("--surface", "#1e2430"),
      surface2: v("--surface-2", "#262e3e"),
      fg: v("--fg", "#f4efe6"),
      muted: v("--muted", "#9aa3b2"),
      accent: v("--accent", "#f59e0b"),
      accentSoft: v("--accent-soft", "rgba(245,158,11,0.16)"),
      hot: v("--hot", "#fb923c"),
      gold: v("--gold", "#fde047"),
      wrong: v("--wrong", "#f87171"),
      wrongBg: v("--wrong-bg", "rgba(248,113,113,0.16)"),
      composing: v("--composing", "#60a5fa"),
      composingBg: v("--composing-bg", "rgba(96,165,250,0.16)"),
      ok: v("--ok", "#4ade80"),
      border: v("--border", "rgba(244,239,230,0.10)")
    };
  }

  /* ---------------- 크기 / 좌표 ---------------- */

  function resize() {
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const prevHeight = height;
    width = Math.max(200, Math.round(rect.width) || 320);
    height = Math.max(200, Math.round(rect.height) || 300);
    dpr = Math.min(2, globalThis.devicePixelRatio || 1);
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    colors = readColors();
    // 캔버스 높이가 바뀌면(가상 키보드 표시/숨김 전환) 떨어지는 단어의 세로 위치를 비율로 맞춰
    // 바닥 아래로 밀려 갑자기 놓침 처리되지 않도록 한다. floor / dangerLine 은 height 에서 매 프레임 계산된다.
    if (prevHeight > 0 && prevHeight !== height) {
      const ratio = height / prevHeight;
      const floorY = Math.max(0, height - FLOOR_INSET);
      drops.forEach(function (d) {
        // 위에서 막 생성된 단어(y < 0)는 그대로 두고, 바닥 아래로 밀린 경우만 floor 위로 올린다
        d.y = Math.min(d.y * ratio, Math.max(0, floorY - d.h));
      });
    }
    // 화면 밖으로 나간 단어는 안쪽으로 다시 배치
    drops.forEach(function (d) {
      if (typeof d.baseX === "number") d.baseX = clamp(d.baseX, 6, Math.max(6, width - d.w - 6));
      d.x = clamp(d.x, 6, Math.max(6, width - d.w - 6));
    });
  }

  /* ---------------- 게임 상태 ---------------- */

  function initRun() {
    game = {
      stress: MAX_STRESS,
      lives: LIVES_MAX,
      score: 0,
      level: 1,
      combo: 0,
      maxCombo: 0,
      destroyed: 0,
      mistakes: 0,
      dropped: 0,
      jamo: 0,
      goodPassed: 0,
      goodMistakes: 0,
      startTime: Date.now(),
      endTime: 0
    };
    drops = [];
    particles = [];
    rings = [];
    popups = [];
    pendingBursts = [];
    typed = "";
    composing = false;
    endImeTailSuppress();
    if (refocusTimer) {
      globalThis.clearTimeout(refocusTimer);
      refocusTimer = 0;
    }
    spawnTimer = 0;
    shakeUntil = 0;
    clockMs = 0;
    slowRemainingMs = 0;
    activeSlowFactor = DEFAULT_SLOW_FACTOR;
    feverRemainingMs = 0;
    feverCount = 0;
    killsSinceSpecial = 0;
    killsSinceBoss = 0;
    pendingBoss = false;
    specialsSpawned = 0;
    bossesSpawned = 0;
    bossHits = 0;
    bossDefeats = 0;
    lastBurst = null;
    lastItem = null;
    lastHeal = null;
    lastNuke = null;
    lastBossHit = null;
    lastBossDown = null;
    lastGoodSent = null;
    lastGoodMistake = null;
    lastFakeTrigger = null;
    if (input) input.value = "";
    updateMirror("");
    syncWrapFx();
    updateFxHud();
    pushStats();
  }

  function getElapsedMs() {
    if (!game) return 0;
    const end = game.endTime || Date.now();
    return Math.max(1200, end - game.startTime);
  }

  function getStats() {
    if (!game) {
      return { cpm: 0, accuracy: 100, errors: 0, combo: 0, score: 0, level: 1, stress: MAX_STRESS, lives: LIVES_MAX, destroyed: 0 };
    }
    const cpm = Math.round(game.jamo / (getElapsedMs() / 60000));
    const hits = game.destroyed;
    const errs = game.mistakes + game.dropped;
    const accuracy = hits + errs > 0 ? Math.round((hits / (hits + errs)) * 1000) / 10 : 100;
    return {
      cpm: cpm,
      accuracy: accuracy,
      errors: errs,
      combo: game.combo,
      score: game.score,
      level: game.level,
      stress: game.stress,
      lives: game.lives,
      destroyed: hits
    };
  }

  function result() {
    const s = getStats();
    const end = game ? game.endTime || Date.now() : Date.now();
    const start = game ? game.startTime : end;
    return {
      cleared: state === "cleared",
      score: s.score,
      cpm: s.cpm,
      accuracy: s.accuracy,
      errorCount: s.errors,
      maxCombo: game ? game.maxCombo : 0,
      sessionDuration: Math.max(0, end - start),
      survivalMs: Math.max(0, end - start),
      destroyed: game ? game.destroyed : 0,
      level: game ? game.level : 1,
      stage: stage.id,
      stageName: stage.name,
      stageLabel: stage.label,
      stageNum: stage.num,
      wave: currentWave(),
      goodPassed: game ? game.goodPassed : 0,
      goodMistakes: game ? game.goodMistakes : 0,
      badge: stageBadge(state === "cleared")
    };
  }

  function pushStats() {
    const s = getStats();
    if (els.stressText) els.stressText.textContent = Math.round(s.stress) + "%";
    if (els.stressFill) {
      els.stressFill.style.width = clamp(s.stress, 0, 100) + "%";
      els.stressFill.classList.toggle("low", s.stress <= 30);
    }
    if (els.lives) {
      let html = "";
      for (let i = 0; i < LIVES_MAX; i++) {
        html += i < s.lives ? "♥ " : '<span class="off">♡ </span>';
      }
      els.lives.innerHTML = html;
    }
    if (els.score) els.score.textContent = s.score.toLocaleString("ko-KR") + "점";
    if (els.level) els.level.textContent = "Lv." + s.level;
    if (els.combo) {
      const c = s.combo;
      const tier = c >= 10 ? 2 : c >= 5 ? 1 : 0;
      if (c === 0) {
        els.combo.textContent = "0";
        els.combo.className = "v";
      } else {
        els.combo.textContent = c + (tier === 1 ? " ×2" : tier === 2 ? " ×3" : "");
        els.combo.className = "v combo-badge tier-" + tier;
      }
    }
    syncWrapFx();
    updateFxHud();
    onStats(s);
  }

  /** 캔버스 래퍼 클래스: 목숨 1(붉은 심장박동) · FEVER(앰버 글로우) · 슬로우(차가운 틴트) */
  function syncWrapFx() {
    if (!wrap || !wrap.classList) return;
    const running = state === "running" && !!game;
    wrap.classList.toggle("low-life", running && game.lives === 1);
    wrap.classList.toggle("fever", running && feverRemainingMs > 0);
    wrap.classList.toggle("slow-mo", running && slowRemainingMs > 0);
  }

  /** FEVER 배지 · 타이머 바, 슬로우(칼퇴/휴강) 카운트다운 배지 갱신 */
  function updateFxHud() {
    const fc = feverCfg();
    const feverOn = state === "running" && feverRemainingMs > 0;
    if (els.fever) els.fever.hidden = !feverOn;
    if (els.feverFill) {
      els.feverFill.style.width = feverOn ? clamp((feverRemainingMs / fc.durationMs) * 100, 0, 100) + "%" : "0%";
    }
    const slowOn = state === "running" && slowRemainingMs > 0;
    if (els.slowBadge) {
      els.slowBadge.hidden = !slowOn;
      if (slowOn) {
        // 003-4: 역할별 슬로우 아이템 이름을 그대로 쓴다 (40대 가장 = 칼퇴 슬로우 / 자녀 = 휴강 슬로우)
        const slowDef = specialDefFor("slow");
        const slowIcon = (slowDef && slowDef.icon) || "❄";
        const slowLabel = (slowDef && slowDef.label) || "칼퇴 슬로우";
        const tenths = Math.ceil(slowRemainingMs / 100) / 10;
        const txt = slowIcon + " " + slowLabel + " " + tenths.toFixed(1) + "s";
        if (els.slowBadge.textContent !== txt) els.slowBadge.textContent = txt;
      }
    }
  }

  function currentLockOn() {
    if (state !== "running" || !typed) return null;
    const primary = findPrimary(typed);
    return primary && primary.word === typed ? primary : null;
  }

  function updateMirror(v) {
    if (!mirror) return;
    if (!v) {
      mirror.innerHTML = '<span class="placeholder">' + PLACEHOLDER + '</span>';
      if (mirror.classList) mirror.classList.remove("locked");
    } else {
      mirror.textContent = v;
      if (mirror.classList) mirror.classList.toggle("locked", !!currentLockOn());
    }
  }

  /* ---------------- 사운드 / 흔들림 ---------------- */

  function shake(mag, dur) {
    shakeMag = mag;
    shakeUntil = performance.now() + dur;
    if (wrap) {
      wrap.classList.remove("shaking");
      void wrap.offsetWidth;
      wrap.classList.add("shaking");
    }
  }

  function shatterFlash() {
    if (!wrap) return;
    wrap.classList.remove("shatter");
    void wrap.offsetWidth;
    wrap.classList.add("shatter");
    globalThis.setTimeout(function () {
      if (wrap) wrap.classList.remove("shatter");
    }, 240);
  }

  /* ---------------- 단어 생성 / 낙하 ---------------- */

  function levelSpeed(level) {
    return 26 + (level - 1) * 9;
  }

  function spawnInterval(level) {
    return Math.max(650, 1500 - (level - 1) * 110);
  }

  function pickWord() {
    const pool = (getPool() || []).filter(function (w) {
      return typeof w === "string" && w.length > 0;
    });
    if (!pool.length) return null;
    const onScreen = {};
    drops.forEach(function (d) { onScreen[d.word] = true; });

    let maxLen = game.level <= 1 ? 4 : game.level <= 2 ? 5 : 12;
    let candidates = pool.filter(function (w) { return w.length <= maxLen && !onScreen[w]; });
    if (!candidates.length) {
      candidates = pool.filter(function (w) { return w.length <= maxLen; });
    }
    if (!candidates.length) candidates = pool;
    return candidates[Math.floor(Math.random() * candidates.length)];
  }

  function hasKind(kind) {
    for (let i = 0; i < drops.length; i++) {
      if (drops[i].kind === kind) return true;
    }
    return false;
  }

  function countKind(kind) {
    let n = 0;
    for (let i = 0; i < drops.length; i++) {
      if (drops[i].kind === kind) n += 1;
    }
    return n;
  }

  /** 가려짐 종류 뽑기 (Lv.3+): fog(안개) · blink(점멸) · tail(뒷글자) */
  function rollHide() {
    if (!stage.hideRate || Math.random() >= stage.hideRate) return null;
    const mix = stage.hideMix || HIDE_MIX;
    const r = Math.random();
    if (r < (mix.fog || 0)) return "fog";
    if (r < (mix.fog || 0) + (mix.blink || 0)) return "blink";
    return "tail";
  }

  /** 일반 스트레스 단어 생성 (Lv.2+ 흔들림 · Lv.3+ 가려짐 · Lv.4+ 페이크 가속) */
  function spawnDrop() {
    const word = pickWord();
    if (!word) return false;
    ctx.font = "800 19px " + FONT_STACK;
    const w = Math.ceil(ctx.measureText(word).width) + 30;
    const h = 38;
    const x = 6 + Math.random() * Math.max(1, width - w - 12);
    const base = levelSpeed(game.level) * stageSpeedMul();
    const vy = base * (0.85 + Math.random() * 0.3);
    // Lv.1 은 아래 추가 난수가 전혀 소비되지 않아 예전과 완전히 같은 낙하를 만든다.
    const hide = rollHide();
    let sway = 0;
    if (stage.swayRate > 0) {
      if (hide && stage.compositeSway) sway = stage.swayAmp || 8;
      else if (Math.random() < stage.swayRate) sway = (stage.swayAmp || 8) * (0.7 + Math.random() * 0.6);
    }
    const fake = stage.fakeAccelRate > 0 && Math.random() < stage.fakeAccelRate;
    drops.push({
      id: ++dropSeq,
      kind: "word",
      word: word,
      x: x,
      baseX: x,
      y: -h - 4,
      w: w,
      h: h,
      vy: fake ? vy * FAKE_SLOW_FACTOR : vy,
      baseVy: vy,
      fake: !!fake,
      fakeDone: false,
      sway: sway,
      swayPhase: Math.random() * Math.PI * 2,
      swayFreq: 1.6 + Math.random() * 1.2,
      hide: hide,
      danger: false
    });
    return true;
  }

  /** 좋은(함정) 단어 생성 — Lv.4+ (치지 말고 바닥으로 보내면 보너스) */
  function spawnGood() {
    const list = (extras().goodWords || []).filter(function (w) {
      return typeof w === "string" && w.length > 0;
    });
    if (!list.length) return false;
    const onScreen = {};
    drops.forEach(function (d) { onScreen[d.word] = true; });
    let candidates = list.filter(function (w) { return !onScreen[w]; });
    if (!candidates.length) candidates = list;
    const word = candidates[Math.floor(Math.random() * candidates.length)];
    ctx.font = "800 19px " + FONT_STACK;
    const w = Math.ceil(ctx.measureText(word).width) + 64;
    const h = 40;
    const x = 6 + Math.random() * Math.max(1, width - w - 12);
    const base = levelSpeed(game.level) * stageSpeedMul();
    drops.push({
      id: ++dropSeq,
      kind: "good",
      word: word,
      icon: GOOD_COLORS.badge,
      x: x,
      baseX: x,
      y: -h - 4,
      w: w,
      h: h,
      vy: base * (0.8 + Math.random() * 0.2),
      sway: 0,
      hide: null,
      danger: false
    });
    return true;
  }

  /** 반짝이는 특수 아이템 단어 생성 (칼퇴 → 연차 → 보너스 순환) */
  function spawnSpecial() {
    const defs = specialDefs();
    const def = defs[specialsSpawned % defs.length];
    if (!def || !def.word) return false;
    specialsSpawned += 1;
    killsSinceSpecial = 0;
    ctx.font = "800 20px " + FONT_STACK;
    const w = Math.ceil(ctx.measureText(def.word).width) + 56;
    const h = 42;
    const x = 6 + Math.random() * Math.max(1, width - w - 14);
    const base = levelSpeed(game.level) * stageSpeedMul();
    drops.push({
      id: ++dropSeq,
      kind: "special",
      special: def.type,
      icon: def.icon || "★",
      label: def.label || def.word,
      def: def,
      word: def.word,
      x: x,
      baseX: x,
      y: -h - 4,
      w: w,
      h: h,
      vy: base * 0.82,
      danger: false
    });
    return true;
  }

  /** 덩치 큰 보스 단어 생성 (HP 2~3) */
  function spawnBoss() {
    const words = bossWords();
    const word = words[bossesSpawned % words.length];
    if (!word) return false;
    bossesSpawned += 1;
    pendingBoss = false;
    killsSinceBoss = 0;
    ctx.font = "900 26px " + FONT_STACK;
    const w = Math.ceil(ctx.measureText(word).width) + 48;
    const h = 58;
    const maxHp = word.length >= 5 ? 3 : 2;
    const x = 6 + Math.random() * Math.max(1, width - w - 14);
    const base = levelSpeed(game.level) * stageSpeedMul();
    drops.push({
      id: ++dropSeq,
      kind: "boss",
      word: word,
      x: x,
      baseX: x,
      y: -h - 16,
      w: w,
      h: h,
      vy: base * 0.78,
      hp: maxHp,
      maxHp: maxHp,
      sway: stage.bossSway ? 8 : 0,
      swayPhase: Math.random() * Math.PI * 2,
      swayFreq: 1.2,
      hide: null,
      danger: false
    });
    return true;
  }

  /** 다음 생성물 결정: 보스(대기 중) → 특수 아이템 → 좋은 단어(함정) → 일반 단어 */
  function spawnNext() {
    // 동시 낙하 슬롯: 일반 단어 + 좋은 단어 수가 단계 한도를 넘으면 새로 만들지 않는다.
    const wordsOn = countKind("word") + countKind("good");
    if (wordsOn >= stageConcurrent()) return;
    if (pendingBoss && !hasKind("boss") && !hasKind("special")) {
      if (spawnBoss()) return;
    }
    if (killsSinceSpecial >= stageSpecialCadence() && !hasKind("special") && !hasKind("boss") && !pendingBoss) {
      if (spawnSpecial()) return;
    }
    if (stage.goodRate > 0 && !hasKind("good") && Math.random() < stage.goodRate) {
      if (spawnGood()) return;
    }
    spawnDrop();
  }

  /* ---------------- 파티클 ---------------- */

  function spawnBurst(cx, cy, tier, count, burstOpts) {
    const o = burstOpts || {};
    const palette = o.palette || TIER_COLORS[tier] || TIER_COLORS[0];
    const n = count || 26 + tier * 10;
    for (let i = 0; i < n; i++) {
      const ang = Math.random() * Math.PI * 2;
      const sp = 70 + Math.random() * (220 + tier * 90);
      particles.push({
        x: cx,
        y: cy,
        vx: Math.cos(ang) * sp,
        vy: Math.sin(ang) * sp - 40,
        life: 0.5 + Math.random() * 0.45,
        maxLife: 0.95,
        size: 2 + Math.random() * 3.6,
        color: palette[Math.floor(Math.random() * palette.length)],
        rot: Math.random() * Math.PI,
        vr: (Math.random() - 0.5) * 14,
        square: Math.random() < 0.55,
        spark: !!o.fever
      });
    }
    if (!o.skipRing) {
      rings.push({
        x: cx,
        y: cy,
        r: 12,
        vr: 240 + tier * 60,
        life: 0.34,
        maxLife: 0.34,
        color: palette[0],
        lineWidth: 3
      });
    }
  }

  function pushRing(x, y, color, vr, life, lineWidth) {
    rings.push({ x: x, y: y, r: 14, vr: vr, life: life, maxLife: life, color: color, lineWidth: lineWidth });
  }

  function scheduleBurst(at, x, y, tier, count, burstOpts) {
    pendingBursts.push({ at: at, x: x, y: y, tier: tier, count: count, opts: burstOpts || null });
  }

  /* ---------------- 40대 속마음 팝업 ---------------- */

  function pushPopup(text, x, y, kind, big) {
    if (!text) return;
    const ms = big ? THOUGHT_POPUP_MS : POPUP_DURATION_MS;
    const life = ms / 1000;
    popups.push({
      text: String(text),
      x: x,
      y: y,
      life: life,
      maxLife: life,
      kind: kind || "word",
      big: !!big
    });
    if (popups.length > 6) popups.shift();
  }

  function spawnQuip(word, cx, cy, isBoss) {
    const ex = extras();
    const quips = ex.quips || {};
    const bossQuips = ex.bossQuips || {};
    let text = null;
    if (isBoss && bossQuips[word]) text = bossQuips[word];
    if (!text && quips[word]) text = quips[word];
    if (!text) {
      const fb = quipFallback();
      text = fb[Math.floor(Math.random() * fb.length)];
    }
    if (!text) return;
    // Lv.5+: 반투명 속마음 팝업이 화면 일부를 더 길게 덮는다
    pushPopup(text, cx, cy - 24, isBoss ? "boss" : "word", !!stage.thoughtPopups);
  }

  /* ---------------- 입력 판정 ---------------- */

  function setInputValue(v) {
    if (input && input.value !== v) input.value = v;
    typed = v;
    updateMirror(v);
  }

  function findPrimary(v) {
    let best = null;
    for (let i = 0; i < drops.length; i++) {
      const d = drops[i];
      if (d.word.indexOf(v) === 0) {
        if (!best || d.y > best.y) best = d;
      }
    }
    return best;
  }

  function evaluate(v, isComposing) {
    if (state !== "running") return;
    v = String(v == null ? "" : v).replace(/[\r\n\t]/g, "");
    typed = v;
    updateMirror(v);
    if (!v) return;

    const primary = findPrimary(v);
    if (!primary) {
      if (!isComposing) missTyped(v);
      return;
    }
    // 단어와 정확히 일치해도 여기서는 격파하지 않는다 — 락온(조준) 표시만 하고 Enter/Space 대기
  }

  /* ---------------- IME 꼬리 억제 ----------------
     한글 조합 중(마지막 음절이 아직 조합 버퍼에 있는 상태)에 Enter/Space 로 격파하면,
     keydown 안에서 input.value = "" 만 해도 OS IME 조합 세션이 끝나지 않아
     곧바로 뒤따라오는 compositionend / input 이 마지막 음절('물')을 입력창에 다시 넣는다.
     → 내부 상태를 즉시 비우고, blur → value="" → 다음 틱에 value="" + 재포커스로 조합을 끊은 뒤,
       짧은 시간 창 동안 뒤따르는 compositionend / input 을 무시하고 다시 들어온 글자도 지운다. */

  function endImeTailSuppress() {
    tailSuppress = false;
    tailWord = null;
    tailSuppressUntil = 0;
    if (tailTimer) {
      globalThis.clearTimeout(tailTimer);
      tailTimer = 0;
    }
  }

  function beginImeTailSuppress(word) {
    tailWord = word || null;
    tailSuppress = true;
    tailSuppressUntil = Date.now() + IME_TAIL_WINDOW_MS;
    if (tailTimer) globalThis.clearTimeout(tailTimer);
    tailTimer = globalThis.setTimeout(function () {
      tailTimer = 0;
      endImeTailSuppress();
    }, IME_TAIL_WINDOW_MS + 60);
  }

  function isImeTailActive() {
    if (!tailSuppress) return false;
    if (Date.now() > tailSuppressUntil) {
      endImeTailSuppress();
      return false;
    }
    return true;
  }

  function scrubInput() {
    if (input && input.value !== "") input.value = "";
    typed = "";
    composing = false;
    updateMirror("");
  }

  function forceClearIme(word) {
    const wasFocused = !!(typeof document !== "undefined" && input && document.activeElement === input);
    // 1) 내부 버퍼 상태를 즉시 비움
    typed = "";
    composing = false;
    updateMirror("");
    // 2) OS IME 조합 세션을 끊는다: blur → value="" → 다음 틱에 비우고 (가능하면) 다시 포커스
    if (input) {
      try {
        input.blur();
      } catch (e) { /* noop */ }
      input.value = "";
      if (refocusTimer) globalThis.clearTimeout(refocusTimer);
      refocusTimer = globalThis.setTimeout(function () {
        refocusTimer = 0;
        if (!input) return;
        if (state !== "running" || isModalOpen()) return;
        input.value = "";
        if (!wasFocused) return;
        try {
          input.focus({ preventScroll: true });
        } catch (e) {
          try { input.focus(); } catch (e2) { /* noop */ }
        }
      }, 0);
    }
    // 3) 잔여 compositionend / input 억제 창 시작
    beginImeTailSuppress(word);
  }

  /**
   * Enter / Space 입력: 현재 친 텍스트가 떨어지는 단어와 정확히 일치(락온)할 때만 격파한다.
   * 일치하지 않으면 아무 일도 하지 않는다.
   * 보스 단어는 한 번 맞출 때마다 HP 1씩 깎인다 (최후의 한 방에서 대형 폭발).
   * @param {object} [keyEvent] keydown 이벤트(조합 중 여부 판단용)
   */
  function submit(keyEvent) {
    if (state !== "running") return false;
    if (!typed) return false;
    const lock = currentLockOn();
    if (!lock) return false;
    const word = lock.word;
    if (lock.kind === "good") {
      punishGood(lock);
    } else if (lock.kind === "boss" && lock.hp > 1) {
      hitBoss(lock);
    } else if (lock.kind === "special") {
      destroySpecial(lock);
    } else {
      destroyDrop(lock);
    }
    // 조합 여부와 관계없이 격파(타격) 직후에는 OS IME 꼬리를 강제로 끊고 억제한다.
    forceClearIme(word);
    return true;
  }

  /** 좋은(함정) 단어를 실수로 입력해 제출한 경우: 목숨 -1 · 실수 팝업 (Lv.4+) */
  function punishGood(drop) {
    const idx = drops.indexOf(drop);
    if (idx !== -1) drops.splice(idx, 1);
    if (!game) return;
    game.mistakes += 1;
    game.goodMistakes += 1;
    game.dropped += 0;
    game.combo = 0;
    feverRemainingMs = 0;
    game.lives -= 1;
    lastGoodMistake = { word: drop.word, lives: game.lives };
    const cx = drop.x + drop.w / 2;
    const cy = drop.y + drop.h / 2;
    pushPopup("앗! 좋은 말이었어요 — 치지 마세요!", cx, cy - 10, "goodBad", false);
    pushRing(cx, cy, colors.wrong, 220, 0.4, 4);
    if (sound.playMiss) sound.playMiss();
    shake(9, 300);
    setInputValue("");
    pushStats();
    if (game.lives <= 0) gameOver();
  }

  function missTyped(v) {
    if (!game) return;
    game.mistakes += 1;
    game.combo = 0;
    feverRemainingMs = 0;
    if (sound.playMiss) sound.playMiss();
    shake(5, 160);
    setInputValue("");
    pushStats();
  }

  /* ---------------- FEVER TIME ---------------- */

  function onKillFever() {
    if (!game) return false;
    const fc = feverCfg();
    if (game.combo >= fc.threshold) {
      if (feverRemainingMs <= 0) {
        feverRemainingMs = fc.durationMs;
        feverCount += 1;
        if (sound.playFever) sound.playFever();
      } else {
        feverRemainingMs = Math.min(fc.maxMs, feverRemainingMs + fc.extendMs);
      }
    }
    return feverRemainingMs > 0;
  }

  function scoreMult(tier, feverNow) {
    if (feverNow) return feverCfg().multiplier;
    return tier === 2 ? 3 : tier === 1 ? 2 : 1;
  }

  function comboScore() {
    const c = game.combo;
    return c >= 10 ? 2 : c >= 5 ? 1 : 0;
  }

  /* ---------------- 격파 처리 ---------------- */

  function destroyDrop(drop) {
    const idx = drops.indexOf(drop);
    if (idx === -1) return;
    drops.splice(idx, 1);
    if (drop.kind === "boss") {
      defeatBoss(drop);
      return;
    }
    if (drop.kind === "special") {
      destroySpecial(drop);
      return;
    }

    game.destroyed += 1;
    game.combo += 1;
    if (game.combo > game.maxCombo) game.maxCombo = game.combo;
    killsSinceBoss += 1;
    killsSinceSpecial += 1;
    if (killsSinceBoss >= stageBossCadence()) pendingBoss = true;

    const feverNow = onKillFever();
    const tier = comboScore();
    const mult = scoreMult(tier, feverNow);
    const gained = (100 + drop.word.length * 20) * mult;
    game.score += gained;
    game.jamo += countJamo(drop.word);
    game.stress = Math.max(0, game.stress - STRESS_PER_WORD);
    game.level = Math.min(MAX_LEVEL, 1 + Math.floor(game.destroyed / WORDS_PER_LEVEL));

    const cx = drop.x + drop.w / 2;
    const cy = drop.y + drop.h / 2;
    const baseCount = 26 + tier * 10;
    const count = feverNow ? baseCount * 2 : baseCount;
    spawnBurst(cx, cy, tier, count, { fever: feverNow, palette: feverNow ? FEVER_COLORS : null });
    lastBurst = { count: count, baseCount: baseCount, fever: !!feverNow, tier: tier };
    shake(4 + tier * 2.5 + (feverNow ? 1.5 : 0), 120 + tier * 70);
    shatterFlash();
    if (sound.playBurst) sound.playBurst(tier, !!feverNow);
    spawnQuip(drop.word, cx, cy, false);

    setInputValue("");
    pushStats();

    maybeClear();
  }

  /** 스트레스 0% 달성 시: 일반 단계는 클리어, 무한 모드는 계속 진행(0% 고정) */
  function maybeClear() {
    if (!game || game.stress > 0) return false;
    if (stage.endless) {
      game.stress = 0;
      pushStats();
      return false;
    }
    clearGame();
    return true;
  }

  /** 특수 아이템 단어 격파: 칼퇴(슬로우) · 연차(전체 소거) · 보너스(회복) */
  function destroySpecial(drop) {
    const idx = drops.indexOf(drop);
    if (idx !== -1) drops.splice(idx, 1);
    const def = drop.def || specialDefFor(drop.special) || {};
    const type = drop.special || def.type;
    game.destroyed += 1;
    game.combo += 1;
    if (game.combo > game.maxCombo) game.maxCombo = game.combo;
    killsSinceBoss += 1;
    if (killsSinceBoss >= stageBossCadence()) pendingBoss = true;

    const feverNow = onKillFever();
    const tier = comboScore();
    const mult = scoreMult(tier, feverNow);
    const gained = (200 + drop.word.length * 20) * mult;
    game.score += gained;
    game.jamo += countJamo(drop.word);
    game.level = Math.min(MAX_LEVEL, 1 + Math.floor(game.destroyed / WORDS_PER_LEVEL));
    lastItem = { type: type, word: drop.word };

    const cx = drop.x + drop.w / 2;
    const cy = drop.y + drop.h / 2;

    if (type === "slow") {
      slowRemainingMs = Math.max(slowRemainingMs, typeof def.durationMs === "number" ? def.durationMs : DEFAULT_SLOW_MS);
      activeSlowFactor = typeof def.speedFactor === "number" && def.speedFactor > 0 ? def.speedFactor : DEFAULT_SLOW_FACTOR;
      const sc = feverNow ? 68 : 34;
      spawnBurst(cx, cy, 2, sc, { palette: SLOW_COLORS, fever: feverNow });
      lastBurst = { count: sc, baseCount: 34, fever: !!feverNow, tier: 2 };
      pushRing(cx, cy, "#67e8f9", 380, 0.55, 4);
      shake(6, 220);
      if (sound.playSpecial) sound.playSpecial("slow");
      spawnQuip(drop.word, cx, cy, false);
    } else if (type === "nuke") {
      nukeAll(drop, def);
    } else if (type === "heal") {
      applyHeal(drop, def, cx, cy, feverNow);
    } else {
      const gc = feverNow ? 60 : 30;
      spawnBurst(cx, cy, 2, gc, { fever: feverNow });
      lastBurst = { count: gc, baseCount: 30, fever: !!feverNow, tier: 2 };
      if (sound.playBurst) sound.playBurst(2, !!feverNow);
      spawnQuip(drop.word, cx, cy, false);
    }

    setInputValue("");
    syncWrapFx();
    updateFxHud();
    pushStats();
    maybeClear();
  }

  /** 연차: 화면에 떠 있는 모든 스트레스 단어를 동시에 소거 (파편은 살짝 시차를 두고 터짐) */
  function nukeAll(drop, def) {
    const cx = drop.x + drop.w / 2;
    const cy = drop.y + drop.h / 2;
    const perWord = def && typeof def.stressPerWord === "number" ? def.stressPerWord : STRESS_PER_WORD;
    const victims = drops.filter(function (d) { return d.kind === "word"; });

    pushRing(cx, cy, "#fde047", 560, 0.62, 6);
    pushRing(cx, cy, "#fb923c", 360, 0.5, 4);
    spawnBurst(cx, cy, 2, 46, { palette: NUKE_COLORS, skipRing: true });
    shake(10, 300);
    shatterFlash();
    if (sound.playSpecial) sound.playSpecial("nuke");
    spawnQuip(drop.word, cx, cy, false);

    let index = 0;
    for (let i = 0; i < victims.length; i++) {
      const v = victims[i];
      const vi = drops.indexOf(v);
      if (vi === -1) continue;
      drops.splice(vi, 1);

      game.destroyed += 1;
      game.combo += 1;
      if (game.combo > game.maxCombo) game.maxCombo = game.combo;
      killsSinceBoss += 1;
      killsSinceSpecial += 1;
      if (killsSinceBoss >= stageBossCadence()) pendingBoss = true;

      const feverNow = onKillFever();
      const tier = comboScore();
      const mult = scoreMult(tier, feverNow);
      game.score += (100 + v.word.length * 20) * mult;
      game.jamo += countJamo(v.word);
      game.stress = Math.max(0, game.stress - perWord);

      const vx = v.x + v.w / 2;
      const vy = v.y + v.h / 2;
      const baseCount = 26 + tier * 10;
      const count = feverNow ? baseCount * 2 : baseCount;
      scheduleBurst(clockMs + 70 * (index + 1), vx, vy, feverNow ? 2 : tier, count, {
        fever: feverNow,
        palette: feverNow ? FEVER_COLORS : null,
        skipRing: false
      });
      index += 1;
    }
    game.level = Math.min(MAX_LEVEL, 1 + Math.floor(game.destroyed / WORDS_PER_LEVEL));
    lastNuke = { count: victims.length, stressPerWord: perWord };
    lastBurst = { count: 46, baseCount: 46, fever: false, tier: 2, nuked: victims.length };
  }

  /** 보너스: 목숨 +1 (최대 3) · 스트레스 -15%p · 따뜻한 에메랄드 반짝임 */
  function applyHeal(drop, def, cx, cy, feverNow) {
    const heal = def && typeof def.heal === "number" ? def.heal : 1;
    const dropPct = def && typeof def.stressDrop === "number" ? def.stressDrop : 15;
    game.lives = Math.min(LIVES_MAX, game.lives + heal);
    game.stress = Math.max(0, game.stress - dropPct);
    const hc = feverNow ? 72 : 36;
    spawnBurst(cx, cy, 2, hc, { palette: HEAL_COLORS, fever: !!feverNow });
    lastBurst = { count: hc, baseCount: 36, fever: !!feverNow, tier: 2 };
    pushRing(cx, cy, "#34d399", 340, 0.6, 4);
    shake(4, 160);
    if (sound.playSpecial) sound.playSpecial("heal");
    spawnQuip(drop.word, cx, cy, false);
    lastHeal = { heal: heal, stressDrop: dropPct };
  }

  /** 보스 타격 1 (HP 남음): 작은 파편 + 묵직한 흔들림 + 균열음 */
  function hitBoss(drop) {
    drop.hp = Math.max(0, drop.hp - 1);
    const cx = drop.x + drop.w / 2;
    const cy = drop.y + drop.h / 2;
    const feverNow = feverRemainingMs > 0;
    spawnBurst(cx, cy, feverNow ? 2 : 1, 16, { palette: feverNow ? FEVER_COLORS : BOSS_COLORS, fever: feverNow });
    shake(7, 170);
    if (sound.playBossHit) sound.playBossHit();
    game.score += 50 * (feverNow ? feverCfg().multiplier : 1);
    bossHits += 1;
    lastBossHit = { word: drop.word, hp: drop.hp, maxHp: drop.maxHp };
    setInputValue("");
    pushStats();
  }

  /** 보스 최후의 한 방: 대형 폭발 · 이중 충격파 · 스트레스 -12%p · 보너스 점수 · 승리 화음 */
  function defeatBoss(drop) {
    const cx = drop.x + drop.w / 2;
    const cy = drop.y + drop.h / 2;
    game.destroyed += 1;
    game.combo += 1;
    if (game.combo > game.maxCombo) game.maxCombo = game.combo;
    killsSinceBoss = 0;
    killsSinceSpecial += 1;

    const feverNow = onKillFever();
    const tier = comboScore();
    const mult = scoreMult(tier, feverNow);
    const bonus = (BOSS_SCORE_BONUS + drop.word.length * 40) * mult;
    game.score += bonus;
    game.jamo += countJamo(drop.word);
    game.stress = Math.max(0, game.stress - BOSS_STRESS_DROP);
    game.level = Math.min(MAX_LEVEL, 1 + Math.floor(game.destroyed / WORDS_PER_LEVEL));

    const baseCount = 72;
    const count = feverNow ? baseCount * 2 : baseCount;
    const palette = feverNow ? FEVER_COLORS : BOSS_COLORS;
    spawnBurst(cx, cy, 2, count, { palette: palette, fever: feverNow, skipRing: true });
    spawnBurst(cx, cy, 2, Math.round(count / 2), { palette: palette, fever: feverNow, skipRing: true });
    pushRing(cx, cy, "#fde047", 640, 0.7, 7);
    pushRing(cx, cy, "#f87171", 440, 0.6, 5);
    shake(12, 340);
    shatterFlash();
    if (sound.playBossDown) sound.playBossDown();
    spawnQuip(drop.word, cx, cy, true);

    bossDefeats += 1;
    lastBurst = { count: count, baseCount: baseCount, fever: !!feverNow, tier: 2, boss: true };
    lastBossDown = { word: drop.word, stressDrop: BOSS_STRESS_DROP, bonus: bonus };

    setInputValue("");
    pushStats();
    maybeClear();
  }

  function clearGame() {
    state = "cleared";
    game.endTime = Date.now();
    if (sound.playClear) sound.playClear();
    // 골드 축포
    for (let i = 0; i < 5; i++) {
      const cx = width * (0.15 + Math.random() * 0.7);
      const cy = height * (0.25 + Math.random() * 0.3);
      spawnBurst(cx, cy, 2, 26);
    }
    if (wrap) {
      wrap.classList.remove("cleared");
      void wrap.offsetWidth;
      wrap.classList.add("cleared");
    }
    pushStats();
    showOverlay("cleared", result());
    onEnd(result());
  }

  function gameOver() {
    state = "over";
    game.endTime = Date.now();
    pushStats();
    showOverlay("over", result());
    onEnd(result());
  }

  /* ---------------- 이벤트 ---------------- */

  function onInputEvent(e) {
    if (state !== "running") return;
    if (isImeTailActive()) {
      // 직전 격파의 잔여 입력: 브라우저가 입력창에 다시 넣은 글자를 지우고 버린다
      scrubInput();
      return;
    }
    const v = input.value;
    const comp = !!(e && e.isComposing) || composing;
    if (comp) {
      // 조합 중: 표시만 갱신 (격파는 Enter/Space 를 눌러야 일어난다)
      typed = v;
      updateMirror(v);
      return;
    }
    evaluate(v, false);
  }

  function onCompositionStart() {
    if (state !== "running") return;
    // 새 조합 시작은 새 입력: 이전 격파의 잔여 억제를 해제한다
    if (isImeTailActive()) endImeTailSuppress();
    composing = true;
  }

  function onCompositionEnd() {
    if (state !== "running") return;
    if (isImeTailActive()) {
      // 직전 격파의 잔여 조합 종료('물' 등): 입력창을 비우고 무시한다
      scrubInput();
      return;
    }
    composing = false;
    evaluate(input.value, false);
  }

  function onKeyDown(e) {
    if (state !== "running") return;
    const isEnter = e.code === "Enter" || e.code === "NumpadEnter" || e.key === "Enter";
    const isSpace = e.code === "Space" || e.key === " ";
    if (isEnter || isSpace) {
      // Space 는 기본 동작(공백 삽입/스크롤)과 Enter 줄바꿈을 막는다
      e.preventDefault();
      e.__jptAdvanceHandled = true;
      if (isImeTailActive()) {
        // 잔여 IME 꼬리가 남은 동안의 Enter/Space 는 무시하고 입력창만 비운다
        scrubInput();
        return;
      }
      if (e.repeat) return;
      submit(e);
      return;
    }
    // 다른 키 입력 = 새 타이핑 시작 → 잔여 억제 해제
    if (isImeTailActive()) endImeTailSuppress();
  }

  if (input) {
    input.addEventListener("compositionstart", onCompositionStart);
    input.addEventListener("compositionend", onCompositionEnd);
    input.addEventListener("input", onInputEvent);
    input.addEventListener("keydown", onKeyDown);
  }

  if (typeof globalThis.ResizeObserver === "function" && canvas) {
    try {
      resizeObserver = new globalThis.ResizeObserver(function () {
        if (state !== "idle") resize();
      });
      resizeObserver.observe(canvas);
    } catch (e) {
      resizeObserver = null;
    }
  }

  /* ---------------- 업데이트 ---------------- */

  function update(dt) {
    clockMs += dt;

    // 예약된 지연 파편(연차 연쇄 폭발)은 상태와 무관하게 터뜨린다
    for (let i = pendingBursts.length - 1; i >= 0; i--) {
      const b = pendingBursts[i];
      if (clockMs >= b.at) {
        pendingBursts.splice(i, 1);
        spawnBurst(b.x, b.y, b.tier, b.count, b.opts);
      }
    }

    if (state === "running" && game) {
      // FEVER · 슬로우 타이머
      if (feverRemainingMs > 0) {
        feverRemainingMs = Math.max(0, feverRemainingMs - dt);
        if (feverRemainingMs === 0) syncWrapFx();
      }
      if (slowRemainingMs > 0) {
        slowRemainingMs = Math.max(0, slowRemainingMs - dt);
        if (slowRemainingMs === 0) syncWrapFx();
      }

      spawnTimer += dt;
      const interval = stageSpawnInterval(game.level);
      if (spawnTimer >= interval && drops.length < MAX_DROPS) {
        spawnTimer = 0;
        spawnNext();
      }

      const floor = height - FLOOR_INSET;
      const dangerDepth = Math.max(DANGER_MIN_PX, floor * DANGER_ZONE_FRAC);
      const dangerLine = floor - dangerDepth;
      const slowOn = slowRemainingMs > 0;
      const speedScale = slowOn ? activeSlowFactor : 1;
      const fakeTriggerY = floor * FAKE_TRIGGER_FRAC;
      const reduced = prefersReducedMotion();
      const missed = [];
      for (let i = 0; i < drops.length; i++) {
        const d = drops[i];
        // Lv.4+ 페이크 가속: 느리게 내려오다 일정 높이에서 훅 빨라진다
        if (d.fake && !d.fakeDone && d.y >= fakeTriggerY) {
          d.fakeDone = true;
          d.vy = (d.baseVy || d.vy) * FAKE_FAST_MUL;
          lastFakeTrigger = { word: d.word, y: d.y };
        }
        // Lv.2+ 좌우 흔들림(지그재그) — 움직임 최소화 설정이면 멈춤
        if (d.sway > 0 && !reduced) {
          const t = (clockMs + d.swayPhase * 1000) / 1000;
          d.x = clamp(d.baseX + Math.sin(t * d.swayFreq * Math.PI) * d.sway, 6, Math.max(6, width - d.w - 6));
        }
        d.y += d.vy * speedScale * (dt / 1000);
        d.danger = d.y + d.h >= dangerLine;
        if (d.y + d.h >= floor) missed.push(d);
      }
      if (missed.length) {
        let penalty = false;
        let goodPassedNow = false;
        for (let i = 0; i < missed.length; i++) {
          const d = missed[i];
          const idx = drops.indexOf(d);
          if (idx !== -1) drops.splice(idx, 1);
          if (d.kind === "special") {
            // 특수 아이템은 놓쳐도 벌점 없음 — 살짝 사라질 뿐
            pushRing(d.x + d.w / 2, floor - 8, "#94a3b8", 140, 0.32, 2);
            continue;
          }
          if (d.kind === "good") {
            // 좋은(함정) 단어를 치지 않고 바닥으로 보내면 보너스 점수 + “잘 넘겼어요!” 팝업
            const bonus = stageGoodBonus();
            game.score += bonus;
            game.goodPassed += 1;
            goodPassedNow = true;
            lastGoodSent = { word: d.word, bonus: bonus };
            const gx = d.x + d.w / 2;
            spawnBurst(gx, floor - 10, 2, 16, { palette: HEAL_COLORS, skipRing: true });
            pushRing(gx, floor - 10, GOOD_COLORS.stroke, 200, 0.42, 3);
            pushPopup("잘 넘겼어요! +" + bonus, gx, floor - 34, "good", false);
            if (sound.playSpecial) sound.playSpecial("heal");
            continue;
          }
          penalty = true;
          game.dropped += 1;
          game.combo = 0;
          feverRemainingMs = 0;
          game.lives -= 1;
          if (d.kind === "boss") {
            game.stress = Math.min(MAX_STRESS, game.stress + BOSS_PENALTY_DROP);
            spawnBurst(d.x + d.w / 2, floor - 8, 0, 22, { palette: BOSS_COLORS });
            shake(10, 280);
          } else {
            game.stress = Math.min(MAX_STRESS, game.stress + STRESS_PENALTY_DROP);
            spawnBurst(d.x + d.w / 2, floor - 8, 0, 10);
            shake(6, 200);
          }
        }
        if (penalty) {
          if (sound.playMiss) sound.playMiss();
          setInputValue("");
          pushStats();
          if (game.lives <= 0) {
            gameOver();
          }
        } else if (goodPassedNow) {
          setInputValue("");
          pushStats();
        } else {
          syncWrapFx();
        }
      }
    }

    // 파티클은 항상 갱신
    for (let i = particles.length - 1; i >= 0; i--) {
      const p = particles[i];
      p.life -= dt / 1000;
      if (p.life <= 0) {
        particles.splice(i, 1);
        continue;
      }
      p.vy += 420 * (dt / 1000);
      p.x += p.vx * (dt / 1000);
      p.y += p.vy * (dt / 1000);
      p.vx *= 0.992;
      p.rot += p.vr * (dt / 1000);
    }
    for (let i = rings.length - 1; i >= 0; i--) {
      const r = rings[i];
      r.life -= dt / 1000;
      if (r.life <= 0) {
        rings.splice(i, 1);
        continue;
      }
      r.r += r.vr * (dt / 1000);
    }
    // 속마음 팝업: 위로 떠오르며 서서히 사라진다
    for (let i = popups.length - 1; i >= 0; i--) {
      const p = popups[i];
      p.life -= dt / 1000;
      p.y -= 26 * (dt / 1000);
      if (p.life <= 0) popups.splice(i, 1);
    }

    if (state === "running") {
      updateFxHud();
      if (performance.now() - lastStatsAt > 300) {
        lastStatsAt = performance.now();
        pushStats();
      }
    }
  }

  /* ---------------- 그리기 ---------------- */

  function drawDangerTag(cx, y) {
    const text = "DANGER";
    ctx.save();
    ctx.font = "900 10px " + FONT_STACK;
    const w = Math.ceil(ctx.measureText(text).width) + 14;
    const h = 15;
    roundRectPath(ctx, cx - w / 2, y - h / 2, w, h, 7);
    ctx.fillStyle = "rgba(220,38,38,0.94)";
    ctx.fill();
    ctx.fillStyle = "#fff7ed";
    ctx.fillText(text, cx, y + 0.5);
    ctx.restore();
  }

  function drawSpecialDrop(d, isLocked, isPrefix, danger, now, cx, cy) {
    const pulse = 0.5 + 0.5 * Math.sin(now / 150);
    const col = SPECIAL_COLORS[d.special] || SPECIAL_COLORS.slow;
    if (isLocked) {
      const lp = 0.5 + 0.5 * Math.sin(now / 110);
      ctx.shadowColor = colors.gold;
      ctx.shadowBlur = 20 + lp * 12;
      ctx.strokeStyle = colors.gold;
      ctx.lineWidth = 2.5;
      roundRectPath(ctx, d.x - 5, d.y - 5, d.w + 10, d.h + 10, 24);
      ctx.stroke();
    }
    ctx.shadowColor = isLocked ? colors.gold : col.glow;
    ctx.shadowBlur = 16 + pulse * 12;
    roundRectPath(ctx, d.x, d.y, d.w, d.h, 21);
    ctx.fillStyle = col.fill;
    ctx.fill();
    ctx.shadowBlur = 0;
    ctx.lineWidth = isLocked ? 3 : 2.4;
    ctx.strokeStyle = isLocked ? colors.gold : col.stroke;
    ctx.stroke();
    // 반짝이는 아이콘 태그 + 단어
    ctx.globalAlpha = 0.55 + 0.35 * pulse;
    ctx.fillStyle = col.text;
    ctx.fillText(d.icon || "★", d.x + 18, cy + 1);
    ctx.globalAlpha = 1;
    ctx.fillStyle = isLocked ? "#141821" : col.text;
    ctx.fillText(d.word, cx + 10, cy + 1);
    if (isLocked) {
      ctx.font = "800 11px " + FONT_STACK;
      ctx.fillStyle = colors.gold;
      ctx.fillText("Enter / Space!", cx, d.y - 9);
    }
    if (danger) {
      drawDangerTag(cx, d.y - (isLocked ? 25 : 11));
    }
  }

  function drawBossDrop(d, isLocked, isPrefix, danger, now, cx, cy) {
    const pulse = 0.5 + 0.5 * Math.sin(now / 170);
    // 묵직한 아우라 (테두리 바깥 붉은 글로우)
    ctx.save();
    ctx.shadowColor = "rgba(239,68,68,0.9)";
    ctx.shadowBlur = 20 + pulse * 14;
    roundRectPath(ctx, d.x - 4, d.y - 4, d.w + 8, d.h + 8, 20);
    ctx.strokeStyle = "rgba(248,113,113,0.45)";
    ctx.lineWidth = 4;
    ctx.stroke();
    ctx.restore();

    if (isLocked) {
      const lp = 0.5 + 0.5 * Math.sin(now / 110);
      ctx.save();
      ctx.shadowColor = colors.gold;
      ctx.shadowBlur = 20 + lp * 12;
      ctx.strokeStyle = colors.gold;
      ctx.lineWidth = 2.5;
      roundRectPath(ctx, d.x - 7, d.y - 7, d.w + 14, d.h + 14, 24);
      ctx.stroke();
      ctx.restore();
    }

    ctx.save();
    ctx.font = "900 26px " + FONT_STACK;
    ctx.shadowColor = colors.wrong;
    ctx.shadowBlur = 16 + pulse * 10;
    roundRectPath(ctx, d.x, d.y, d.w, d.h, 17);
    ctx.fillStyle = isLocked ? colors.accent : "#4c1013";
    ctx.fill();
    ctx.shadowBlur = 0;
    ctx.lineWidth = isLocked ? 3 : 2.5;
    ctx.strokeStyle = isLocked ? colors.gold : colors.wrong;
    ctx.stroke();
    ctx.fillStyle = isLocked ? "#141821" : "#fff1f2";
    ctx.fillText(d.word, cx, cy + 1);
    ctx.restore();

    // HP 바 + HP 핍 — 단어 바로 위
    const barW = Math.max(40, d.w - 20);
    const barX = cx - barW / 2;
    const barY = d.y - 15;
    ctx.save();
    roundRectPath(ctx, barX, barY, barW, 6, 3);
    ctx.fillStyle = "rgba(15,23,42,0.75)";
    ctx.fill();
    const hpRatio = Math.max(0, d.hp) / Math.max(1, d.maxHp);
    if (hpRatio > 0) {
      roundRectPath(ctx, barX, barY, Math.max(4, barW * hpRatio), 6, 3);
      ctx.fillStyle = hpRatio > 0.5 ? "#fbbf24" : "#f87171";
      ctx.fill();
    }
    const pipW = 10;
    const gap = 4;
    const pipsW = d.maxHp * pipW + (d.maxHp - 1) * gap;
    let px = cx - pipsW / 2;
    for (let i = 0; i < d.maxHp; i++) {
      ctx.fillStyle = i < d.hp ? "#fde047" : "rgba(148,163,184,0.45)";
      ctx.fillRect(px, barY - 10, pipW, 6);
      px += pipW + gap;
    }
    ctx.restore();

    if (isLocked) {
      ctx.save();
      ctx.font = "800 11px " + FONT_STACK;
      ctx.fillStyle = colors.gold;
      ctx.fillText("Enter / Space!", cx, d.y - 38);
      ctx.restore();
    }
    if (danger) {
      drawDangerTag(cx, d.y - (isLocked ? 50 : 38));
    }
  }

  /* ---------------- 가려짐(안개·점멸·뒷글자) 판정 ---------------- */

  function revealLineY() {
    return (height - FLOOR_INSET) * REVEAL_FRAC;
  }

  /** 락온·입력 중이거나 바닥선 72% 아래(가까운 구간)면 자동으로 선명해진다 */
  function isDropRevealed(d, activeTyping) {
    if (!d.hide) return true;
    if (activeTyping) return true;
    return (d.y + d.h) >= revealLineY();
  }

  /** 가려진 일반 단어의 표시 알파 (1 = 완전 선명) */
  function hideAlphaFor(d, activeTyping, now) {
    if (!d.hide || activeTyping) return 1;
    const floor = height - FLOOR_INSET;
    const revealLine = floor * REVEAL_FRAC;
    if (d.y + d.h >= revealLine) return 1;
    const fadeFrom = floor * HIDE_FADE_START;
    const t = clamp(((d.y + d.h) - fadeFrom) / Math.max(1, revealLine - fadeFrom), 0, 1);
    if (d.hide === "fog") return 0.45 + 0.55 * t;
    if (d.hide === "blink") {
      if (prefersReducedMotion()) return 0.6 + 0.4 * t;
      const blink = 0.5 + 0.5 * Math.sin(now / 95 + d.id * 1.3);
      return (0.3 + 0.7 * blink) * (0.75 + 0.25 * t);
    }
    return 1; // tail: 알파는 그대로, 마지막 글자만 ◼ 로 가림
  }

  function maskTail(word) {
    if (!word || word.length < 2) return "◼";
    return word.slice(0, -1) + "◼";
  }

  /** 좋은(함정) 단어: 차분한 초록 보호 테두리 + 🌿 배지 (특수 아이템의 골드·네온 ★ 와 분리) */
  function drawGoodDrop(d, isLocked, danger, now, cx, cy) {
    const pulse = 0.5 + 0.5 * Math.sin(now / 160);
    ctx.save();
    if (isLocked) {
      const lp = 0.5 + 0.5 * Math.sin(now / 110);
      ctx.shadowColor = colors.wrong;
      ctx.shadowBlur = 18 + lp * 12;
      ctx.strokeStyle = colors.wrong;
      ctx.lineWidth = 2.5;
      roundRectPath(ctx, d.x - 5, d.y - 5, d.w + 10, d.h + 10, 24);
      ctx.stroke();
      ctx.shadowBlur = 0;
    }
    ctx.shadowColor = GOOD_COLORS.glow;
    ctx.shadowBlur = 10 + pulse * 8;
    roundRectPath(ctx, d.x, d.y, d.w, d.h, 21);
    ctx.fillStyle = GOOD_COLORS.fill;
    ctx.fill();
    ctx.shadowBlur = 0;
    ctx.lineWidth = isLocked ? 3 : 2;
    ctx.strokeStyle = isLocked ? colors.wrong : GOOD_COLORS.stroke;
    ctx.stroke();
    ctx.fillStyle = GOOD_COLORS.text;
    ctx.fillText(d.icon || GOOD_COLORS.badge, d.x + 18, cy + 1);
    ctx.fillText(d.word, cx + 12, cy + 1);
    ctx.font = "800 11px " + FONT_STACK;
    ctx.fillStyle = isLocked ? colors.wrong : GOOD_COLORS.cap;
    ctx.fillText(isLocked ? "치지 마세요! 그냥 보내기" : "🌿 치지 말고 보내기", cx, d.y - 9);
    if (danger) drawDangerTag(cx, d.y - 25);
    ctx.restore();
  }

  function drawDrops() {
    const baseFont = "800 19px " + FONT_STACK;
    const specialFont = "800 20px " + FONT_STACK;
    const locked = currentLockOn();
    const now = performance.now();
    lastDangerTags = 0;

    for (let i = 0; i < drops.length; i++) {
      const d = drops[i];
      const isLocked = d === locked;
      const isPrefix = !isLocked && typed && d.word.indexOf(typed) === 0;
      const danger = !!d.danger;
      const isBoss = d.kind === "boss";
      const isSpecial = d.kind === "special";
      const isGood = d.kind === "good";
      if (danger) lastDangerTags += 1;

      ctx.save();
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.font = isBoss ? "900 26px " + FONT_STACK : isSpecial ? specialFont : baseFont;

      // 위험 구역: 단어가 좌우로 바르르 떨린다 (움직임 최소화 설정이면 흔들지 않고 DANGER 태그만)
      if (danger && !prefersReducedMotion()) {
        ctx.translate(Math.sin(now / 32 + d.id * 1.7) * (isBoss ? 3.2 : 2.2), 0);
      }

      const cx = d.x + d.w / 2;
      const cy = d.y + d.h / 2;

      if (isBoss) {
        drawBossDrop(d, isLocked, isPrefix, danger, now, cx, cy);
        ctx.restore();
        continue;
      }
      if (isSpecial) {
        drawSpecialDrop(d, isLocked, isPrefix, danger, now, cx, cy);
        ctx.restore();
        continue;
      }
      if (isGood) {
        drawGoodDrop(d, isLocked, danger, now, cx, cy);
        ctx.restore();
        continue;
      }

      if (isLocked) {
        // 락온: 앰버/골드 타깃 글로우 + 바깥 조준선 + "Enter / Space!" 캡션 (가려짐은 자동으로 걷힘)
        const pulse = 0.5 + 0.5 * Math.sin(now / 110);
        ctx.shadowColor = colors.gold;
        ctx.shadowBlur = 18 + pulse * 12;
        ctx.strokeStyle = colors.gold;
        ctx.lineWidth = 2.5;
        roundRectPath(ctx, d.x - 5, d.y - 5, d.w + 10, d.h + 10, 23);
        ctx.stroke();
        roundRectPath(ctx, d.x, d.y, d.w, d.h, 19);
        ctx.fillStyle = colors.accent;
        ctx.fill();
        ctx.shadowBlur = 0;
        ctx.lineWidth = 3;
        ctx.strokeStyle = colors.gold;
        ctx.stroke();
        ctx.fillStyle = "#141821";
        ctx.fillText(d.word, cx, cy + 1);
        ctx.font = "800 11px " + FONT_STACK;
        ctx.fillStyle = colors.gold;
        ctx.fillText("Enter / Space!", cx, d.y - 9);
        if (danger) drawDangerTag(cx, d.y - 25);
        ctx.restore();
        continue;
      }

      const activeTyping = !!isPrefix;
      const hideAlpha = hideAlphaFor(d, activeTyping, now);
      const masked = !!d.hide && d.hide === "tail" && !isDropRevealed(d, activeTyping);
      const shownWord = masked ? maskTail(d.word) : d.word;

      ctx.globalAlpha = hideAlpha;
      if (isPrefix) {
        ctx.shadowColor = colors.composing;
        ctx.shadowBlur = 10;
      }
      roundRectPath(ctx, d.x, d.y, d.w, d.h, 19);
      ctx.fillStyle = isPrefix ? (colors.composingBg || colors.surface2) : colors.surface2;
      ctx.fill();
      ctx.shadowBlur = 0;
      ctx.lineWidth = 1.5;
      if (isPrefix) ctx.strokeStyle = colors.composing;
      else if (attemptRevealHint(d)) ctx.strokeStyle = colors.ok;
      else if (danger) ctx.strokeStyle = colors.wrong;
      else if (slowRemainingMs > 0) ctx.strokeStyle = "#67e8f9";
      else ctx.strokeStyle = colors.border;
      ctx.stroke();

      ctx.fillStyle = danger ? colors.wrong : colors.fg;
      ctx.fillText(shownWord, cx, cy + 1);

      // 안개형: 반투명 안개가 흘러다닌다 (락온/하단 근접 시 걷힘). 점멸형은 알파가 깜빡인다.
      if (d.hide === "fog" && hideAlpha < 1) {
        ctx.save();
        const drift = prefersReducedMotion() ? 0 : Math.sin(now / 420 + d.id) * 9;
        ctx.globalAlpha = 0.34 * (1 - clamp((hideAlpha - 0.45) / 0.55, 0, 1)) + 0.06;
        ctx.fillStyle = "#cbd5e1";
        roundRectPath(ctx, d.x + 4 + drift, d.y + 5, Math.max(10, d.w - 8), d.h - 10, 14);
        ctx.fill();
        ctx.restore();
      }
      if (masked) {
        // 뒷글자 가림: 가려진 마지막 글자 자리에 작은 자물쇠 느낌의 점 표시
        ctx.save();
        ctx.globalAlpha = 0.9;
        ctx.fillStyle = colors.muted;
        ctx.font = "800 10px " + FONT_STACK;
        ctx.fillText("뒷글자 가림", cx, d.y - 8);
        ctx.restore();
      }
      if (danger) drawDangerTag(cx, d.y - (masked ? 22 : 11));
      ctx.restore();
    }
  }

  /** 가려진 단어가 하단 근접 구간(72% 아래)에 들어와 자동으로 선명해졌는지 */
  function attemptRevealHint(d) {
    return !!d.hide && (d.y + d.h) >= revealLineY() && (d.y + d.h) < (height - FLOOR_INSET) - 1;
  }

  function drawFloor() {
    const y = height - FLOOR_INSET;
    ctx.save();
    ctx.strokeStyle = colors.wrong;
    ctx.globalAlpha = 0.55;
    ctx.lineWidth = 4;
    ctx.setLineDash([14, 8]);
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(width, y);
    ctx.stroke();
    ctx.restore();
  }

  function drawParticles() {
    for (let i = 0; i < particles.length; i++) {
      const p = particles[i];
      const alpha = clamp(p.life / p.maxLife, 0, 1);
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.fillStyle = p.color;
      ctx.translate(p.x, p.y);
      ctx.rotate(p.rot);
      if (p.square) {
        ctx.fillRect(-p.size / 2, -p.size / 2, p.size, p.size * 1.4);
      } else {
        ctx.beginPath();
        ctx.arc(0, 0, p.size / 1.4, 0, Math.PI * 2);
        ctx.fill();
      }
      if (p.spark) {
        ctx.globalAlpha = alpha * 0.7;
        ctx.fillStyle = "#fff7ed";
        ctx.beginPath();
        ctx.arc(0, 0, p.size / 3.2, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }
  }

  function drawRings() {
    for (let i = 0; i < rings.length; i++) {
      const r = rings[i];
      ctx.save();
      ctx.globalAlpha = clamp(r.life / r.maxLife, 0, 1) * 0.8;
      ctx.strokeStyle = r.color;
      ctx.lineWidth = r.lineWidth;
      ctx.beginPath();
      ctx.arc(r.x, r.y, r.r, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }
  }

  function drawPopups() {
    for (let i = 0; i < popups.length; i++) {
      const p = popups[i];
      const lifeRatio = clamp(p.life / p.maxLife, 0, 1);
      const age = p.maxLife - p.life;
      const pop = age < 0.14 ? 0.82 + 0.18 * (age / 0.14) : 1;
      const big = !!p.big;
      ctx.save();
      // Lv.5+ 속마음 팝업은 반투명하게 화면 일부를 더 길게 가린다
      ctx.globalAlpha = (big ? 0.62 : 1) * Math.min(1, lifeRatio * 2.2);
      ctx.font = (big ? "800 15px " : "800 13px ") + FONT_STACK;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      const tw = Math.ceil(ctx.measureText(p.text).width);
      const bw = (tw + (big ? 30 : 22)) * pop;
      const bh = (big ? 32 : 24) * pop;
      const bx = clamp(p.x - bw / 2, 4, Math.max(4, width - bw - 4));
      const by = p.y - bh / 2;
      roundRectPath(ctx, bx, by, bw, bh, (big ? 15 : 12) * pop);
      let bg = "rgba(17,24,39,0.88)";
      let border = "rgba(253,224,71,0.65)";
      let fg = "#fff7ed";
      if (p.kind === "boss") { bg = "rgba(69,26,3,0.92)"; border = "#fbbf24"; }
      else if (p.kind === "good") { bg = "rgba(6,78,59,0.92)"; border = "#34d399"; fg = "#d1fae5"; }
      else if (p.kind === "goodBad") { bg = "rgba(76,16,19,0.94)"; border = "#f87171"; fg = "#fff1f2"; }
      if (big) bg = bg.replace(/0\.9\d\)$/, "0.55)");
      ctx.fillStyle = bg;
      ctx.fill();
      ctx.lineWidth = 1.5;
      ctx.strokeStyle = border;
      ctx.stroke();
      ctx.fillStyle = fg;
      ctx.fillText(p.text, bx + bw / 2, by + bh / 2 + 1);
      ctx.restore();
    }
  }

  /** FEVER: 캔버스 배경에 따뜻한 앰버/골드 라디얼 글로우가 번진다 */
  function drawFeverGlow(ts) {
    if (feverRemainingMs <= 0) return;
    const pulse = 0.5 + 0.5 * Math.sin(ts / 140);
    const cx = width / 2;
    const cy = height * 0.42;
    const maxR = Math.max(width, height) * 0.72;
    ctx.save();
    for (let i = 4; i >= 1; i--) {
      ctx.globalAlpha = 0.05 + pulse * 0.04;
      ctx.fillStyle = i % 2 ? "#f59e0b" : "#fde047";
      ctx.beginPath();
      ctx.arc(cx, cy, maxR * (i / 4), 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  /** 칼퇴 슬로우: 캔버스 전체에 차가운 청록 틴트 */
  function drawSlowTint() {
    if (slowRemainingMs <= 0) return;
    ctx.save();
    ctx.fillStyle = "rgba(56,189,248,0.09)";
    ctx.fillRect(0, 0, width, height);
    ctx.strokeStyle = "rgba(103,232,249,0.55)";
    ctx.lineWidth = 3;
    roundRectPath(ctx, 2, 2, width - 4, height - 4, 12);
    ctx.stroke();
    ctx.restore();
  }

  /** 목숨 1개: 캔버스 가장자리가 붉은 심장박동처럼 맥동 */
  function drawHeartbeatVignette(ts) {
    if (state !== "running" || !game || game.lives !== 1) return;
    const beat = prefersReducedMotion() ? 0.6 : 0.5 + 0.5 * Math.sin(ts / 210);
    const a = 0.08 + 0.16 * beat * beat;
    ctx.save();
    ctx.fillStyle = "rgba(220,38,38," + a.toFixed(3) + ")";
    const edge = 16;
    ctx.fillRect(0, 0, width, edge);
    ctx.fillRect(0, height - edge, width, edge);
    ctx.fillRect(0, edge, edge, height - edge * 2);
    ctx.fillRect(width - edge, edge, edge, height - edge * 2);
    ctx.restore();
  }

  function draw(ts) {
    ctx.save();
    ctx.clearRect(0, 0, width, height);
    if (state !== "idle") {
      let ox = 0;
      let oy = 0;
      if (ts < shakeUntil) {
        const k = shakeMag * ((shakeUntil - ts) / 220);
        ox = (Math.random() * 2 - 1) * k;
        oy = (Math.random() * 2 - 1) * k;
      }
      ctx.translate(ox, oy);
      if (state === "running") drawFeverGlow(ts);
      drawFloor();
      drawDrops();
      drawRings();
      drawParticles();
      drawPopups();
      drawSlowTint();
      drawHeartbeatVignette(ts);
    }
    ctx.restore();
  }

  /* ---------------- 루프 ---------------- */

  function loop(ts) {
    if (state === "idle") return;
    if (!lastTs) lastTs = ts;
    let dt = ts - lastTs;
    lastTs = ts;
    if (dt < 0) dt = 0;
    if (dt > 100) dt = 100;
    if (typeof document !== "undefined" && document.hidden) dt = 0;
    update(dt);
    draw(ts);
    // 클리어/종료 뒤에는 파티클·팝업·예약 파편이 모두 사라지면 루프를 멈춘다
    if (state !== "running" && particles.length === 0 && rings.length === 0 && popups.length === 0 && pendingBursts.length === 0) {
      rafId = 0;
      return;
    }
    rafId = globalThis.requestAnimationFrame(loop);
  }

  function start(stageId) {
    if (stageId) stage = getMentalStage(stageId);
    resize();
    initRun();
    state = "running";
    lastTs = 0;
    lastStatsAt = 0;
    showOverlay(null);
    if (wrap) wrap.classList.remove("cleared", "shaking", "fever", "slow-mo", "low-life");
    if (input) {
      try {
        input.focus({ preventScroll: true });
      } catch (e) {
        /* noop */
      }
    }
    pushStats();
    if (rafId) globalThis.cancelAnimationFrame(rafId);
    rafId = globalThis.requestAnimationFrame(loop);
  }

  function stop() {
    state = "idle";
    if (rafId) globalThis.cancelAnimationFrame(rafId);
    rafId = 0;
    drops = [];
    particles = [];
    rings = [];
    popups = [];
    pendingBursts = [];
    typed = "";
    composing = false;
    slowRemainingMs = 0;
    feverRemainingMs = 0;
    endImeTailSuppress();
    if (refocusTimer) {
      globalThis.clearTimeout(refocusTimer);
      refocusTimer = 0;
    }
    if (input) input.value = "";
    if (wrap && wrap.classList) wrap.classList.remove("fever", "slow-mo", "low-life", "cleared", "shaking", "shatter");
    updateMirror("");
    syncWrapFx();
    updateFxHud();
    draw(0);
  }

  /** 가상 키보드 클릭 입력: 완성된 텍스트와 "끝 음절 조합 중" 여부를 받는다 */
  function setVirtualText(text, isComposing) {
    if (state !== "running") return;
    // 가상 키보드 입력은 새 타이핑 → 잔여 꼬리 억제 해제
    if (isImeTailActive()) endImeTailSuppress();
    if (input) input.value = text;
    evaluate(text, !!isComposing);
  }

  function refreshTheme() {
    colors = readColors();
  }

  /** 테스트·디버그용 읽기 전용 스냅샷 (직렬화 가능) */
  function getDebug() {
    const lockedNow = currentLockOn();
    const revLine = height > 0 ? revealLineY() : 0;
    return {
      state: state,
      stage: stage.id,
      stageName: stage.name,
      stageLabel: stage.label,
      stageNum: stage.num,
      speedMul: stageSpeedMul(),
      concurrent: stageConcurrent(),
      wave: currentWave(),
      revealLine: revLine,
      bossCadence: stageBossCadence(),
      specialCadence: stageSpecialCadence(),
      spawnIntervalMs: stageSpawnInterval(game ? game.level : 1),
      stress: game ? game.stress : MAX_STRESS,
      lives: game ? game.lives : LIVES_MAX,
      combo: game ? game.combo : 0,
      maxCombo: game ? game.maxCombo : 0,
      destroyed: game ? game.destroyed : 0,
      level: game ? game.level : 1,
      score: game ? game.score : 0,
      goodPassed: game ? game.goodPassed : 0,
      goodMistakes: game ? game.goodMistakes : 0,
      drops: drops.map(function (d) {
        const activeTyping = !!(lockedNow === d || (typed && d.word.indexOf(typed) === 0));
        return {
          id: d.id,
          word: d.word,
          kind: d.kind,
          special: d.special || null,
          icon: d.icon || null,
          hp: d.hp || 0,
          maxHp: d.maxHp || 0,
          x: d.x,
          baseX: typeof d.baseX === "number" ? d.baseX : d.x,
          y: d.y,
          w: d.w,
          h: d.h,
          vy: d.vy,
          baseVy: d.baseVy || d.vy,
          hide: d.hide || null,
          revealed: isDropRevealed(d, activeTyping),
          sway: d.sway || 0,
          fake: !!d.fake,
          fakeDone: !!d.fakeDone,
          danger: !!d.danger
        };
      }),
      popups: popups.map(function (p) {
        return { text: p.text, x: p.x, y: p.y, life: p.life, maxLife: p.maxLife, kind: p.kind, big: !!p.big };
      }),
      slowRemainingMs: slowRemainingMs,
      slowFactor: slowRemainingMs > 0 ? activeSlowFactor : 1,
      feverActive: feverRemainingMs > 0,
      feverRemainingMs: feverRemainingMs,
      feverCount: feverCount,
      heartbeat: !!(state === "running" && game && game.lives === 1),
      dangerTags: lastDangerTags,
      floor: height - FLOOR_INSET,
      dangerLine: (height - FLOOR_INSET) - Math.max(DANGER_MIN_PX, (height - FLOOR_INSET) * DANGER_ZONE_FRAC),
      killsSinceSpecial: killsSinceSpecial,
      killsSinceBoss: killsSinceBoss,
      pendingBoss: pendingBoss,
      particles: particles.length,
      rings: rings.length,
      pendingBursts: pendingBursts.length,
      lastBurst: lastBurst,
      lastItem: lastItem,
      lastHeal: lastHeal,
      lastNuke: lastNuke,
      lastBossHit: lastBossHit,
      lastBossDown: lastBossDown,
      bossHits: bossHits,
      bossDefeats: bossDefeats,
      lastGoodSent: lastGoodSent,
      lastGoodMistake: lastGoodMistake,
      lastFakeTrigger: lastFakeTrigger
    };
  }

  return {
    start: start,
    stop: stop,
    resize: resize,
    refreshTheme: refreshTheme,
    setVirtualText: setVirtualText,
    submit: submit,
    getLockOn: function () {
      const lock = currentLockOn();
      return lock ? lock.word : null;
    },
    getStage: function () { return stage.id; },
    isRunning: function () { return state === "running"; },
    getState: function () { return state; },
    getDebug: getDebug
  };
}
