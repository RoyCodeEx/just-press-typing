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

import { countJamo } from "./engine.js";

const MAX_STRESS = 100;
const WORDS_TO_CLEAR = 20;
const STRESS_PER_WORD = MAX_STRESS / WORDS_TO_CLEAR; // 5
const STRESS_PENALTY_DROP = 4;
const LIVES_MAX = 3;
const WORDS_PER_LEVEL = 5;
const MAX_LEVEL = 10;
const FONT_STACK = 'Pretendard, "Noto Sans KR", system-ui, sans-serif';
const PLACEHOLDER = '단어를 따라 치고 Enter / Space로 펑! 💥';
const FLOOR_INSET = 42; // 캔버스 하단 가장자리의 컴팩트 입력 리드아웃 영역 (px)
const IME_TAIL_WINDOW_MS = 450; // 격파 직후 잔여 compositionend/input 을 버리는 억제 창

const TIER_COLORS = [
  ["#f59e0b", "#fbbf24", "#f4efe6"],
  ["#fb923c", "#fdba74", "#fff7ed", "#f59e0b"],
  ["#fde047", "#facc15", "#fff7ed", "#f59e0b"]
];

function clamp(v, a, b) {
  return Math.max(a, Math.min(b, v));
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
    width = Math.max(200, Math.round(rect.width) || 320);
    height = Math.max(200, Math.round(rect.height) || 300);
    dpr = Math.min(2, globalThis.devicePixelRatio || 1);
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    colors = readColors();
    // 화면 밖으로 나간 단어는 안쪽으로 다시 배치
    drops.forEach(function (d) {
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
      startTime: Date.now(),
      endTime: 0
    };
    drops = [];
    particles = [];
    rings = [];
    typed = "";
    composing = false;
    endImeTailSuppress();
    if (refocusTimer) {
      globalThis.clearTimeout(refocusTimer);
      refocusTimer = 0;
    }
    spawnTimer = 0;
    shakeUntil = 0;
    if (input) input.value = "";
    updateMirror("");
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
      destroyed: game ? game.destroyed : 0,
      level: game ? game.level : 1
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
    onStats(s);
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

  function spawnDrop() {
    const word = pickWord();
    if (!word) return;
    ctx.font = "800 19px " + FONT_STACK;
    const w = Math.ceil(ctx.measureText(word).width) + 30;
    const h = 38;
    const x = 6 + Math.random() * Math.max(1, width - w - 12);
    const base = levelSpeed(game.level);
    const vy = base * (0.85 + Math.random() * 0.3);
    drops.push({
      id: ++dropSeq,
      word: word,
      x: x,
      y: -h - 4,
      w: w,
      h: h,
      vy: vy
    });
  }

  /* ---------------- 파티클 ---------------- */

  function spawnBurst(cx, cy, tier, count) {
    const palette = TIER_COLORS[tier] || TIER_COLORS[0];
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
        square: Math.random() < 0.55
      });
    }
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
   * @param {object} [keyEvent] keydown 이벤트(조합 중 여부 판단용)
   */
  function submit(keyEvent) {
    if (state !== "running") return false;
    if (!typed) return false;
    const lock = currentLockOn();
    if (!lock) return false;
    const word = lock.word;
    destroyDrop(lock);
    // 조합 여부와 관계없이 격파 직후에는 OS IME 꼬리를 강제로 끊고 억제한다.
    forceClearIme(word);
    return true;
  }

  function missTyped(v) {
    if (!game) return;
    game.mistakes += 1;
    game.combo = 0;
    if (sound.playMiss) sound.playMiss();
    shake(5, 160);
    setInputValue("");
    pushStats();
  }

  function destroyDrop(drop) {
    const idx = drops.indexOf(drop);
    if (idx === -1) return;
    drops.splice(idx, 1);

    game.destroyed += 1;
    game.combo += 1;
    if (game.combo > game.maxCombo) game.maxCombo = game.combo;

    const tier = game.combo >= 10 ? 2 : game.combo >= 5 ? 1 : 0;
    const mult = tier === 2 ? 3 : tier === 1 ? 2 : 1;
    const gained = (100 + drop.word.length * 20) * mult;
    game.score += gained;
    game.jamo += countJamo(drop.word);
    game.stress = Math.max(0, game.stress - STRESS_PER_WORD);
    game.level = Math.min(MAX_LEVEL, 1 + Math.floor(game.destroyed / WORDS_PER_LEVEL));

    const cx = drop.x + drop.w / 2;
    const cy = drop.y + drop.h / 2;
    spawnBurst(cx, cy, tier);
    shake(4 + tier * 2.5, 120 + tier * 70);
    shatterFlash();
    if (sound.playBurst) sound.playBurst(tier);

    setInputValue("");
    pushStats();

    if (game.stress <= 0) {
      clearGame();
    }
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
    if (state === "running" && game) {
      spawnTimer += dt;
      const interval = spawnInterval(game.level);
      if (spawnTimer >= interval && drops.length < 7) {
        spawnTimer = 0;
        spawnDrop();
      }

      const floor = height - FLOOR_INSET;
      const missed = [];
      for (let i = 0; i < drops.length; i++) {
        const d = drops[i];
        d.y += d.vy * (dt / 1000);
        if (d.y + d.h >= floor) missed.push(d);
      }
      if (missed.length) {
        for (let i = 0; i < missed.length; i++) {
          const d = missed[i];
          const idx = drops.indexOf(d);
          if (idx !== -1) drops.splice(idx, 1);
          game.dropped += 1;
          game.combo = 0;
          game.lives -= 1;
          game.stress = Math.min(MAX_STRESS, game.stress + STRESS_PENALTY_DROP);
          spawnBurst(d.x + d.w / 2, floor - 8, 0, 10);
          shake(6, 200);
        }
        if (sound.playMiss) sound.playMiss();
        setInputValue("");
        pushStats();
        if (game.lives <= 0) {
          gameOver();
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

    if (state === "running" && performance.now() - lastStatsAt > 300) {
      lastStatsAt = performance.now();
      pushStats();
    }
  }

  /* ---------------- 그리기 ---------------- */

  function drawDrops() {
    const baseFont = "800 19px " + FONT_STACK;
    ctx.font = baseFont;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    const locked = currentLockOn();
    const floor = height - FLOOR_INSET;
    const now = performance.now();

    for (let i = 0; i < drops.length; i++) {
      const d = drops[i];
      const isLocked = d === locked;
      const isPrefix = !isLocked && typed && d.word.indexOf(typed) === 0;
      const danger = d.y + d.h > floor - 56;

      ctx.save();
      ctx.font = baseFont;

      if (isLocked) {
        // 락온: 앰버/골드 타깃 글로우 + 바깥 조준선 + "Enter / Space!" 캡션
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
        ctx.fillText(d.word, d.x + d.w / 2, d.y + d.h / 2 + 1);
        ctx.font = "800 11px " + FONT_STACK;
        ctx.fillStyle = colors.gold;
        ctx.fillText("Enter / Space!", d.x + d.w / 2, d.y - 9);
        ctx.restore();
        continue;
      }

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
      else if (danger) ctx.strokeStyle = colors.wrong;
      else ctx.strokeStyle = colors.border;
      ctx.stroke();

      ctx.fillStyle = danger ? colors.wrong : colors.fg;
      ctx.fillText(d.word, d.x + d.w / 2, d.y + d.h / 2 + 1);
      ctx.restore();
    }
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
      drawFloor();
      drawDrops();
      drawRings();
      drawParticles();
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
    // 클리어/종료 뒤에는 파티클이 모두 사라지면 루프를 멈춘다
    if (state !== "running" && particles.length === 0 && rings.length === 0) {
      rafId = 0;
      return;
    }
    rafId = globalThis.requestAnimationFrame(loop);
  }

  function start() {
    resize();
    initRun();
    state = "running";
    lastTs = 0;
    lastStatsAt = 0;
    showOverlay(null);
    if (wrap) wrap.classList.remove("cleared", "shaking");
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
    typed = "";
    composing = false;
    endImeTailSuppress();
    if (refocusTimer) {
      globalThis.clearTimeout(refocusTimer);
      refocusTimer = 0;
    }
    if (input) input.value = "";
    updateMirror("");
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
    isRunning: function () { return state === "running"; },
    getState: function () { return state; }
  };
}
