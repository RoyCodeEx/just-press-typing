// sound.js — Web Audio API 자체 합성 타건음 · 멘탈 방어전 효과음 (외부 음원 0)
//  - off(무음) / thock(도각도각) / clicky(찰칵찰칵) / typewriter(타자기 + Enter '딩')
//  - bogeul(보글보글) / ppyong(뿅뿅) / tongtong(통통) / ttalkkak(딸깍) — 003-3 추가
//  - stress burst: 버블 팝 + 파편 부서지는 소리, miss: 낮은 쿵, clear: 짧은 아르페지오

// 저장값(settings.sound) · 버튼(data-sound)과 같은 목록. storage.js 의 VALID_SOUNDS 와 동기 유지.
export const SOUND_MODES = ["off", "thock", "clicky", "typewriter", "bogeul", "ppyong", "tongtong", "ttalkkak"];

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
  if (SOUND_MODES.indexOf(mode) !== -1) currentMode = mode;
  return currentMode;
}

/** 키마다 ±3% 미세 피치 랜덤 — 반복 타건의 귀 피로 완화 */
function pitchJitter() {
  return 0.97 + Math.random() * 0.06;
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
  } else if (currentMode === "bogeul") {
    // 보글보글 — 물방울이 올라오는 듯 피치가 오르는 버블음 2연타 (320→720Hz, 420→900Hz)
    const p = pitchJitter();
    tone(ctx, now, "sine", 320 * p, 720 * p, 0.085, 0.2, 0);
    tone(ctx, now, "sine", 420 * p, 900 * p, 0.09, 0.17, 0.065);
    noiseBurst(ctx, now, 0.02, 1800 * p, 1.2, 0.05);
  } else if (currentMode === "ppyong") {
    // 뿅뿅 — 귀여운 팝 상행 chirp 2연타 (700→1500Hz, 900→1800Hz, 삼각파)
    const p = pitchJitter();
    tone(ctx, now, "triangle", 700 * p, 1500 * p, 0.06, 0.2, 0);
    tone(ctx, now, "triangle", 900 * p, 1800 * p, 0.065, 0.18, 0.06);
  } else if (currentMode === "tongtong") {
    // 통통 — 속 빈 나무 두드리는 소리 (저역 240Hz 감쇠)
    const p = pitchJitter();
    tone(ctx, now, "sine", 240 * p, 96 * p, 0.11, 0.3, 0);
    tone(ctx, now, "triangle", 240 * p, 120 * p, 0.07, 0.12, 0);
    noiseBurst(ctx, now, 0.045, 260 * p, 0.8, 0.08, "lowpass");
  } else if (currentMode === "ttalkkak") {
    // 딸깍 — 짧은 노이즈 버스트 + 고역 틱 (스위치 클릭)
    const p = pitchJitter();
    noiseBurst(ctx, now, 0.014, 4200 * p, 3.0, 0.26);
    noiseBurst(ctx, now, 0.03, 1800 * p, 1.2, 0.1);
    tone(ctx, now, "square", 2600 * p, 1400 * p, 0.02, 0.08, 0);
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
 * @param {boolean} [fever] FEVER TIME 중이면 더 밝고 신나는 골드 스파클을 얹는다
 */
export function playBurst(tier, fever) {
  if (currentMode === "off") return;
  const ctx = ensureCtx();
  if (!ctx) return;
  const now = ctx.currentTime;
  const t = tier || 0;
  // 버블 팝
  tone(ctx, now, "triangle", 520 + t * 110 + (fever ? 90 : 0), 140, 0.11, 0.26, 0);
  // 파편 부서짐 (하이패스 노이즈)
  noiseBurst(ctx, now, 0.16, 2400 + t * 600 + (fever ? 700 : 0), 0.9, 0.2, "highpass");
  noiseBurst(ctx, now + 0.02, 0.09, 5200 + t * 400, 1.2, 0.1, "highpass");
  if (t >= 1 || fever) {
    tone(ctx, now, "sine", 1040, 1560, 0.14, 0.1, 0.03);
  }
  if (t >= 2 || fever) {
    tone(ctx, now, "sine", 1568, 2093, 0.22, 0.12, 0.06);
  }
  if (fever) {
    // FEVER: 더 높은 반짝임 두 음을 빠르게 얹어 에너지를 올린다
    tone(ctx, now, "sine", 2093, 3136, 0.12, 0.09, 0.02);
    tone(ctx, now, "triangle", 2637, 2637, 0.16, 0.07, 0.08);
    noiseBurst(ctx, now + 0.03, 0.08, 7600, 1.6, 0.08, "highpass");
  }
}

/**
 * 특수 아이템 단어 격파 효과음.
 * @param {string} type "slow"(칼퇴) | "nuke"(연차) | "heal"(보너스)
 */
export function playSpecial(type) {
  if (currentMode === "off") return;
  const ctx = ensureCtx();
  if (!ctx) return;
  const now = ctx.currentTime;
  if (type === "slow") {
    // 칼퇴: 서늘하게 내려앉는 아이스 차임
    tone(ctx, now, "sine", 1568, 784, 0.42, 0.16, 0);
    tone(ctx, now, "sine", 2093, 1046.5, 0.5, 0.1, 0.05);
    noiseBurst(ctx, now, 0.32, 6800, 2.2, 0.08, "highpass");
  } else if (type === "nuke") {
    // 연차: 화면을 쓸어 버리는 큰 폭발
    tone(ctx, now, "sine", 220, 48, 0.45, 0.3, 0);
    tone(ctx, now, "triangle", 520, 90, 0.3, 0.22, 0);
    noiseBurst(ctx, now, 0.42, 1800, 0.7, 0.28, "lowpass");
    noiseBurst(ctx, now + 0.02, 0.24, 4200, 0.9, 0.18, "highpass");
  } else if (type === "heal") {
    // 보너스: 따뜻한 에메랄드 차임 아르페지오
    const notes = [523.25, 659.25, 783.99, 1046.5];
    for (let i = 0; i < notes.length; i++) {
      tone(ctx, now, "sine", notes[i], notes[i], 0.3, 0.15, i * 0.07);
    }
    tone(ctx, now, "sine", 1318.51, 1318.51, 0.5, 0.08, 0.28);
  } else {
    tone(ctx, now, "sine", 880, 1760, 0.2, 0.14, 0);
  }
}

/** 보스 단어에 타격 1 — 날카로운 균열음 + 묵직한 한 방 */
export function playBossHit() {
  if (currentMode === "off") return;
  const ctx = ensureCtx();
  if (!ctx) return;
  const now = ctx.currentTime;
  noiseBurst(ctx, now, 0.09, 3200, 1.4, 0.3, "bandpass");
  noiseBurst(ctx, now + 0.015, 0.06, 5600, 2.0, 0.16, "highpass");
  tone(ctx, now, "square", 190, 70, 0.11, 0.16, 0);
  tone(ctx, now, "sawtooth", 95, 50, 0.14, 0.14, 0);
}

/** 보스 최후의 한 방 — 승리 화음 + 큰 폭발 */
export function playBossDown() {
  if (currentMode === "off") return;
  const ctx = ensureCtx();
  if (!ctx) return;
  const now = ctx.currentTime;
  tone(ctx, now, "sine", 180, 42, 0.5, 0.3, 0);
  noiseBurst(ctx, now, 0.5, 1500, 0.7, 0.28, "lowpass");
  noiseBurst(ctx, now + 0.03, 0.3, 3600, 0.9, 0.2, "highpass");
  const chord = [261.63, 329.63, 392.0, 523.25, 659.25];
  for (let i = 0; i < chord.length; i++) {
    tone(ctx, now, "triangle", chord[i], chord[i], 0.55, 0.14, 0.05 + i * 0.045);
  }
  tone(ctx, now, "sine", 1046.5, 1046.5, 0.7, 0.12, 0.26);
}

/** FEVER TIME 시작 알림 — 빠르게 치솟는 아르페지오 */
export function playFever() {
  if (currentMode === "off") return;
  const ctx = ensureCtx();
  if (!ctx) return;
  const now = ctx.currentTime;
  const notes = [659.25, 783.99, 987.77, 1318.51, 1568];
  for (let i = 0; i < notes.length; i++) {
    tone(ctx, now, "triangle", notes[i], notes[i] * 1.02, 0.14, 0.13, i * 0.055);
  }
  noiseBurst(ctx, now + 0.1, 0.22, 6200, 1.6, 0.1, "highpass");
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
