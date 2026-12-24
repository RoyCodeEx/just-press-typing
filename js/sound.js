// sound.js — Web Audio API 자체 합성 타건음 · 멘탈 방어전 효과음 (외부 음원 0)
//  - off(무음) / thock(도각도각) / clicky(찰칵찰칵) / typewriter(타자기 + Enter '딩')
//  - stress burst: 버블 팝 + 파편 부서지는 소리, miss: 낮은 쿵, clear: 짧은 아르페지오

let audioCtx = null;
let currentMode = "thock";

function ensureCtx() {
  try {
    const Ctx = globalThis.AudioContext || globalThis.webkitAudioContext;
    if (!Ctx) return null;
    if (!audioCtx) audioCtx = new Ctx();
    if (audioCtx.state === "suspended") audioCtx.resume();
    return audioCtx;
  } catch (e) {
    return null;
  }
}

export function setSoundMode(mode) {
  if (["off", "thock", "clicky", "typewriter"].indexOf(mode) !== -1) currentMode = mode;
  return currentMode;
}

export function getSoundMode() {
  return currentMode;
}

function noiseBurst(ctx, now, dur, freq, q, gainVal, type) {
  const bufSize = Math.max(1, Math.floor(ctx.sampleRate * dur));
  const buf = ctx.createBuffer(1, bufSize, ctx.sampleRate);
  const data = buf.getChannelData(0);
  for (let i = 0; i < bufSize; i++) {
    data[i] = (Math.random() * 2 - 1) * Math.exp(-i / (bufSize * 0.28));
  }
  const src = ctx.createBufferSource();
  src.buffer = buf;
  const filter = ctx.createBiquadFilter();
  filter.type = type || "bandpass";
  filter.frequency.value = freq;
  filter.Q.value = q;
  const g = ctx.createGain();
  g.gain.setValueAtTime(gainVal, now);
  g.gain.exponentialRampToValueAtTime(0.001, now + dur);
  src.connect(filter).connect(g).connect(ctx.destination);
  src.start(now);
}

function tone(ctx, now, type, f0, f1, dur, gainVal, delay) {
  const osc = ctx.createOscillator();
  const g = ctx.createGain();
  const t0 = now + (delay || 0);
  osc.type = type;
  osc.frequency.setValueAtTime(f0, t0);
  if (f1 && f1 !== f0) osc.frequency.exponentialRampToValueAtTime(Math.max(20, f1), t0 + dur);
  g.gain.setValueAtTime(gainVal, t0);
  g.gain.exponentialRampToValueAtTime(0.001, t0 + dur);
  osc.connect(g).connect(ctx.destination);
  osc.start(t0);
  osc.stop(t0 + dur + 0.02);
}

/**
 * 타건음 재생.
 * @param {string} [code] KeyboardEvent.code (Space / Enter 구분용)
 */
export function playKey(code) {
  if (currentMode === "off") return;
  const ctx = ensureCtx();
  if (!ctx) return;
  const now = ctx.currentTime;
  const isSpace = code === "Space";
  const isEnter = code === "Enter";

  if (currentMode === "thock") {
    // 도각도각 — 낮고 둥근 리니어/윤활 스위치 느낌
    const base = isSpace ? 135 : 195 + (Math.random() * 26 - 13);
    tone(ctx, now, "triangle", base, 62, 0.065, 0.24, 0);
    noiseBurst(ctx, now, 0.035, isSpace ? 520 : 900, 1.4, 0.14);
  } else if (currentMode === "clicky") {
    // 찰칵찰칵 — 청축 클릭 + 바텀아웃
    noiseBurst(ctx, now, 0.018, 3600 + Math.random() * 500, 3.2, 0.26);
    tone(ctx, now, "square", isSpace ? 180 : 280, 95, 0.04, 0.09, 0.012);
  } else if (currentMode === "typewriter") {
    // 타자기 — 금속 해머 타격 + Enter 시 '딩' 벨
    noiseBurst(ctx, now, 0.04, isSpace ? 1100 : 1850 + Math.random() * 300, 1.8, 0.3);
    tone(ctx, now, "sawtooth", 140, 55, 0.045, 0.12, 0);
    if (isEnter) {
      tone(ctx, now, "sine", 2093, 2093, 0.65, 0.14, 0.02);
    }
  }
}

