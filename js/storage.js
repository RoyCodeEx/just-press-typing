// storage.js — localStorage 저장소 (기록 · 설정 · 커스텀 덱)
//  - 최상위 schemaVersion: 1, timestamp 는 epoch ms 통일
//  - 기록은 최근 500건 롤링 보관, JSON.parse 손상 시 안전 폴백
//  - v2 확장 예약 필드: charErrors, sessionDuration, streak, isCustomDeck (+ mental score)

const KEYS = {
  records: "jpt.records",
  settings: "jpt.settings",
  customDecks: "jpt.customDecks"
};

export const SCHEMA_VERSION = 1;
export const MAX_RECORDS = 500;

export const KEYBOARD_THEMES = ["amber", "emerald", "sky", "rose", "cream"];

// 003-3: 타건음 4종 추가. sound.js 의 SOUND_MODES 와 같은 목록 유지.
export const VALID_SOUNDS = ["off", "thock", "clicky", "typewriter", "bogeul", "ppyong", "tongtong", "ttalkkak"];

// 003-4: 멘탈 방어전 역할 — dad(40대 가장, 기본값) | kid(자녀)
export const MENTAL_ROLES = ["dad", "kid"];

export const DEFAULT_SETTINGS = {
  schemaVersion: SCHEMA_VERSION,
  theme: null, // null = 시스템 설정(prefers-color-scheme) 따름, "dark" | "light"
  sound: "thock", // off | thock | clicky | typewriter | bogeul | ppyong | tongtong | ttalkkak
  hud: "gauge", // simple | gauge
  keyboardVisible: null, // null = 기기 기본(모바일 숨김 / PC 표시)
  keyboardTheme: "amber", // amber | emerald | sky | rose | cream
  mentalRole: "dad" // dad(40대 가장) | kid(자녀)
};

const memoryFallback = Object.create(null);

function storageAvailable() {
  try {
    const s = globalThis.localStorage;
    return !!(s && typeof s.getItem === "function");
  } catch (e) {
    return false;
  }
}

function safeGet(key) {
  if (storageAvailable()) {
    try {
      return globalThis.localStorage.getItem(key);
    } catch (e) {
      /* private mode 등: 아래 메모리 폴백 사용 */
    }
  }
  return Object.prototype.hasOwnProperty.call(memoryFallback, key) ? memoryFallback[key] : null;
}

function safeSet(key, value) {
  memoryFallback[key] = value;
  if (storageAvailable()) {
    try {
      globalThis.localStorage.setItem(key, value);
      return true;
    } catch (e) {
      return false;
    }
  }
  return false;
}

function parseJSON(raw, fallback) {
  if (typeof raw !== "string" || raw.length === 0) return fallback;
  try {
    const parsed = JSON.parse(raw);
    return parsed == null ? fallback : parsed;
  } catch (e) {
    return fallback;
  }
}

function isObject(v) {
  return v !== null && typeof v === "object" && !Array.isArray(v);
}

function isValidRecord(r) {
  return (
    isObject(r) &&
    typeof r.mode === "string" &&
    typeof r.deckId === "string" &&
    typeof r.cpm === "number" &&
    typeof r.accuracy === "number" &&
    typeof r.errorCount === "number" &&
    typeof r.timestamp === "number"
  );
}

/* ---------------- 기록 (records) ---------------- */

export function loadRecords() {
  const parsed = parseJSON(safeGet(KEYS.records), null);
  if (!isObject(parsed) || !Array.isArray(parsed.records)) return [];
  return parsed.records.filter(isValidRecord);
}

function saveRecords(records) {
  const payload = {
    schemaVersion: SCHEMA_VERSION,
    updatedAt: Date.now(),
    records: records.slice(-MAX_RECORDS)
  };
  safeSet(KEYS.records, JSON.stringify(payload));
  return payload.records;
}

export function getRecordsFor(mode, deckId) {
  return loadRecords().filter(function (r) {
    return r.mode === mode && r.deckId === deckId;
  });
}

/**
 * 기록 1건 추가. 직전 기록 / 최고 기록 대비를 함께 돌려준다.
 * @param {object} input { mode, deckId, cpm, accuracy, errorCount, streak?, sessionDuration?, isCustomDeck?, score?, charErrors? }
 */
export function addRecord(input) {
  const mode = String(input.mode || "short");
  const deckId = String(input.deckId || "unknown");
  const existing = loadRecords();
  const sameDeck = existing.filter(function (r) {
    return r.mode === mode && r.deckId === deckId;
  });
  const prev = sameDeck.length ? sameDeck[sameDeck.length - 1] : null;
  let prevBestCpm = 0;
  for (let i = 0; i < sameDeck.length; i++) {
    if (sameDeck[i].cpm > prevBestCpm) prevBestCpm = sameDeck[i].cpm;
  }

  const record = {
    mode: mode,
    deckId: deckId,
    cpm: Math.max(0, Math.round(Number(input.cpm) || 0)),
    accuracy: Math.round((Number(input.accuracy) || 0) * 10) / 10,
    errorCount: Math.max(0, Math.round(Number(input.errorCount) || 0)),
    timestamp: typeof input.timestamp === "number" ? input.timestamp : Date.now(),
    // ---- v2 확장 예약 필드 (지금부터 함께 저장) ----
    streak: Math.max(0, Math.round(Number(input.streak) || 0)),
    sessionDuration: Math.max(0, Math.round(Number(input.sessionDuration) || 0)),
    isCustomDeck: !!input.isCustomDeck
  };
  if (isObject(input.charErrors) && Object.keys(input.charErrors).length) {
    record.charErrors = input.charErrors;
  }
  if (typeof input.score === "number") {
    record.score = Math.round(input.score);
  }

  existing.push(record);
  saveRecords(existing);

  return {
    record: record,
    prevCpm: prev ? prev.cpm : null,
    prevAccuracy: prev ? prev.accuracy : null,
    bestCpm: Math.max(prevBestCpm, record.cpm),
    prevBestCpm: prevBestCpm || null,
    isBest: record.cpm > prevBestCpm
  };
}