/** 빠른 연타 시 소리를 너무 겹치지 않게 하는 선택적 게이트 (ms) */
let lastKeyAt = 0;
export function playKeyThrottled(code, minGapMs) {
  const now = Date.now();
  const gap = typeof minGapMs === "number" ? minGapMs : 18;
  if (now - lastKeyAt < gap) return;
  lastKeyAt = now;
  playKey(code);
}

/**
 * 멘탈 방어전 격파 효과음.
 * @param {number} tier 0=앰버, 1=네온 오렌지, 2=골드 (콤보 진화)
 */
export function playBurst(tier) {
  if (currentMode === "off") return;
  const ctx = ensureCtx();
  if (!ctx) return;
  const now = ctx.currentTime;
  const t = tier || 0;
  // 버블 팝
  tone(ctx, now, "triangle", 520 + t * 110, 140, 0.11, 0.26, 0);
  // 파편 부서짐 (하이패스 노이즈)
  noiseBurst(ctx, now, 0.16, 2400 + t * 600, 0.9, 0.2, "highpass");
  noiseBurst(ctx, now + 0.02, 0.09, 5200 + t * 400, 1.2, 0.1, "highpass");
  if (t >= 1) {
    tone(ctx, now, "sine", 1040, 1560, 0.14, 0.1, 0.03);
  }
  if (t >= 2) {
    tone(ctx, now, "sine", 1568, 2093, 0.22, 0.12, 0.06);
  }
}

/** 단어를 놓쳤을 때 — 낮은 쿵 */
export function playMiss() {
  if (currentMode === "off") return;
  const ctx = ensureCtx();
  if (!ctx) return;
  const now = ctx.currentTime;
  tone(ctx, now, "sine", 150, 62, 0.24, 0.22, 0);
  noiseBurst(ctx, now, 0.1, 260, 0.8, 0.12, "lowpass");
}

/** 클리어 — 짧은 아르페지오 */
export function playClear() {
  if (currentMode === "off") return;
  const ctx = ensureCtx();
  if (!ctx) return;
  const now = ctx.currentTime;
  const notes = [523.25, 659.25, 783.99, 1046.5];
  for (let i = 0; i < notes.length; i++) {
    tone(ctx, now, "sine", notes[i], notes[i], 0.34, 0.15, i * 0.09);
  }
}

/**
 * 완료(ready) 상태에서 다음 구간(낱말/문장/줄)으로 넘어갈 때의 부드러운 진행음.
 * Space 와 Enter 어느 쪽으로 넘겨도 똑같이 들린다.
 */
export function playAdvance() {
  if (currentMode === "off") return;
  const ctx = ensureCtx();
  if (!ctx) return;
  const now = ctx.currentTime;
  tone(ctx, now, "sine", 880, 1174.66, 0.09, 0.12, 0);
  noiseBurst(ctx, now, 0.022, 1500, 1.6, 0.08);
}

/**
 * 한 판(덱 전체)을 모두 끝냈을 때의 맑은 '띵' 완료 벨.
 * Space 와 Enter 어느 쪽으로 마무리해도 똑같이 들린다.
 */
export function playComplete() {
  if (currentMode === "off") return;
  const ctx = ensureCtx();
  if (!ctx) return;
  const now = ctx.currentTime;
  // E6 → C7 두 음 벨 + 아주 짧은 반짝임
  tone(ctx, now, "sine", 1318.51, 1318.51, 0.42, 0.12, 0);
  tone(ctx, now, "sine", 2093, 2093, 0.78, 0.18, 0.085);
  tone(ctx, now, "sine", 4186, 4186, 0.28, 0.05, 0.085);
  noiseBurst(ctx, now, 0.03, 5200, 2.0, 0.06, "highpass");
}

/** UI 확인음 (복사 완료 등) */
export function playUiTick() {
  if (currentMode === "off") return;
  const ctx = ensureCtx();
  if (!ctx) return;
  tone(ctx, ctx.currentTime, "sine", 880, 1175, 0.08, 0.08, 0);
}