export function getSummary(mode, deckId) {
  const list = getRecordsFor(mode, deckId);
  if (!list.length) return { count: 0, bestCpm: 0, prevCpm: 0 };
  let best = 0;
  for (let i = 0; i < list.length; i++) if (list[i].cpm > best) best = list[i].cpm;
  return { count: list.length, bestCpm: best, prevCpm: list[list.length - 1].cpm };
}

/* ---------------- 설정 (settings) ---------------- */

export function loadSettings() {
  const parsed = parseJSON(safeGet(KEYS.settings), null);
  const merged = Object.assign({}, DEFAULT_SETTINGS);
  if (isObject(parsed)) {
    if (parsed.theme === "dark" || parsed.theme === "light") merged.theme = parsed.theme;
    if (VALID_SOUNDS.indexOf(parsed.sound) !== -1) merged.sound = parsed.sound;
    if (parsed.hud === "simple" || parsed.hud === "gauge") merged.hud = parsed.hud;
    if (typeof parsed.keyboardVisible === "boolean") merged.keyboardVisible = parsed.keyboardVisible;
    if (KEYBOARD_THEMES.indexOf(parsed.keyboardTheme) !== -1) merged.keyboardTheme = parsed.keyboardTheme;
    if (MENTAL_ROLES.indexOf(parsed.mentalRole) !== -1) merged.mentalRole = parsed.mentalRole;
  }
  merged.schemaVersion = SCHEMA_VERSION;
  return merged;
}

export function saveSettings(patch) {
  const next = Object.assign({}, loadSettings(), patch || {}, { schemaVersion: SCHEMA_VERSION });
  safeSet(KEYS.settings, JSON.stringify(next));
  return next;
}

/* ---------------- 커스텀 덱 (customDecks) ---------------- */

export const CUSTOM_TYPES = ["sentences", "words", "stressWords"];

export const CUSTOM_DECK_IDS = {
  sentences: "custom-short",
  words: "custom-word",
  stressWords: "custom-mental"
};

function emptyCustomDecks() {
  return { schemaVersion: SCHEMA_VERSION, updatedAt: 0, sentences: [], words: [], stressWords: [] };
}

function cleanItem(item) {
  if (!isObject(item) || typeof item.text !== "string" || !item.text.trim()) return null;
  return {
    id: typeof item.id === "string" && item.id ? item.id : makeId(),
    text: item.text.trim(),
    createdAt: typeof item.createdAt === "number" ? item.createdAt : Date.now()
  };
}

function makeId() {
  return "c-" + Date.now().toString(36) + "-" + Math.random().toString(36).slice(2, 8);
}

export function loadCustomDecks() {
  const parsed = parseJSON(safeGet(KEYS.customDecks), null);
  const out = emptyCustomDecks();
  if (!isObject(parsed)) return out;
  CUSTOM_TYPES.forEach(function (type) {
    const list = Array.isArray(parsed[type]) ? parsed[type] : [];
    out[type] = list.map(cleanItem).filter(Boolean).slice(-300);
  });
  out.updatedAt = typeof parsed.updatedAt === "number" ? parsed.updatedAt : 0;
  return out;
}

function saveCustomDecks(decks) {
  decks.schemaVersion = SCHEMA_VERSION;
  decks.updatedAt = Date.now();
  safeSet(KEYS.customDecks, JSON.stringify(decks));
  return decks;
}

export function addCustomItem(type, text) {
  if (CUSTOM_TYPES.indexOf(type) === -1) return { ok: false, error: "알 수 없는 덱 종류예요." };
  const decks = loadCustomDecks();
  const value = String(text || "").trim();
  if (!value) return { ok: false, error: "내용을 입력해 주세요." };
  const dup = decks[type].some(function (it) { return it.text === value; });
  if (dup) return { ok: false, error: "이미 들어 있는 항목이에요." };
  const item = { id: makeId(), text: value, createdAt: Date.now() };
  decks[type].push(item);
  saveCustomDecks(decks);
  return { ok: true, item: item, decks: decks };
}

export function removeCustomItem(type, id) {
  if (CUSTOM_TYPES.indexOf(type) === -1) return loadCustomDecks();
  const decks = loadCustomDecks();
  decks[type] = decks[type].filter(function (it) { return it.id !== id; });
  return saveCustomDecks(decks);
}

export function exportCustomDecksJSON() {
  const decks = loadCustomDecks();
  const payload = {
    app: "just-press-typing",
    kind: "custom-decks",
    schemaVersion: SCHEMA_VERSION,
    exportedAt: new Date().toISOString(),
    notice: "기기 변경·브라우저 데이터 삭제 시 사라지는 커스텀 덱의 백업 파일입니다.",
    sentences: decks.sentences.map(function (it) { return it.text; }),
    words: decks.words.map(function (it) { return it.text; }),
    stressWords: decks.stressWords.map(function (it) { return it.text; })
  };
  return JSON.stringify(payload, null, 2);
}

export function customCounts(decks) {
  const d = decks || loadCustomDecks();
  return {
    sentences: d.sentences.length,
    words: d.words.length,
    stressWords: d.stressWords.length,
    total: d.sentences.length + d.words.length + d.stressWords.length
  };
}
