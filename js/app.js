// app.js — 모드 전환(단문/낱말/장문/멘탈 방어전), 테마·사운드·HUD 설정 유지,
//          종료 요약 카드, 커스텀 덱 모달 & JSON 내보내기, 초기화

import * as Storage from "./storage.js";
import * as Filter from "./filter.js";
import * as Sound from "./sound.js";
import { TypingEngine } from "./engine.js";
import { createKeyboard, createVirtualComposer, isCoarsePointer, englishCharForCode } from "./keyboard.js";
import { createHud } from "./hud.js";
import { createMentalDefense, MENTAL_STAGES, getMentalStage, getMentalStageHint } from "./mentalDefense.js";
import * as CertCard from "./certCard.js";

const $ = function (id) { return document.getElementById(id); };

/* ---------------- DOM ---------------- */
const html = document.documentElement;
const themeBtn = $("themeBtn");
const customDeckBtn = $("customDeckBtn");
const soundBtns = Array.from(document.querySelectorAll(".sound-btn"));
const hudBtns = Array.from(document.querySelectorAll(".hud-btn"));
const hudSimple = $("hudSimple");
const hudGauge = $("hudGauge");
const modeTabs = Array.from(document.querySelectorAll(".mode-tab"));
const stage = $("stage");
const deckChips = $("deckChips");
const deckSelect = $("deckSelect");
const skipBtn = $("skipBtn");
const skipWorkBtn = $("skipWorkBtn");
const typingPanel = $("typingPanel");
const mentalPanel = $("mentalPanel");
const mdRoleBtns = Array.from(document.querySelectorAll(".md-role-btn"));
const mdRoleBadge = $("mdRoleBadge");
const mdRoleStatus = $("mdRoleStatus");
const typingTarget = $("typingTarget");
const poemBox = $("poemBox");
const poemMore = $("poemMore");
const wordQueue = $("wordQueue");
const typeInput = $("typeInput");
const typingHint = $("typingHint");
const mdInput = $("mdInput");
const mdMirror = $("mdMirror");
const mdCanvas = $("mentalCanvas");
const mdCanvasWrap = $("mdCanvasWrap");
const mdOverlay = $("mdOverlay");
const mdRulesBtn = $("mdRulesBtn");
const mdRulesPanel = $("mdRulesPanel");
const mdRulesCloseBtn = $("mdRulesCloseBtn");
const mdRulesBody = $("mdRulesBody");
const resultCard = $("resultCard");
const resultTitle = $("resultTitle");
const resultSub = $("resultSub");
const resultGrid = $("resultGrid");
const copyBtn = $("copyBtn");
const shareBtn = $("shareBtn");
const nextBtn = $("nextBtn");
const resultNextStageBtn = $("resultNextStageBtn");
const retryBtn = $("retryBtn");
const resultAd = $("resultAd");
const resultNextHint = $("resultNextHint");
const certNickname = $("certNickname");
const certSaveBtn = $("certSaveBtn");
const kbWrap = $("kbWrap");
const kbToggle = $("kbToggle");
const kbRows = $("kbRows");
const kbThemeBtns = Array.from(document.querySelectorAll(".kb-theme-btn"));
const customModal = $("customModal");
const customCloseBtn = $("customCloseBtn");
const customTypeBtns = Array.from(document.querySelectorAll(".custom-type-btn"));
const customInput = $("customInput");
const customAddBtn = $("customAddBtn");
const customFeedback = $("customFeedback");
const customList = $("customList");
const customExportBtn = $("customExportBtn");
const toastEl = $("toast");

/* ---------------- 상태 ---------------- */
const app = {
  data: null,
  settings: Storage.loadSettings(),
  custom: Storage.loadCustomDecks(),
  mode: "word",
  // 단문 기본 덱은 카테고리 분할 덱(dad-daily-<slug>) 첫 번째. 기존 dad-daily 전체 덱은 기록 호환용으로 목록 맨 뒤에 남는다.
  variant: { word: "home", short: "dad-daily-parenting", long: "anthem-kr" },
  shortIndex: 0,
  inputLang: "ko",
  wordQueue: null,
  current: null,
  engine: null,
  engineMeta: null,
  mental: null,
  mentalRole: "dad",
  lastResult: null,
  customType: "sentences",
  lastOverlayFocus: null
};

const hud = createHud(document);
const composer = createVirtualComposer();
let kb = null;
let toastTimer = 0;
let kbResizeTimer = 0;
let resultFreshTimer = 0;

/* 003-7: 결과 카드가 열린 직후 같은 Enter 가 결과 카드의 '다음 작품'으로 이중 소비되지 않게 잠깐 무시한다.
   (Windows Chrome 한글 IME 는 Enter 한 번에 keydown 이 두 번 온다: keyCode 229 조합 확정용 → keyCode 13) */
const RESULT_ENTER_GUARD_MS = 400;
let resultShownAt = 0;
let lastInputBlurAt = 0;
let imeKeyDownAt = 0;

/* ---------------- IME 조합 잔여물 가드 ----------------
   완료(ready) 상태에서 Space/Enter 로 다음 구간에 넘어갈 때 IME 조합이 아직 열려 있을 수 있다.
   그 뒤 도착하는 compositionend / input(잔여 텍스트)을 새 구간에 먹이지 않고 버린다. */
let suppressImeTail = false;
let suppressImeTimer = 0;

function clearImeTail() {
  suppressImeTail = false;
  globalThis.clearTimeout(suppressImeTimer);
  suppressImeTimer = 0;
  if (typeInput && typeInput.value !== "") typeInput.value = "";
}

function beginImeTailSuppress() {
  suppressImeTail = true;
  globalThis.clearTimeout(suppressImeTimer);
  suppressImeTimer = globalThis.setTimeout(function () {
    // compositionend 가 오지 않는 환경을 위한 안전 해제
    if (suppressImeTail) clearImeTail();
  }, 600);
}

/* ---------------- 공통 유틸 ---------------- */

function isModalOpen() {
  return customModal && !customModal.hidden;
}

function toast(message, opts) {
  if (!toastEl) return;
  toastEl.textContent = message;
  // 003-6: 멘탈 방어전 인트로처럼 화면 아래쪽에 시작 버튼이 있는 경우 상단 중앙으로 올린다
  const top = !!(opts && opts.placement === "top");
  if (toastEl.classList) toastEl.classList.toggle("toast-top", top);
  toastEl.classList.add("show");
  globalThis.clearTimeout(toastTimer);
  toastTimer = globalThis.setTimeout(function () {
    toastEl.classList.remove("show");
  }, 2200);
}

function shuffle(arr) {
  const a = arr.slice();
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    const tmp = a[i];
    a[i] = a[j];
    a[j] = tmp;
  }
  return a;
}

function makeChip(text, cls, title) {
  const s = document.createElement("span");
  s.className = "chip" + (cls ? " " + cls : "");
  s.textContent = text;
  if (title) s.title = title;
  return s;
}

/* ---------------- 덱 소스 ---------------- */

/* ---------------- 단문 덱 분할 규칙 (003-3 · 003-4) ----------------
   - 새 deckId: <기본 deckId>-<slug> (예: 육아 → dad-daily-parenting, 잔소리 반격 → kid-nagging-counter)
     categories 정의는 data/sentences.json 최상위(base) 와 additionalDecks[] 의 categories [{ slug, category, title }] 에 있다.
   - 카테고리별 덱은 문장이 2~5개라 한 판이 가볍고, 판이 시작될 때마다 순서를 섞는다(loadShortDeck).
   - 기존 전체 15문장 덱(deckId "dad-daily")은 과거 기록 조회 호환용으로 목록 맨 뒤에 남긴다.
   - 003-4 추가 덱(kid-nagging: 아이 입장 잔소리 타파)은 분할 덱(kid-nagging-<slug>) 다음, 레거시 dad-daily 앞에 전체 덱(kid-nagging)을 둔다. */
function shortBaseDecks() {
  if (!app.data) return [];
  const base = app.data.sentences;
  const list = [base];
  const extra = Array.isArray(base.additionalDecks) ? base.additionalDecks : [];
  extra.forEach(function (d) {
    if (d && Array.isArray(d.items)) list.push(d);
  });
  return list;
}

function shortDeckFromBase(base, c) {
  const items = (base.items || []).filter(function (it) { return it.category === c.category; }).map(function (it) {
    return { id: it.id, category: it.category, text: it.text };
  });
  if (!items.length) return null;
  return {
    deckId: base.deckId + "-" + c.slug,
    title: c.title || (c.category + " 단문"),
    category: c.category,
    isSplit: true,
    items: items
  };
}

function shortFullDeck(base, isLegacy) {
  const cats = Array.isArray(base.categories) ? base.categories : [];
  return {
    deckId: base.deckId,
    title: base.title + (cats.length ? " · 전체 " + (base.items || []).length + "문장" : ""),
    isLegacy: !!isLegacy,
    isFullDeck: !isLegacy,
    items: (base.items || []).map(function (it) {
      return { id: it.id, category: it.category, text: it.text };
    })
  };
}

function shortDecks() {
  if (!app.data) return [];
  const bases = shortBaseDecks();
  const list = [];
  bases.forEach(function (base) {
    const cats = Array.isArray(base.categories) ? base.categories : [];
    cats.forEach(function (c) {
      const deck = shortDeckFromBase(base, c);
      if (deck) list.push(deck);
    });
  });
  if (app.custom.sentences.length) {
    list.push({
      deckId: Storage.CUSTOM_DECK_IDS.sentences,
      title: "내 커스텀 단문",
      isCustom: true,
      items: app.custom.sentences.map(function (it) {
        return { id: it.id, category: "내 문장", text: it.text };
      })
    });
  }
  // 전체 덱 모음: 추가 덱(kid-nagging) → 기존 전체 덱(dad-daily, 맨 뒤 · 과거 기록 호환).
  for (let i = 1; i < bases.length; i++) list.push(shortFullDeck(bases[i], false));
  list.push(shortFullDeck(bases[0], true));
  return list;
}

function wordDecks() {
  if (!app.data) return [];
  const list = app.data.words.decks.map(function (d) {
    return { deckId: d.deckId, title: d.title, emoji: d.emoji, items: d.items.slice() };
  });
  if (app.custom.words.length) {
    list.push({
      deckId: Storage.CUSTOM_DECK_IDS.words,
      title: "내 커스텀 낱말",
      emoji: "✏️",
      isCustom: true,
      items: app.custom.words.map(function (it) { return it.text; })
    });
  }
  return list;
}

function longDecks() {
  if (!app.data) return [];
  return app.data.longTexts.decks;
}

/* ---------------- 멘탈 방어전 역할 (003-4: 40대 가장 / 자녀) ----------------
   - 기본값 dad(40대 가장): data/stressWords.json 최상위 categories·specials·bosses·quips·quipFallback 을 그대로 쓴다.
   - kid(자녀): roles.kid 가 같은 키들을 덮어쓰고, fever 는 두 역할이 공유한다.
   - 역할 선택은 settings.mentalRole 에 저장되고, 기록의 deckId 는 dad="stress-defense" · kid="stress-defense-kid" 로 나뉜다. */
const MENTAL_ROLE_IDS = ["dad", "kid"];

function normalizeMentalRole(role) {
  return MENTAL_ROLE_IDS.indexOf(role) !== -1 ? role : "dad";
}

function mentalRoleConfig(role) {
  const base = app.data && app.data.stress ? app.data.stress : null;
  if (!base) return null;
  const r = normalizeMentalRole(role || app.mentalRole);
  const roles = base.roles || {};
  const meta = roles[r] || roles.dad || {};
  return Object.assign({}, base, meta);
}

function stressPool() {
  const cfg = mentalRoleConfig();
  if (!cfg) return [];
  const pool = [];
  (cfg.categories || []).forEach(function (c) {
    (c.words || []).forEach(function (w) { pool.push(w); });
  });
  app.custom.stressWords.forEach(function (it) { pool.push(it.text); });
  return pool;
}

/* ---------------- 멘탈 방어전 스테이지 (003-5: 5단계 + 무한 모드) ---------------- */

function currentMentalStageId(role) {
  const r = normalizeMentalRole(role || app.mentalRole);
  return Storage.selectedMentalStage(app.settings, r);
}

function saveMentalStageSelection(stageId) {
  const role = normalizeMentalRole(app.mentalRole);
  const id = Storage.normalizeMentalStage(stageId);
  const next = Object.assign({ dad: "lv1", kid: "lv1" }, app.settings.mentalStage || {});
  next[role] = id;
  app.settings = Storage.saveSettings({ mentalStage: next });
  return id;
}

/** 스테이지 시작: 해금된 단계만 허용, 선택을 저장하고 mentalDefense.start(stageId) */
function startMentalStage(stageId) {
  const role = normalizeMentalRole(app.mentalRole);
  const id = Storage.normalizeMentalStage(stageId);
  if (!Storage.isMentalStageUnlocked(app.settings, role, id)) return false;
  saveMentalStageSelection(id);
  hideResult();
  if (app.mental) app.mental.start(id);
  updateChips(null);
  return true;
}

function deckListFor(mode) {
  if (mode === "short") {
    return shortDecks().map(function (d) {
      return { id: d.deckId, label: d.title + " (" + d.deckId + ")" };
    });
  }
  if (mode === "word") {
    return wordDecks().map(function (d) {
      return { id: d.deckId, label: (d.emoji ? d.emoji + " " : "") + d.title + " (" + d.deckId + ")" };
    });
  }
  if (mode === "long") {
    return longDecks().map(function (d) {
      return { id: d.deckId, label: d.title + " · " + (d.author || "") + " (" + d.deckId + ")" };
    });
  }
  return [];
}

function rebuildDeckSelect() {
  const list = deckListFor(app.mode);
  if (app.mode === "mental" || !list.length) {
    deckSelect.hidden = true;
    return;
  }
  deckSelect.hidden = false;
  deckSelect.textContent = "";
  list.forEach(function (o) {
    const opt = document.createElement("option");
    opt.value = o.id;
    opt.textContent = o.label;
    deckSelect.appendChild(opt);
  });
  if (!list.some(function (o) { return o.id === app.variant[app.mode]; })) {
    app.variant[app.mode] = list[0].id;
  }
  deckSelect.value = app.variant[app.mode];
}

/* ---------------- 테마 / 사운드 / HUD 설정 ---------------- */

function effectiveTheme() {
  const attr = html.getAttribute("data-theme");
  if (attr === "light" || attr === "dark") return attr;
  try {
    if (globalThis.matchMedia && globalThis.matchMedia("(prefers-color-scheme: light)").matches) return "light";
  } catch (e) { /* noop */ }
  return "dark";
}

function applyTheme(theme) {
  if (theme === "light" || theme === "dark") html.setAttribute("data-theme", theme);
  else html.removeAttribute("data-theme");
  const eff = effectiveTheme();
  themeBtn.setAttribute("aria-pressed", String(eff === "light"));
  themeBtn.textContent = eff === "light" ? "☀️ 라이트" : "🌙 다크";
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.setAttribute("content", eff === "light" ? "#faf6f0" : "#141821");
  if (app.mental) app.mental.refreshTheme();
}

function applySoundUI(mode) {
  soundBtns.forEach(function (b) {
    b.setAttribute("aria-pressed", String(b.dataset.sound === mode));
  });
}

function applyHudUI(style) {
  hudBtns.forEach(function (b) {
    b.setAttribute("aria-pressed", String(b.dataset.hud === style));
  });
  hud.setStyle(style);
}

/* ---------------- 가상 키보드 색상 테마 ---------------- */

function normalizeKbTheme(theme) {
  const list = Storage.KEYBOARD_THEMES || ["amber", "emerald", "sky", "rose", "cream"];
  return list.indexOf(theme) !== -1 ? theme : "amber";
}

function applyKbTheme(theme) {
  const t = normalizeKbTheme(theme);
  if (kbWrap) kbWrap.setAttribute("data-kb-theme", t);
  kbThemeBtns.forEach(function (b) {
    b.setAttribute("aria-pressed", String(b.dataset.kbTheme === t));
  });
  return t;
}

/* ---------------- 타자 렌더링 ---------------- */

function makeCaret() {
  const c = document.createElement("span");
  c.className = "caret";
  return c;
}

function renderCharsInto(container, target, committed, composing, status) {
  container.textContent = "";
  // 003-6: 초기 로딩 스켈레톤(aria-busy)은 첫 렌더로 교체되면서 해제
  if (container.removeAttribute) container.removeAttribute("aria-busy");
  const comp = composing || "";
  const caretPos = Math.min(target.length, committed.length + comp.length);
  for (let i = 0; i < target.length; i++) {
    if (i === caretPos) container.appendChild(makeCaret());
    const span = document.createElement("span");
    if (i < committed.length) {
      span.className = status[i] === "wrong" ? "ch-wrong" : "ch-ok";
      span.textContent = target[i];
    } else if (i < committed.length + comp.length) {
      span.className = "ch-composing";
      span.textContent = comp[i - committed.length];
    } else {
      span.className = "ch-pending";
      span.textContent = target[i];
    }
    container.appendChild(span);
  }
  if (caretPos >= target.length) container.appendChild(makeCaret());
}

function renderPoem(snap, deck) {
  poemBox.textContent = "";
  const si = snap.segIndex;
  const total = deck.lines.length;
  // 003-5: 본문 박스에는 현재 줄 + 다음 2줄(최대 3줄)만 보여 준다. 남은 줄 수는 박스 바깥(poemMore)에 표시.
  const end = Math.min(total, si + 3);
  for (let i = si; i < end; i++) {
    const lineEl = document.createElement("div");
    if (i === si) {
      lineEl.className = "poem-line active" + (snap.ready && !snap.finished ? " ready" : "");
      renderCharsInto(lineEl, snap.target, snap.committed, snap.composing, snap.status);
    } else {
      lineEl.className = "poem-line next";
      lineEl.textContent = deck.lines[i];
    }
    poemBox.appendChild(lineEl);
  }
  const beyond = total - (si + 3);
  if (poemMore) {
    poemMore.hidden = beyond <= 0;
    poemMore.textContent = beyond > 0 ? "… 외 " + beyond + "줄" : "";
  }
}

function renderWordQueue(snap) {
  wordQueue.textContent = "";
  const segs = app.wordQueue || [];
  segs.forEach(function (w, i) {
    const sp = document.createElement("span");
    sp.textContent = w;
    if (i < snap.segIndex) sp.className = "done";
    else if (i === snap.segIndex) sp.className = "current";
    wordQueue.appendChild(sp);
  });
}

function updateChips(snap) {
  deckChips.textContent = "";
  if (!app.data || app.mode === "mental") {
    const role = normalizeMentalRole(app.mentalRole);
    const sid = currentMentalStageId(role);
    const stage = getMentalStage(sid);
    const roleTag = role === "kid" ? "🎒 자녀" : "👨 40대 가장";
    deckChips.appendChild(makeChip("deckId: " + Storage.mentalDeckId(role, sid) + " · 🛡️ 멘탈 방어전", "amber"));
    deckChips.appendChild(makeChip("스트레스 단어 " + stressPool().length + "개"));
    deckChips.appendChild(makeChip("단계: " + stage.label));
    deckChips.appendChild(makeChip(roleTag, "", "현재 멘탈 방어전 역할"));
    return;
  }
  if (!app.current) return;
  const deck = app.current.deck;
  const si = snap ? snap.segIndex : 0;

  if (app.mode === "short") {
    const total = app.engine ? app.engine.segments.length : app.current.total;
    const idx = Math.min(total, si + 1);
    const item = app.current.items && app.current.items[si] ? app.current.items[si] : app.current.item;
    deckChips.appendChild(makeChip("deckId: " + deck.deckId + " · " + deck.title, "amber"));
    deckChips.appendChild(makeChip("문장 " + idx + " / " + total));
    deckChips.appendChild(makeChip((item && item.category) || "일상"));
  } else if (app.mode === "word") {
    const total = app.engine ? app.engine.segments.length : app.current.total;
    deckChips.appendChild(makeChip("deckId: " + deck.deckId + " · " + (deck.emoji ? deck.emoji + " " : "") + deck.title, "amber"));
    deckChips.appendChild(makeChip("낱말 " + Math.min(total, si + 1) + " / " + total));
  } else if (app.mode === "long") {
    const total = deck.lines.length;
    deckChips.appendChild(makeChip("deckId: " + deck.deckId + " · " + deck.title + (deck.author ? " (" + deck.author + ")" : ""), "amber"));
    deckChips.appendChild(makeChip("줄 " + Math.min(total, si + 1) + " / " + total + " · 남은 " + Math.max(0, total - si - 1) + "줄"));
    deckChips.appendChild(makeChip(deck.licenseNote || "저작권 안전 텍스트", "", (deck.sourceRef || "") + (deck.checkedAt ? " · 확인일 " + deck.checkedAt : "")));
  }
}

function renderTyping(snap) {
  if (app.mode === "mental" || !snap) return;

  const ready = !!snap.ready && !snap.finished;
  const isLastSegment = snap.segIndex >= snap.segmentsCount - 1;
  const hasWrong = (snap.wrongCount || 0) > 0;
  const atEnd = !!snap.atEnd;
  typingPanel.classList.toggle("is-ready", ready);
  typingHint.classList.toggle("ready", ready);
  typingTarget.classList.toggle("done-target", ready);
  poemBox.classList.toggle("done-target", ready);

  if (app.mode === "short") {
    typingTarget.hidden = false;
    poemBox.hidden = true;
    if (poemMore) poemMore.hidden = true;
    wordQueue.hidden = true;
    typingTarget.classList.remove("word-target");
    renderCharsInto(typingTarget, snap.target, snap.committed, snap.composing, snap.status);
    typingHint.textContent = ready
      ? (isLastSegment
          ? "문장 " + snap.segmentsCount + " / " + snap.segmentsCount + " 완료! Space 또는 Enter로 결과 보기"
          : "문장 " + (snap.segIndex + 1) + " / " + snap.segmentsCount + " 완료! Space 또는 Enter로 다음 문장")
      : hasWrong
        ? (atEnd
            ? "빨간 글자가 있어요. Backspace로 고치거나 Space 또는 Enter로 다음 문장"
            : "빨간 글자가 있어요. Backspace로 고치거나 Enter로 다음 문장")
        : "문장 " + (snap.segIndex + 1) + " / " + snap.segmentsCount + " · 끝까지 치면 완료! Space 또는 Enter로 다음";
  } else if (app.mode === "word") {
    typingTarget.hidden = false;
    poemBox.hidden = true;
    if (poemMore) poemMore.hidden = true;
    wordQueue.hidden = false;
    typingTarget.classList.add("word-target");
    renderCharsInto(typingTarget, snap.target, snap.committed, snap.composing, snap.status);
    renderWordQueue(snap);
    typingHint.textContent = ready
      ? (isLastSegment
          ? "낱말 " + snap.segmentsCount + " / " + snap.segmentsCount + " 완료! Space 또는 Enter로 결과 보기"
          : "낱말 " + (snap.segIndex + 1) + " / " + snap.segmentsCount + " 완료! Space 또는 Enter로 다음 낱말")
      : hasWrong
        ? "빨간 글자가 있어요. Backspace로 고치거나 Space 또는 Enter로 다음 낱말"
        : "낱말 " + (snap.segIndex + 1) + " / " + snap.segmentsCount + " · 끝까지 치면 완료! Space 또는 Enter로 다음 낱말";
  } else if (app.mode === "long") {
    typingTarget.hidden = true;
    poemBox.hidden = false;
    wordQueue.hidden = true;
    renderPoem(snap, app.current.deck);
    typingHint.textContent = ready
      ? (isLastSegment
          ? "줄 " + snap.segmentsCount + " / " + snap.segmentsCount + " 완료! Space 또는 Enter로 결과 보기"
          : "줄 " + (snap.segIndex + 1) + " / " + snap.segmentsCount + " 완료! Space 또는 Enter로 다음 줄")
      : hasWrong
        ? (atEnd
            ? "빨간 글자가 있어요. Backspace로 고치거나 Space 또는 Enter로 다음 줄"
            : "빨간 글자가 있어요. Backspace로 고치거나 Enter로 다음 줄")
        : "줄 " + (snap.segIndex + 1) + " / " + snap.segmentsCount + " · 끝까지 치면 완료! Space 또는 Enter로 다음 줄";
  }
  // 003-7: 판이 끝난 뒤에는 지나간 진행 안내 대신 결과 안내를 보여 준다
  if (snap.finished) {
    typingHint.textContent = "완료! 결과 카드를 확인하세요";
    typingHint.classList.add("ready");
  }
  typingHint.classList.toggle("warn", hasWrong && !ready);
  // 003-7: 장문 '다음 줄 ⏭' 버튼은 마지막 줄에서는 누를 수 없다 (다음 작품은 '다음 작품 ⏭' 버튼)
  if (skipBtn) {
    const lastLine = app.mode === "long" && (isLastSegment || !!snap.finished);
    skipBtn.disabled = lastLine;
    skipBtn.setAttribute("aria-disabled", String(lastLine));
  }
  updateChips(snap);
}

/* ---------------- 엔진 생성 / 이벤트 ---------------- */

function handleEngineUpdate(snap) {
  renderTyping(snap);
  hud.update({ cpm: snap.cpm, accuracy: snap.accuracy, errors: snap.errors, combo: snap.combo });
}

function createTypingEngine(segments, meta) {
  hideResult();
  app.engineMeta = meta;
  clearImeTail();
  composer.reset("");
  if (typeInput) typeInput.value = "";
  typingHint.classList.remove("ready", "warn");
  typingPanel.classList.remove("is-ready");
  typingTarget.classList.remove("done-target");
  poemBox.classList.remove("done-target");
  app.engine = new TypingEngine({
    input: typeInput,
    segments: segments,
    ignoreLeadingSpace: !!meta.ignoreLeadingSpace,
    onUpdate: handleEngineUpdate,
    onSegmentStart: function (index) {
      composer.reset("");
      if (app.current && app.current.items && typeof index === "number") {
        app.current.index = index;
        app.current.item = app.current.items[index];
      }
    },
    onComplete: handleTypingComplete
  });
}

function loadShortDeck() {
  hideResult();
  const decks = shortDecks();
  if (!decks.length) return;
  let deck = decks.find(function (d) { return d.deckId === app.variant.short; }) || decks[0];
  app.variant.short = deck.deckId;
  // 판마다 순서를 섞어 고정 순서 암기를 막는다(카테고리 분할 덱·전체 덱·커스텀 덱 모두).
  const items = shuffle(deck.items);
  if (!items.length) return;
  app.shortIndex = 0;
  app.current = { deck: deck, items: items, item: items[0], index: 0, total: items.length };
  // 단문 연습은 선택한 덱의 모든 문장을 한 판으로 진행한다 — 마지막 문장까지 끝내야 결과 카드가 뜬다.
  // (카테고리 분할 덱은 2~4문장이라 곰바로 결과 카드에 도달한다.)
  createTypingEngine(items.map(function (it) { return it.text; }), {
    mode: "short",
    deckId: deck.deckId,
    isCustomDeck: !!deck.isCustom,
    ignoreLeadingSpace: true
  });
  updateChips(app.engine.snapshot());
  rebuildDeckSelect();
  focusTypingInputSoon();
}

function loadWordRound(sameOrder) {
  hideResult();
  const decks = wordDecks();
  if (!decks.length) return;
  let deck = decks.find(function (d) { return d.deckId === app.variant.word; }) || decks[0];
  app.variant.word = deck.deckId;
  if (!deck.items.length) return;
  if (!app.wordQueue || sameOrder !== true || app.wordQueueDeck !== deck.deckId) {
    app.wordQueue = shuffle(deck.items);
    app.wordQueueDeck = deck.deckId;
  }
  app.current = { deck: deck, total: app.wordQueue.length };
  createTypingEngine(app.wordQueue, {
    mode: "word",
    deckId: deck.deckId,
    isCustomDeck: !!deck.isCustom,
    ignoreLeadingSpace: true
  });
  updateChips(app.engine.snapshot());
  rebuildDeckSelect();
  focusTypingInputSoon();
}

function loadLongDeck() {
  hideResult();
  const decks = longDecks();
  if (!decks.length) return;
  let deck = decks.find(function (d) { return d.deckId === app.variant.long; }) || decks[0];
  app.variant.long = deck.deckId;
  app.current = { deck: deck, total: deck.lines.length };
  createTypingEngine(deck.lines, {
    mode: "long",
    deckId: deck.deckId,
    isCustomDeck: false,
    ignoreLeadingSpace: true
  });
  updateChips(app.engine.snapshot());
  rebuildDeckSelect();
  focusTypingInputSoon();
}

function setTypingFocus(on) {
  if (typingPanel && typingPanel.classList) typingPanel.classList.toggle("is-focused", !!on);
}

function focusTypingInput() {
  if (!typeInput) return;
  try {
    typeInput.focus({ preventScroll: true });
  } catch (e) {
    typeInput.focus();
  }
  setTypingFocus(true);
}

function focusTypingInputSoon() {
  if (app.mode === "mental") return;
  if (isCoarsePointer()) return; // 모바일은 화면을 탭할 때 OS 키보드가 열린다
  globalThis.setTimeout(function () {
    focusTypingInput();
  }, 0);
}

/* ---------------- 결과 카드 ---------------- */

function formatDelta(current, base, suffix, digits) {
  if (base == null) return { text: "첫 기록", cls: "flat" };
  const diff = digits ? Number((current - base).toFixed(digits)) : Math.round(current - base);
  const sign = diff > 0 ? "+" : "";
  return { text: "직전 대비 " + sign + diff + suffix, cls: diff > 0 ? "" : diff < 0 ? "down" : "flat" };
}

function metricEl(label, value, deltaText, deltaClass) {
  const box = document.createElement("div");
  box.className = "result-metric";
  const k = document.createElement("div");
  k.className = "k";
  k.textContent = label;
  const v = document.createElement("div");
  v.className = "v";
  v.textContent = value;
  const d = document.createElement("div");
  d.className = "d" + (deltaClass ? " " + deltaClass : "");
  d.textContent = deltaText;
  box.appendChild(k);
  box.appendChild(v);
  box.appendChild(d);
  return box;
}

/* ---------------- 다음 덱 안내 ----------------
   덱 완료 → 결과 카드 → Enter/버튼으로 다음 덱 이어서 → 다시 결과 카드 흐름을
   한눈에 보이도록 "다음에 이어질 덱"과 그 이름을 결과 카드에 표시한다. */
function nextDeckInfo(mode) {
  const decks = mode === "short" ? shortDecks() : mode === "word" ? wordDecks() : mode === "long" ? longDecks() : [];
  if (!decks.length) return null;
  const cur = app.variant[mode];
  const i = decks.findIndex(function (d) { return d.deckId === cur; });
  const next = decks[(i + 1 + decks.length) % decks.length] || decks[0];
  const baseName = (next.emoji ? next.emoji + " " : "") + next.title;
  const name = mode === "long" ? baseName + (next.author ? " (" + next.author + ")" : "") : baseName;
  const count = next.items ? next.items.length : (next.lines ? next.lines.length : 0);
  return {
    deckId: next.deckId,
    name: name,
    count: count,
    deckCount: decks.length,
    same: decks.length === 1 || next.deckId === cur
  };
}

function setResultNextGuidance(mode) {
  const info = nextDeckInfo(mode);
  if (mode === "mental") {
    nextBtn.textContent = "한 판 더";
    if (resultNextHint) resultNextHint.textContent = "Enter 또는 [다시 도전]으로 한 판 더 도전해요.";
    return;
  }
  const unit = mode === "short" ? "단문 덱" : mode === "word" ? "낱말 덱" : "작품";
  const itemUnit = mode === "short" ? "문장" : mode === "word" ? "낱말" : "줄";
  if (!info) {
    nextBtn.textContent = "다음 " + unit;
    if (resultNextHint) resultNextHint.textContent = "";
    return;
  }
  if (info.same) {
    nextBtn.textContent = unit + " 다시 하기";
    if (resultNextHint) {
      resultNextHint.textContent = mode === "short" && info.deckCount === 1
        ? "Enter로 같은 단문 덱(" + info.name + ")을 처음부터 다시 시작해요 · 지금은 단문 덱이 이 1개뿐이에요."
        : "Enter로 같은 " + unit + "(" + info.name + ")을 처음부터 다시 시작해요.";
    }
    return;
  }
  nextBtn.textContent = "다음 " + unit + ": " + info.name + " ▶";
  if (resultNextHint) {
    resultNextHint.textContent = "Enter로 다음 " + unit + " " + info.name +
      (info.count ? " (" + itemUnit + " " + info.count + "개)" : "") + " 이어서";
  }
}

function renderResultCard(meta, res, saved) {
  resultTitle.textContent = meta.title;
  resultSub.textContent = meta.sub;
  resultGrid.textContent = "";

  let cpmDelta;
  if (saved.prevCpm == null) {
    cpmDelta = { text: "첫 기록!", cls: "" };
  } else if (saved.isBest) {
    cpmDelta = { text: "🏆 신기록! (이전 최고 " + saved.prevBestCpm + ")", cls: "" };
  } else {
    const diff = res.cpm - saved.bestCpm;
    cpmDelta = { text: "최고 대비 " + (diff > 0 ? "+" : "") + diff, cls: diff < 0 ? "down" : "flat" };
  }
  const accDelta = formatDelta(res.accuracy, saved.prevAccuracy, "%p", 1);

  resultGrid.appendChild(metricEl("타수 (자소/분)", String(res.cpm), cpmDelta.text, cpmDelta.cls));
  resultGrid.appendChild(metricEl("정확도", res.accuracy.toFixed(1) + "%", accDelta.text, accDelta.cls));
  resultGrid.appendChild(metricEl("오타", String(res.errorCount), "최초 오타 1회 기준", "flat"));
  resultGrid.appendChild(metricEl("최고 콤보", String(res.maxCombo), "연속 정타", "flat"));

  // 버튼 구성 + 다음 덱 안내
  nextBtn.hidden = meta.mode === "mental";
  if (resultNextHint) resultNextHint.hidden = false;
  setResultNextGuidance(meta.mode);
  retryBtn.textContent = "다시 도전";

  // 003-5: 인증 카드 닉네임 입력/버튼 상태 동기화
  if (certNickname) certNickname.value = app.settings.certNickname || "";
  if (certSaveBtn) certSaveBtn.hidden = false;

  // 003-5: 멘탈 방어전 클리어 → [다음 Lv.N 도전] / [무한 모드 도전] 버튼
  if (resultNextStageBtn) {
    const nextStageId = meta.mode === "mental" && res.cleared && meta.stage ? Storage.nextMentalStage(meta.stage) : null;
    if (nextStageId) {
      const nstage = getMentalStage(nextStageId);
      resultNextStageBtn.hidden = false;
      resultNextStageBtn.dataset.stage = nextStageId;
      resultNextStageBtn.textContent = nstage.endless ? "무한 모드 도전 ▶" : "다음 Lv." + nstage.num + " 도전 ▶";
    } else {
      resultNextStageBtn.hidden = true;
      resultNextStageBtn.dataset.stage = "";
      resultNextStageBtn.textContent = "";
    }
  }
  if (meta.mode === "mental") {
    const stage = getMentalStage(meta.stage || "lv1");
    const badge = meta.badge ? " · 배지: " + meta.badge : "";
    const base = "도달 단계: " + stage.label + badge + ".";
    if (resultNextHint) {
      if (resultNextStageBtn && !resultNextStageBtn.hidden) {
        resultNextHint.textContent = base + " Enter 또는 [" + resultNextStageBtn.textContent.replace(" ▶", "") + "]로 이어서 도전해요.";
      } else if (stage.endless) {
        resultNextHint.textContent = base + " Enter 또는 [다시 도전]으로 무한 모드에 한 번 더 도전해요.";
      } else {
        resultNextHint.textContent = base + " Enter 또는 [다시 도전]으로 같은 단계에 다시 도전해요.";
      }
    }
  }

  // Web Share API 를 지원하는 브라우저(모바일 Safari/Chrome 등)에서만 공유 버튼을 보여 준다.
  if (shareBtn) {
    const nav = globalThis.navigator;
    shareBtn.hidden = !(nav && typeof nav.share === "function");
  }

  resultCard.hidden = false;
  resultAd.hidden = false;
  resultShownAt = Date.now();

  // 003-7: 결과 카드가 열린 순간 화면에 확실히 들어오고 눈에 띄게
  //  - block: "start" — 3줄 본문·가상 키보드 아래에 밀려 있어도 카드 제목·지표부터 화면 위쪽에 맞춘다
  //  - is-fresh — 열린 뒤 1.4초 동안 테두리·글로우 강조
  if (resultCard.classList) {
    resultCard.classList.remove("is-fresh");
    resultCard.classList.add("is-fresh");
    globalThis.clearTimeout(resultFreshTimer);
    resultFreshTimer = globalThis.setTimeout(function () {
      resultCard.classList.remove("is-fresh");
    }, 1400);
  }

  if (meta.mode !== "mental") {
    try {
      resultCard.scrollIntoView({ behavior: "smooth", block: "start" });
    } catch (e) { /* noop */ }
  }
}

function hideResult() {
  resultCard.hidden = true;
  resultAd.hidden = true;
  if (resultCard.classList) resultCard.classList.remove("is-fresh");
}

/* ---------------- 🖼️ 인증 카드 이미지(PNG) 저장·공유 (003-5) ----------------
   - 외부 라이브러리·CDN·DB 없이 순수 HTML5 <canvas>(certCard.js)로 브라우저 안에서 100% 로컬 생성.
   - 모바일에서 navigator.share({files}) 를 지원하면 공유 시트, 아니면 PNG 자동 다운로드로 폴백. */

function buildCertModelForLast() {
  const last = app.lastResult;
  if (!last) return null;
  const typed = certNickname && typeof certNickname.value === "string" ? certNickname.value : null;
  return CertCard.buildCertModel({
    mode: last.meta.mode,
    role: normalizeMentalRole(app.mentalRole),
    theme: effectiveTheme(),
    nickname: typed != null ? typed : (app.settings.certNickname || ""),
    date: new Date(),
    meta: last.meta,
    res: last.res
  });
}

function downloadCertCanvas(canvas, filename, model) {
  let dataUrl = "";
  try {
    if (canvas && typeof canvas.toDataURL === "function") dataUrl = canvas.toDataURL("image/png");
  } catch (e) { dataUrl = ""; }
  app.lastCertDelivery = { filename: filename, method: "download", hasDataUrl: !!dataUrl };
  try {
    const a = document.createElement("a");
    a.href = dataUrl || "";
    a.download = filename;
    a.rel = "noopener";
    document.body.appendChild(a);
    if (typeof a.click === "function") a.click();
    document.body.removeChild(a);
  } catch (e) { /* noop */ }
  toast("🖼️ 인증 카드 PNG를 저장했어요!");
  Sound.playUiTick();
}

/** 인증 카드 PNG 생성 → (모바일 파일 공유 가능 시 공유 시트) → 아니면 자동 다운로드 */
function saveCertCard() {
  const model = buildCertModelForLast();
  if (!model) return null;
  const filename = CertCard.certCardFilename(model);
  let canvas = null;
  try {
    canvas = CertCard.renderCertCardCanvas(model, document);
  } catch (e) {
    canvas = null;
  }
  app.lastCert = { model: model, filename: filename, canvas: canvas };
  const nav = globalThis.navigator;
  const canShareFn = !!(nav && typeof nav.share === "function");
  const hasToBlob = !!(canvas && typeof canvas.toBlob === "function");
  if (canShareFn && hasToBlob) {
    try {
      canvas.toBlob(function (blob) {
        if (!blob) { downloadCertCanvas(canvas, filename, model); return; }
        let file = null;
        try {
          file = typeof File === "function" ? new File([blob], filename, { type: "image/png" }) : null;
        } catch (e) { file = null; }
        const shareable = !!file && (typeof nav.canShare !== "function" || nav.canShare({ files: [file] }));
        if (shareable) {
          app.lastCertDelivery = { filename: filename, method: "share" };
          try {
            const p = nav.share({ files: [file], title: "일단 눌러보는 타자 인증 카드", text: "일단 눌러보는 타자 — " + model.badgeText + " · " + model.headline });
            if (p && typeof p.catch === "function") p.catch(function () { downloadCertCanvas(canvas, filename, model); });
          } catch (e) {
            downloadCertCanvas(canvas, filename, model);
          }
        } else {
          downloadCertCanvas(canvas, filename, model);
        }
      }, "image/png");
      return model;
    } catch (e) { /* 아래 다운로드 폴백 */ }
  }
  downloadCertCanvas(canvas, filename, model);
  return model;
}

function recordAndShow(meta, res) {
  const saved = Storage.addRecord({
    mode: meta.mode,
    deckId: meta.deckId,
    cpm: res.cpm,
    accuracy: res.accuracy,
    errorCount: res.errorCount,
    streak: res.maxCombo,
    sessionDuration: res.sessionDuration,
    isCustomDeck: !!meta.isCustomDeck,
    charErrors: res.charErrors,
    score: typeof res.score === "number" ? res.score : undefined,
    stage: typeof meta.stage === "string" ? meta.stage : undefined,
    destroyed: typeof res.destroyed === "number" ? res.destroyed : undefined,
    badge: typeof meta.badge === "string" ? meta.badge : undefined,
    wave: typeof res.wave === "number" ? res.wave : undefined
  });
  app.lastResult = { meta: meta, res: res, saved: saved };
  renderResultCard(meta, res, saved);
}

function handleTypingComplete(res) {
  if (app.mode === "mental" || !app.current) return;
  const deck = app.current.deck;
  let meta;
  if (app.mode === "short") {
    meta = {
      mode: "short",
      deckId: deck.deckId,
      isCustomDeck: !!deck.isCustom,
      title: "단문 완료 · " + deck.title,
      sub: "deckId: " + deck.deckId + " · 문장 " + app.engine.segments.length + " / " + app.engine.segments.length + " 모두 완료"
    };
  } else if (app.mode === "word") {
    meta = {
      mode: "word",
      deckId: deck.deckId,
      isCustomDeck: !!deck.isCustom,
      title: "낱말 완료 · " + (deck.emoji ? deck.emoji + " " : "") + deck.title,
      sub: "deckId: " + deck.deckId + " · 낱말 " + app.engine.segments.length + "개 모두 완료"
    };
  } else {
    meta = {
      mode: "long",
      deckId: deck.deckId,
      isCustomDeck: false,
      deckTitle: deck.title,
      author: deck.author || "",
      licenseNote: deck.licenseNote || "",
      title: "장문 완료 · " + deck.title,
      sub: "deckId: " + deck.deckId + " · " + (deck.author || "") + (deck.licenseNote ? " · " + deck.licenseNote : "")
    };
  }
  app.engineMeta = meta;
  recordAndShow(meta, res);
}

/* ---------------- 모드 전환 ---------------- */

function switchMode(mode) {
  if (app.mode === "mental" && mode !== "mental" && app.mental) app.mental.stop();
  app.mode = mode;
  modeTabs.forEach(function (t) {
    t.setAttribute("aria-pressed", String(t.dataset.mode === mode));
  });
  typingPanel.hidden = mode === "mental";
  typingPanel.classList.remove("is-ready");
  mentalPanel.hidden = mode !== "mental";
  if (mode !== "mental") setMentalRulesOpen(false);
  typingHint.classList.remove("ready", "warn");
  typingTarget.classList.remove("done-target");
  poemBox.classList.remove("done-target");
  hideResult();
  rebuildDeckSelect();
  skipBtn.hidden = mode === "mental";
  skipBtn.textContent = mode === "short" ? "다음 문장 ⏭" : mode === "word" ? "다음 낱말 ⏭" : "다음 줄 ⏭";
  skipBtn.disabled = false;
  skipBtn.setAttribute("aria-disabled", "false");
  // 003-7: 장문 전용 '다음 작품 ⏭' 버튼 (몇 번째 줄이든 바로 다음 장문 덱의 첫 줄로 이동)
  if (skipWorkBtn) {
    skipWorkBtn.hidden = mode !== "long";
    skipWorkBtn.textContent = "다음 작품 ⏭";
  }

  if (mode === "short") {
    loadShortDeck();
  } else if (mode === "word") {
    loadWordRound();
  } else if (mode === "long") {
    loadLongDeck();
  } else if (mode === "mental") {
    resetMentalView();
  }
}

/* ---------------- 멘탈 방어전 ---------------- */

const DEFAULT_MENTAL_INTRO_LEAD =
  "스트레스 단어를 따라 치고 Enter/Space로 펑! — 단계를 골라 시작!";
const DEFAULT_MENTAL_INTRO_DESC =
  "위에서 떨어지는 스트레스 단어를 그대로 따라 치면 앰버·골드 조준선이 번쩍! " +
  "그때 Enter 또는 Space 를 누르면 펑! 하고 터져요. " +
  "20개를 날리면 스트레스 지수가 0%가 되고, 목숨은 3개 — 바닥에 닿으면 하나씩 줄어요. " +
  "5콤보를 이어 가면 6초간 ×3 점수의 🔥 FEVER TIME! " +
  "가끔 반짝이는 특수 아이템(❄ 칼퇴 = 슬로우, 💥 연차 = 전체 소거, 💚 보너스 = 목숨+1·스트레스-15%p)과 " +
  "HP 2~3의 보스 단어가 내려오고, 바닥에 가까워진 단어는 DANGER 로 흔들려요. 목숨 1개가 되면 화면이 붉게 맥동합니다.";

/** 특수 아이템 한 줄 설명 (003-6 ? 규칙 패널) */
function mentalSpecialDesc(sp) {
  const icon = sp.icon ? sp.icon + " " : "";
  if (sp.type === "slow") {
    const pct = Math.round((typeof sp.speedFactor === "number" ? sp.speedFactor : 0.35) * 100);
    const sec = Math.round((typeof sp.durationMs === "number" ? sp.durationMs : 5000) / 100) / 10;
    return icon + sp.word + " — 모든 단어를 " + pct + "% 속도로 " + sec + "초간 슬로우";
  }
  if (sp.type === "nuke") {
    return icon + sp.word + " — 화면의 모든 스트레스 단어를 동시에 소거 (단어당 스트레스 -" + (sp.stressPerWord || 5) + "%p)";
  }
  if (sp.type === "heal") {
    return icon + sp.word + " — 목숨 +" + (sp.heal || 1) + " (최대 3) · 스트레스 -" + (sp.stressDrop || 15) + "%p";
  }
  return icon + (sp.label || sp.word);
}

/** 003-6: 인트로에서 분리한 상세 규칙을 ? 규칙 패널에 역할별로 채운다 */
function renderMentalRules() {
  if (!mdRulesBody) return;
  mdRulesBody.textContent = "";
  const role = normalizeMentalRole(app.mentalRole);
  const cfg = mentalRoleConfig(role) || {};
  const roleName = role === "kid" ? "자녀" : "40대 가장";
  const sections = [];

  sections.push({
    title: "기본 규칙 (" + roleName + ")",
    items: [cfg.introDesc || DEFAULT_MENTAL_INTRO_DESC]
  });

  const fever = cfg.fever || {};
  const fThreshold = fever.threshold || 5;
  const fSec = Math.round((fever.durationMs || 6000) / 100) / 10;
  const fMax = Math.round((fever.maxMs || 10000) / 100) / 10;
  const fMul = fever.multiplier || 3;
  const fExt = Math.round((fever.extendMs || 1500) / 100) / 10;
  sections.push({
    title: "🔥 FEVER TIME",
    items: [
      fThreshold + "콤보를 이어 가면 " + fSec + "초간 점수 ×" + fMul + " (격파할 때마다 +" + fExt +
      "초, 최대 " + fMax + "초). 실패·놓침으로 콤보가 끊기면 종료돼요."
    ]
  });

  const specials = cfg.specials || [];
  const specialItems = specials.map(mentalSpecialDesc);
  specialItems.push("일반 격파 4번마다 다음 생성이 특수 아이템으로 바뀌고 화면에 하나만 나와요. 놓쳐도 벌점은 없어요.");
  sections.push({ title: "✨ 특수 아이템", items: specialItems });

  const bosses = cfg.bosses || [];
  if (bosses.length) {
    sections.push({
      title: "👑 보스 단어",
      items: [
        bosses.join(" · "),
        "HP 2~3 — 한 번 맞출 때마다 HP 1씩 깎이고, 마지막 한 방은 스트레스 -12%p · 보너스 점수! 바닥에 닿으면 목숨 -1·스트레스 +8%p."
      ]
    });
  }

  const goodWords = cfg.goodWords || [];
  if (goodWords.length) {
    sections.push({
      title: "🌿 좋은 단어 함정 (Lv.4+)",
      items: [
        goodWords.join(" · "),
        "초록 보호 테두리 — 치면 목숨 -1, 그냥 바닥으로 보내면 +80점이에요."
      ]
    });
  }

  sections.push({
    title: "🌫️ 가림 기믹 (Lv.3+)",
    items: ["안개 40% · 점멸 30% · 뒷글자 30% — 락온하거나 바닥선 72% 아래로 오면 자동으로 선명해져요."]
  });
  sections.push({
    title: "⚡ 페이크 가속 (Lv.4+)",
    items: ["느리게 내려오다가 바닥선 근처에서 한 번 훅 빨라져요."]
  });
  sections.push({
    title: "🪜 스테이지 한 줄 요약",
    items: MENTAL_STAGES.map(function (s) { return s.hint || s.label; })
  });
  sections.push({
    title: "🧭 5단계 + ∞ 무한 모드",
    items: [
      "5단계 + 무한 모드: Lv.1 클리어로 다음 단계가 열리고, Lv.5 클리어 후 ∞ 무한 모드에 도전할 수 있어요. 무한 모드는 20격파마다 웨이브가 올라가고요.",
      "바닥에 가까워진 단어는 DANGER 로 흔들리고, 목숨 1개가 되면 화면이 붉게 맥동해요."
    ]
  });

  sections.forEach(function (sec) {
    const h = document.createElement("h4");
    h.className = "md-rules-sec";
    h.textContent = sec.title;
    mdRulesBody.appendChild(h);
    const ul = document.createElement("ul");
    ul.className = "md-rules-list";
    sec.items.forEach(function (text) {
      const li = document.createElement("li");
      li.textContent = text;
      ul.appendChild(li);
    });
    mdRulesBody.appendChild(ul);
  });
}

/** ? 규칙 패널 열림/닫힘 (003-6) */
function setMentalRulesOpen(open) {
  if (!mdRulesPanel) return;
  const next = !!open;
  mdRulesPanel.hidden = !next;
  if (mdRulesBtn) mdRulesBtn.setAttribute("aria-expanded", String(next));
  if (next) renderMentalRules();
}

function applyMentalRoleUI() {
  const role = normalizeMentalRole(app.mentalRole);
  const cfg = mentalRoleConfig(role) || {};
  if (mentalPanel && mentalPanel.setAttribute) mentalPanel.setAttribute("data-md-role", role);
  mdRoleBtns.forEach(function (b) {
    b.setAttribute("aria-pressed", String(b.dataset.role === role));
  });
  if (mdRoleBadge) mdRoleBadge.textContent = cfg.badge || (role === "kid" ? "🎒 자녀 모드" : "👨 40대 가장 모드");
  if (mdRoleStatus) mdRoleStatus.textContent = cfg.statusText || "";
  if (mdRulesPanel && !mdRulesPanel.hidden) renderMentalRules();
}

/** 멘탈 방어전 입장/역할 변경 시 화면을 인트로 상태로 되돌린다 */
function resetMentalView() {
  hideResult();
  composer.reset("");
  mdInput.value = "";
  if (mdMirror) {
    mdMirror.innerHTML = '<span class="placeholder">단어를 따라 치고 Enter / Space로 펑! 💥</span>';
    if (mdMirror.classList) mdMirror.classList.remove("locked");
  }
  hud.reset();
  applyMentalRoleUI();
  renderMentalOverlay("intro");
  updateChips(null);
  globalThis.requestAnimationFrame(function () {
    if (app.mental) app.mental.resize();
  });
}

/** 역할 전환: 진행 중이던 판은 멈추고 새 역할의 인트로로 돌아간다. 선택은 settings.mentalRole 에 저장. */
function setMentalRole(role) {
  const next = normalizeMentalRole(role);
  if (app.mentalRole === next) return false;
  app.mentalRole = next;
  app.settings = Storage.saveSettings({ mentalRole: next });
  applyMentalRoleUI();
  if (app.mode === "mental") {
    if (app.mental) {
      app.mental.stop();
      app.mental.refreshTheme();
    }
    resetMentalView();
    toast(next === "kid" ? "🎒 자녀 모드로 바뀌었어요!" : "👨 40대 가장 모드로 바뀌었어요!", { placement: "top" });
  }
  Sound.playUiTick();
  focusTypingInputSoon();
  return true;
}

function renderMentalOverlay(state, result) {
  if (!mdOverlay) return;
  mdOverlay.textContent = "";
  if (!state) {
    mdOverlay.hidden = true;
    return;
  }
  mdOverlay.hidden = false;

  const role = normalizeMentalRole(app.mentalRole);
  const cfg = mentalRoleConfig(role) || {};
  const sid = currentMentalStageId(role);
  const stage = getMentalStage(sid);
  const card = document.createElement("div");
  card.className = state === "intro" ? "md-overlay-card is-intro" : "md-overlay-card";
  const title = document.createElement("h3");
  const desc = document.createElement("p");
  desc.className = "md-desc";
  let primaryFocus = null;

  if (state === "intro") {
    title.className = "md-title";
    title.textContent = cfg.introTitle || "🛡️ 멘탈 방어전";
    // 003-6: 인트로는 제목 + 한 줄 안내만. 상세 규칙은 ? 규칙 패널로 분리한다.
    desc.className = "md-desc md-lead";
    desc.textContent = cfg.introLead || DEFAULT_MENTAL_INTRO_LEAD;
  } else if (state === "cleared") {
    title.className = "md-title big";
    title.textContent = cfg.clearedTitle || "오늘 하루, 잘 버텼다!";
    desc.textContent =
      (cfg.clearedLead || "스트레스 0% 달성!") + " [" + stage.label + "] " + ((result && result.badge) || stage.badge || "") +
      " 획득! 점수 " + ((result && result.score) || 0).toLocaleString("ko-KR") + "점 · 격파 " +
      ((result && result.destroyed) || 0) + "개 · 최고 콤보 " + ((result && result.maxCombo) || 0);
  } else {
    title.className = "md-title";
    title.textContent = cfg.overTitle || "오늘은 여기까지…";
    desc.textContent =
      (cfg.overLead || "스트레스가 마음을 다 덮었다.") + " [" + stage.label + "] 점수 " + ((result && result.score) || 0).toLocaleString("ko-KR") + "점 · 격파 " +
      ((result && result.destroyed) || 0) + "개" + (result && result.badge ? " · " + result.badge : "") + ". " + (cfg.overTail || "내일 다시 버텨보자.");
  }

  card.appendChild(title);
  card.appendChild(desc);

  if (state === "intro") {
    // 1) 스테이지 칩 (해금된 단계만 선택 가능 · 잠긴 단계는 🔒 + HTML disabled)
    const stageRow = document.createElement("div");
    stageRow.className = "md-stage-row";
    stageRow.setAttribute("role", "group");
    stageRow.setAttribute("aria-label", "스테이지 선택");
    const stageCap = document.createElement("span");
    stageCap.className = "pref-label";
    stageCap.textContent = "스테이지";
    stageRow.appendChild(stageCap);
    MENTAL_STAGES.forEach(function (s) {
      const unlocked = Storage.isMentalStageUnlocked(app.settings, role, s.id);
      const b = document.createElement("button");
      b.type = "button";
      b.className = "pill-btn md-stage-btn";
      b.dataset.stage = s.id;
      b.setAttribute("aria-pressed", String(s.id === sid));
      b.setAttribute("aria-disabled", String(!unlocked));
      b.setAttribute("data-unlocked", String(unlocked));
      // 003-6: 잠긴 칩은 실제 disabled 속성까지 부여해 키보드 포커스·오클릭을 막는다
      b.disabled = !unlocked;
      if (unlocked) b.removeAttribute("disabled");
      else b.setAttribute("disabled", "");
      b.setAttribute("title", s.hint || s.label);
      b.textContent = (unlocked ? "" : "🔒 ") + s.label;
      b.setAttribute("aria-label", s.label + (unlocked ? " 선택" : " (잠김 — 이전 단계를 클리어하면 열려요)"));
      b.addEventListener("click", function () {
        if (!Storage.isMentalStageUnlocked(app.settings, role, s.id)) {
          toast("🔒 " + s.label + " — 이전 단계를 클리어하면 열려요!", { placement: "top" });
          Sound.playUiTick();
          return;
        }
        saveMentalStageSelection(s.id);
        renderMentalOverlay("intro");
        updateChips(null);
        Sound.playUiTick();
      });
      stageRow.appendChild(b);
    });
    card.appendChild(stageRow);

    // 2) 선택한 스테이지의 한 줄 요약 힌트
    const stageHint = document.createElement("p");
    stageHint.className = "md-stage-hint";
    stageHint.id = "mdStageHint";
    stageHint.setAttribute("role", "status");
    stageHint.setAttribute("aria-live", "polite");
    stageHint.dataset.stage = stage.id;
    stageHint.textContent = stage.hint || getMentalStageHint(stage.id);
    card.appendChild(stageHint);

    // 3) 바로 시작 버튼 — 현재 선택된 스테이지로 시작
    const startRow = document.createElement("div");
    startRow.className = "btn-row md-start-row";
    const startBtn = document.createElement("button");
    startBtn.type = "button";
    startBtn.id = "mdStartBtn";
    startBtn.className = "action-btn primary";
    startBtn.textContent = stage.label + " 시작하기";
    startBtn.addEventListener("click", function () {
      hideResult();
      if (app.mental) app.mental.start(currentMentalStageId());
    });
    startRow.appendChild(startBtn);
    card.appendChild(startRow);
    primaryFocus = startBtn;
  } else {
    const row = document.createElement("div");
    row.className = "btn-row";
    // 다시 도전이 항상 첫 버튼 (기존 흐름 호환) · 다음 단계 버튼은 primary 로 왼쪽에
    const retryStageBtn = document.createElement("button");
    retryStageBtn.type = "button";
    retryStageBtn.className = "action-btn";
    retryStageBtn.textContent = "다시 도전";
    retryStageBtn.addEventListener("click", function () {
      hideResult();
      if (app.mental) app.mental.start(currentMentalStageId());
    });
    row.appendChild(retryStageBtn);
    primaryFocus = retryStageBtn;

    if (state === "cleared") {
      const nextStageId = Storage.nextMentalStage(stage.id);
      if (nextStageId) {
        const ns = getMentalStage(nextStageId);
        const nb = document.createElement("button");
        nb.type = "button";
        nb.id = "mdOverlayNextStageBtn";
        nb.className = "action-btn primary";
        nb.dataset.stage = nextStageId;
        nb.textContent = ns.endless ? "무한 모드 도전" : "다음 " + ns.label + " 도전";
        nb.style.order = "-1";
        nb.addEventListener("click", function () {
          startMentalStage(nextStageId);
        });
        row.appendChild(nb);
        primaryFocus = nb;
      }
    } else {
      const pickBtn = document.createElement("button");
      pickBtn.type = "button";
      pickBtn.className = "action-btn";
      pickBtn.textContent = "스테이지 선택";
      pickBtn.addEventListener("click", function () {
        renderMentalOverlay("intro");
      });
      row.appendChild(pickBtn);
    }
    card.appendChild(row);
  }

  mdOverlay.appendChild(card);

  if (state !== "intro" && primaryFocus) {
    try { primaryFocus.focus({ preventScroll: true }); } catch (e) { /* noop */ }
  }
}

function handleMentalEnd(result) {
  const role = normalizeMentalRole(app.mentalRole);
  const stageId = Storage.normalizeMentalStage(result.stage || currentMentalStageId(role));
  const stage = getMentalStage(stageId);
  const deckId = Storage.mentalDeckId(role, stageId);
  const label = role === "kid" ? "🛡️ 멘탈 방어전 · 자녀" : "🛡️ 멘탈 방어전";
  let badge = typeof result.badge === "string" ? result.badge : "";
  if (result.cleared) {
    // 클리어 → 다음 단계 해금 (선택된 스테이지는 유지 · 다음 단계는 버튼으로 이동)
    app.settings = Storage.recordMentalStageClear(role, stageId);
    if (!badge) badge = stage.graduate ? "🎓 명예 졸업" : (stage.badge || ("잔소리 방어 Lv." + stage.num));
  }
  const statParts = [];
  if (stage.endless) {
    statParts.push("생존 " + Math.round(((result.survivalMs != null ? result.survivalMs : result.sessionDuration) || 0) / 1000) + "초");
    statParts.push("웨이브 " + (result.wave || 1));
    statParts.push("격파 " + (result.destroyed || 0) + "개");
  } else {
    statParts.push("점수 " + (result.score || 0).toLocaleString("ko-KR") + "점");
    statParts.push("격파 " + (result.destroyed || 0) + "개");
    statParts.push("Lv." + (result.level || 1));
  }
  const meta = {
    mode: "mental",
    deckId: deckId,
    stage: stageId,
    stageLabel: stage.label,
    badge: badge,
    isCustomDeck: app.custom.stressWords.length > 0,
    title: result.cleared ? label + " 클리어!" : label + " 종료",
    sub: "[" + stage.label + "]" + (badge ? " " + badge + " ·" : "") + " " + statParts.join(" · ") + " · deckId: " + deckId
  };
  recordAndShow(meta, result);
  updateChips(null);
}

/* ---------------- 가상 키보드 표시 상태 → 레이아웃 ----------------
   가상 키보드가 숨겨지면(모바일 기본) 멘탈 방어전 캔버스가 세로로 더 길어지도록
   html[data-kb-visible] 를 갱신하고, 높이 전환 중·직후의 캔버스 크기에 맞춰 resize() 를 보장한다. */
function applyKbVisibility(visible) {
  html.setAttribute("data-kb-visible", visible ? "true" : "false");
  if (app.mental) app.mental.resize();
  globalThis.requestAnimationFrame(function () {
    if (app.mental) app.mental.resize();
  });
  // CSS height transition(0.22s) 종료 보정 + transitionend 가 오지 않는 환경 폴백
  globalThis.clearTimeout(kbResizeTimer);
  kbResizeTimer = globalThis.setTimeout(function () {
    if (app.mental) app.mental.resize();
  }, 260);
}

function initMental() {
  app.mental = createMentalDefense({
    canvas: mdCanvas,
    wrap: mdCanvasWrap,
    input: mdInput,
    mirror: mdMirror,
    els: {
      stressText: $("mentalStressText"),
      stressFill: $("mentalStressFill"),
      lives: $("mentalLives"),
      score: $("mentalScore"),
      level: $("mentalLevel"),
      combo: $("mentalCombo"),
      fever: $("mdFever"),
      feverFill: $("mdFeverFill"),
      slowBadge: $("mdSlowBadge")
    },
    getPool: stressPool,
    getExtras: function () { return mentalRoleConfig(); },
    sound: {
      playBurst: Sound.playBurst,
      playMiss: Sound.playMiss,
      playClear: Sound.playClear,
      playSpecial: Sound.playSpecial,
      playBossHit: Sound.playBossHit,
      playBossDown: Sound.playBossDown,
      playFever: Sound.playFever
    },
    showOverlay: renderMentalOverlay,
    isModalOpen: isModalOpen,
    onStats: function (s) {
      hud.update({ cpm: s.cpm, accuracy: s.accuracy, errors: s.errors, combo: s.combo });
    },
    onEnd: handleMentalEnd
  });
}

/* ---------------- 물리 입력 처리 (이벤트 배선) ---------------- */

function isTextEntry(el) {
  if (!el) return false;
  const tag = el.tagName;
  return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || el.isContentEditable;
}

function isAdvanceKey(e) {
  return (
    e.code === "Space" ||
    e.code === "Enter" ||
    e.code === "NumpadEnter" ||
    e.key === " " ||
    e.key === "Enter" ||
    e.keyCode === 13 ||
    e.which === 13
  );
}

/** 003-7: 한글 IME 조합 중 Enter 가 keydown 의 key/code 식별 없이(229·Unidentified) 조합 확정만으로 도착했는지 */
function isImeImplicitAdvance() {
  if (!app.engine || !app.engine.ready || app.engine.finished) return false;
  if (document.activeElement !== typeInput) return false;
  if (Date.now() - lastInputBlurAt < 150) return false;
  if (Date.now() - imeKeyDownAt > 250) return false;
  return String(typeInput.value == null ? "" : typeInput.value) === app.engine.target;
}

function isSpaceEvent(e) {
  return e.code === "Space" || e.key === " ";
}

/**
 * 이 키(Space/Enter)로 지금 다음 구간으로 진행할 수 있는지.
 *  - Enter: 1글자 이상 입력했으면 오타·미완성이어도 진행
 *  - Space: 완료 상태 / 낱말처럼 공백 없는 목표 / 목표 끝까지 입력(오타 포함)일 때만 진행
 *           (문장 중간의 Space 는 단어 사이 공백 입력으로 둔다)
 */
function engineCanAdvanceWith(e) {
  if (!app.engine || app.engine.finished) return false;
  if (!app.engine.canAdvance()) return false;
  if (app.engine.isReady()) return true;
  if (isSpaceEvent(e)) return app.engine.canAdvanceWithSpace();
  return true;
}

/**
 * 완료(ready) 상태 또는 오타·미완성 상태에서 Space/Enter 로 다음 구간/결과로 진행한다.
 * IME 조합 중에 호출되면 input.value 를 바로 비우지 않고(keepInput),
 * 뒤따라오는 compositionend·input 잔여 이벤트를 무시한 뒤 조용히 비운다.
 */
function advanceFromReady(composing) {
  if (!app.engine || !app.engine.canAdvance()) return false;
  const wasFinal = app.engine.isLastSegment();
  const keepInput = !!composing;
  if (keepInput) beginImeTailSuppress();
  else if (typeInput.value !== "") typeInput.value = "";
  composer.reset("");
  const advanced = app.engine.advance({ keepInput: keepInput });
  if (!advanced) return false;
  // Space / Enter 어느 쪽이든 똑같은 피드백: 다음 구간은 부드러운 진행음, 마지막 구간은 완료 '띵' 벨
  if (wasFinal || app.engine.finished) Sound.playComplete();
  else Sound.playAdvance();
  if (app.engine && !app.engine.finished) focusTypingInputSoon();
  return true;
}

function wireTypingInput() {
  typeInput.addEventListener("compositionstart", function () {
    if (kb) kb.setLang("ko");
    if (suppressImeTail) clearImeTail();
    if (app.mode === "mental" || !app.engine) return;
    if (app.engine.ready) return;
    app.engine.compositionStart();
  });
  typeInput.addEventListener("input", function (e) {
    if (suppressImeTail) {
      // 이전 구간의 조합이 남긴 잔여 입력: 비운 뒤 버린다
      if (!e.isComposing && typeInput.value !== "") typeInput.value = "";
      return;
    }
    if (kb) kb.handleText(typeInput.value);
    if (app.mode === "mental" || !app.engine) return;
    if (app.engine.ready || app.engine.finished) return;
    if (e.isComposing || app.engine.isComposing) app.engine.updateComposition(typeInput.value);
    else app.engine.handleInput(typeInput.value, false);
  });
  typeInput.addEventListener("compositionend", function () {
    if (suppressImeTail) {
      clearImeTail();
      return;
    }
    if (kb) kb.handleText(typeInput.value);
    if (app.mode === "mental" || !app.engine) return;
    if (app.engine.finished) return;
    if (app.engine.ready) {
      // 003-7: 한글 IME 조합 중 Enter 는 keydown 이 keyCode 229 · "Unidentified" 로 오거나
      // 조합만 닫는 compositionend 로만 도착한다(Android Gboard 등). 글자 변화 없이 조합만
      // 확정됐다면 Enter/Space 로 보고 다음 줄·결과로 진행한다.
      if (isImeImplicitAdvance()) advanceFromReady(false);
      return;
    }
    app.engine.handleInput(typeInput.value, false);
  });
  // 003-7: Enter 를 keydown 이 아니라 줄바꿈 명령(beforeinput insertLineBreak/insertParagraph)으로
  // 보내는 모바일 키보드를 위한 진행 처리
  typeInput.addEventListener("beforeinput", function (e) {
    if (suppressImeTail || isModalOpen()) return;
    if (app.mode === "mental" || !app.engine || app.engine.finished) return;
    const inputType = e.inputType || "";
    if (inputType !== "insertLineBreak" && inputType !== "insertParagraph") return;
    if (!engineCanAdvanceWith(e)) return;
    if (e.preventDefault) e.preventDefault();
    advanceFromReady(!!e.isComposing);
  });
  typeInput.addEventListener("keydown", function (e) {
    if (isModalOpen()) return;
    if (app.mode === "mental" || !app.engine) return;
    // 003-7: IME 가 처리한 키(keyCode 229 · key Process/Unidentified · code 없음) 시각 기록
    if (e.keyCode === 229 || e.key === "Process" || e.key === "Unidentified" || !e.code) {
      imeKeyDownAt = Date.now();
    }
    if (!isAdvanceKey(e)) return;
    if (!engineCanAdvanceWith(e)) return;
    e.preventDefault();
    e.__jptAdvanceHandled = true;
    if (e.repeat) return;
    const composing = !!(e.isComposing || app.engine.isComposing || e.keyCode === 229);
    advanceFromReady(composing);
  });
  typeInput.addEventListener("blur", function () {
    lastInputBlurAt = Date.now();
    setTypingFocus(false);
    // 포커스를 잃어도 조합 중이던 글자는 확정된 것으로 정리하지 않는다 (브라우저가 compositionend 를 보내 줌)
  });
  typeInput.addEventListener("focus", function () {
    lastInputBlurAt = 0;
    setTypingFocus(true);
  });
  // 멘탈 방어전 입력창도 같은 입력 언어 감지(한글 조합 시작 → 한글 키보드)
  mdInput.addEventListener("compositionstart", function () {
    if (kb) kb.setLang("ko");
  });
  mdInput.addEventListener("input", function () {
    if (kb) kb.handleText(mdInput.value);
  });
}

function handleVirtualKey(code) {
  if (isModalOpen()) return;

  if (app.mode === "mental") {
    if (!app.mental || !app.mental.isRunning()) return;
    // 가상 키보드의 Enter / Space: 락온된 단어가 있으면 격파, 없으면 공백을 남기지 않고 무시
    if (code === "Space" || code === "Enter") {
      const fired = app.mental.submit({ code: code, key: code === "Space" ? " " : "Enter" });
      if (fired || mdInput.value === "") {
        composer.reset("");
        mdInput.value = "";
      }
      return;
    }
    Sound.playKey(code);
    if (mdInput.value === "") composer.reset("");
    if (kb && kb.getLang() === "en" && /^Key[A-Z]$/.test(code)) composer.pressChar(englishCharForCode(code));
    else composer.pressCode(code);
    const st = composer.getState();
    app.mental.setVirtualText(st.text, st.composingStart < st.text.length);
    if (mdInput.value === "") composer.reset("");
    return;
  }

  if (!app.engine || app.engine.finished) return;

  // 완료(ready) 또는 오타·미완성 상태: 가상 키보드의 Space / Enter 로 다음 구간 진행 (물리 키와 같은 소리 피드백)
  const advKey = code === "Space" || code === "Enter";
  if (advKey && app.engine.canAdvance() && (app.engine.isReady() || code === "Enter" || app.engine.canAdvanceWithSpace())) {
    composer.reset("");
    typeInput.value = "";
    const wasFinal = app.engine.isLastSegment();
    const advanced = app.engine.advance();
    if (advanced) {
      if (wasFinal || app.engine.finished) Sound.playComplete();
      else Sound.playAdvance();
    }
    return;
  }
  if (app.engine.ready) return;

  Sound.playKey(code);
  const current = app.engine.committed + app.engine.composing;
  if (composer.getState().text !== current) composer.reset(current);
  if (kb && kb.getLang() === "en" && /^Key[A-Z]$/.test(code)) composer.pressChar(englishCharForCode(code));
  else composer.pressCode(code);
  const st = composer.getState();
  app.engine.setVirtualValue(st.text, st.composingStart);
  if (typeInput.value === "") composer.reset("");
}

/* ---------------- 종료 요약: 버튼 ---------------- */

const SHARE_URL = "https://roycodeex.github.io/just-press-typing/";

function buildShareText() {
  const last = app.lastResult;
  if (!last) return "";
  const m = last.meta;
  const r = last.res;
  const lines = [];
  lines.push("[일단 눌러보는 타자] " + m.title);
  let stat = m.deckId + " · 타수 " + r.cpm + " CPM · 정확도 " + Number(r.accuracy).toFixed(1) + "% · 오타 " + r.errorCount + " · 최고 콤보 " + r.maxCombo;
  lines.push(stat);
  if (typeof r.score === "number") lines.push("점수 " + r.score.toLocaleString("ko-KR") + "점" + (r.cleared ? " · 클리어!" : ""));
  if (last.saved && last.saved.isBest && last.saved.prevCpm != null) lines.push("🏆 신기록!");
  lines.push(SHARE_URL);
  lines.push("#일단눌러보는타자 #타자연습");
  return lines.join("\n");
}

/** Web Share API(navigator.share) 지원 시 OS 공유 시트를 열고, 미지원·실패 시 기록 복사로 대체한다. */
function shareResult() {
  const text = buildShareText();
  if (!text) return;
  const nav = globalThis.navigator;
  if (nav && typeof nav.share === "function") {
    try {
      const result = nav.share({ title: "일단 눌러보는 타자", text: text });
      if (result && typeof result.then === "function") {
        result.then(function () {
          toast("공유했어요!");
          Sound.playUiTick();
        }, function (err) {
          if (err && err.name === "AbortError") return; // 사용자가 공유 창을 닫은 경우
          copyShareText();
        });
      } else {
        toast("공유 창을 열었어요!");
        Sound.playUiTick();
      }
      return;
    } catch (e) { /* 아래 복사로 대체 */ }
  }
  copyShareText();
}

function copyShareText() {
  const text = buildShareText();
  if (!text) return;
  const done = function () {
    toast("기록을 복사했어요! 쇼츠·댓글에 붙여 넣어 보세요.");
    Sound.playUiTick();
  };
  const fallback = function () {
    try {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      document.body.removeChild(ta);
      done();
    } catch (e) {
      toast("복사에 실패했어요. 길게 눌러 직접 복사해 주세요.");
    }
  };
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(done, fallback);
  } else {
    fallback();
  }
}

function nextLongWork() {
  if (!app.data) return false;
  const decks = longDecks();
  if (!decks.length) return false;
  const i = decks.findIndex(function (d) { return d.deckId === app.variant.long; });
  app.variant.long = decks[(i + 1) % decks.length].deckId;
  loadLongDeck();
  return true;
}

function goNext() {
  if (!app.data) return;
  hideResult();
  if (app.mode === "short") {
    const decks = shortDecks();
    const i = decks.findIndex(function (d) { return d.deckId === app.variant.short; });
    app.variant.short = decks[(i + 1) % decks.length].deckId;
    loadShortDeck();
  } else if (app.mode === "word") {
    const decks = wordDecks();
    const i = decks.findIndex(function (d) { return d.deckId === app.variant.word; });
    app.variant.word = decks[(i + 1) % decks.length].deckId;
    loadWordRound();
  } else if (app.mode === "long") {
    nextLongWork();
  } else if (app.mode === "mental") {
    hideResult();
    if (app.mental) app.mental.start(currentMentalStageId());
  }
}

function retry() {
  if (!app.data) return;
  if (app.mode === "short") loadShortDeck();
  else if (app.mode === "word") loadWordRound(true);
  else if (app.mode === "long") loadLongDeck();
  else if (app.mode === "mental") {
    hideResult();
    if (app.mental) app.mental.start(currentMentalStageId());
  }
}

/* ---------------- 커스텀 덱 모달 ---------------- */

function kindForType(type) {
  if (type === "sentences") return "sentence";
  if (type === "stressWords") return "stress";
  return "word";
}

function setCustomFeedback(text, cls) {
  customFeedback.textContent = text || "";
  customFeedback.className = "custom-feedback" + (cls ? " " + cls : "");
}

function renderCustomList() {
  customList.textContent = "";
  const groups = [
    { type: "sentences", title: "단문" },
    { type: "words", title: "낱말" },
    { type: "stressWords", title: "멘탈 단어" }
  ];
  let total = 0;
  groups.forEach(function (g) {
    const items = app.custom[g.type] || [];
    if (!items.length) return;
    total += items.length;
    const t = document.createElement("div");
    t.className = "custom-group-title";
    t.textContent = g.title + " · " + items.length + "개";
    customList.appendChild(t);
    items.forEach(function (it) {
      const row = document.createElement("div");
      row.className = "custom-item";
      const span = document.createElement("span");
      span.textContent = it.text;
      const del = document.createElement("button");
      del.type = "button";
      del.textContent = "삭제";
      del.setAttribute("aria-label", it.text + " 삭제");
      del.addEventListener("click", function () {
        app.custom = Storage.removeCustomItem(g.type, it.id);
        renderCustomList();
        afterCustomChange();
        setCustomFeedback("삭제했어요.", "ok");
      });
      row.appendChild(span);
      row.appendChild(del);
      customList.appendChild(row);
    });
  });
  if (!total) {
    const empty = document.createElement("div");
    empty.className = "custom-empty";
    empty.textContent = "아직 추가한 항목이 없어요. 위에 한 줄씩 적고 [추가]를 눌러 보세요.";
    customList.appendChild(empty);
  }
}

function setCustomType(type) {
  app.customType = type;
  customTypeBtns.forEach(function (b) {
    b.setAttribute("aria-pressed", String(b.dataset.type === type));
  });
}

function openCustomModal() {
  app.lastOverlayFocus = document.activeElement;
  customModal.hidden = false;
  setCustomType(app.customType);
  renderCustomList();
  setCustomFeedback("", "");
  globalThis.setTimeout(function () { customInput.focus(); }, 0);
}

function closeCustomModal() {
  customModal.hidden = true;
  if (app.lastOverlayFocus && app.lastOverlayFocus.focus) {
    try { app.lastOverlayFocus.focus({ preventScroll: true }); } catch (e) { /* noop */ }
  }
}

function handleCustomAdd() {
  const type = app.customType;
  const text = customInput.value;
  const res = Filter.validateLines(text, { deckType: "default", kind: kindForType(type) });
  let added = 0;
  let lastErr = "";
  res.accepted.forEach(function (value) {
    const out = Storage.addCustomItem(type, value);
    if (out.ok) added += 1;
    else if (!lastErr) lastErr = out.error || "추가하지 못했어요.";
  });
  app.custom = Storage.loadCustomDecks();
  customInput.value = res.keptText;

  if (added > 0) {
    setCustomFeedback(res.message, "ok");
  } else if (res.rejected.length) {
    setCustomFeedback(res.message, "err");
  } else if (lastErr) {
    setCustomFeedback(lastErr, "err");
  } else {
    setCustomFeedback(res.message, "err");
  }

  if (added > 0) {
    renderCustomList();
    afterCustomChange();
  }
}

function afterCustomChange() {
  if (!app.data) return;
  const prevVariant = app.variant[app.mode];
  rebuildDeckSelect();
  const list = deckListFor(app.mode);
  const stillValid = list.some(function (o) { return o.id === prevVariant; });
  if (app.mode === "short" && (!stillValid || prevVariant === Storage.CUSTOM_DECK_IDS.sentences)) {
    loadShortDeck();
  } else if (app.mode === "word" && (!stillValid || prevVariant === Storage.CUSTOM_DECK_IDS.words)) {
    loadWordRound();
  } else if (app.mode === "long" && !stillValid) {
    loadLongDeck();
  }
  updateChips(app.engine && app.mode !== "mental" ? app.engine.snapshot() : null);
}

function exportCustomDecks() {
  try {
    const json = Storage.exportCustomDecksJSON();
    const blob = new Blob([json], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "just-press-typing-custom-decks.json";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    globalThis.setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
    toast("커스텀 덱 JSON을 내보냈어요.");
  } catch (e) {
    toast("JSON 내보내기에 실패했어요.");
  }
}

/* ---------------- 데이터 로딩 실패 안내 ---------------- */

function showLoadError() {
  typingPanel.hidden = false;
  mentalPanel.hidden = true;
  typingTarget.hidden = false;
  poemBox.hidden = true;
  wordQueue.hidden = true;
  typingTarget.textContent = "데이터를 불러오지 못했어요. index.html을 파일로 직접 연 경우 브라우저가 data/*.json 읽기를 막습니다. 이 폴더에서 `python3 -m http.server 8080` 을 실행한 뒤 http://localhost:8080 으로 열어 주세요.";
  typingHint.textContent = "";
  deckChips.textContent = "";
  deckChips.appendChild(makeChip("데이터 로딩 실패", "amber"));
  skipBtn.hidden = true;
  if (skipWorkBtn) skipWorkBtn.hidden = true;
  deckSelect.hidden = true;
}

/* ---------------- 정적 이벤트 배선 ---------------- */

function wireStaticHandlers() {
  themeBtn.addEventListener("click", function () {
    const next = effectiveTheme() === "light" ? "dark" : "light";
    app.settings = Storage.saveSettings({ theme: next });
    applyTheme(next);
  });

  soundBtns.forEach(function (btn) {
    btn.addEventListener("click", function () {
      const mode = btn.dataset.sound;
      app.settings = Storage.saveSettings({ sound: mode });
      Sound.setSoundMode(mode);
      applySoundUI(mode);
      if (mode !== "off") Sound.playKey("KeyK");
      focusTypingInputSoon();
    });
  });

  hudBtns.forEach(function (btn) {
    btn.addEventListener("click", function () {
      const style = btn.dataset.hud;
      app.settings = Storage.saveSettings({ hud: style });
      applyHudUI(style);
      focusTypingInputSoon();
    });
  });

  kbThemeBtns.forEach(function (btn) {
    btn.addEventListener("click", function () {
      const theme = normalizeKbTheme(btn.dataset.kbTheme);
      app.settings = Storage.saveSettings({ keyboardTheme: theme });
      applyKbTheme(theme);
      Sound.playUiTick();
      focusTypingInputSoon();
    });
  });

  modeTabs.forEach(function (tab) {
    tab.addEventListener("click", function () {
      switchMode(tab.dataset.mode);
    });
  });

  mdRoleBtns.forEach(function (btn) {
    btn.addEventListener("click", function () {
      setMentalRole(btn.dataset.role);
    });
  });

  if (mdRulesBtn) {
    mdRulesBtn.addEventListener("click", function () {
      setMentalRulesOpen(mdRulesPanel ? mdRulesPanel.hidden : false);
      Sound.playUiTick();
    });
  }
  if (mdRulesCloseBtn) {
    mdRulesCloseBtn.addEventListener("click", function () {
      setMentalRulesOpen(false);
    });
  }

  deckSelect.addEventListener("change", function () {
    app.variant[app.mode] = deckSelect.value;
    if (app.mode === "short") {
      app.shortIndex = 0;
      loadShortDeck();
    } else if (app.mode === "word") {
      loadWordRound();
    } else if (app.mode === "long") {
      loadLongDeck();
    }
  });

  skipBtn.addEventListener("click", function () {
    if (!app.data) return;
    if (app.engine && (app.engine.isComposing || app.engine.ready)) beginImeTailSuppress();
    if (app.mode === "short") {
      if (!app.engine || !app.engine.skipSegment()) {
        // 마지막 문장에서 건너뛰면 이 덱을 처음부터 다시 시작
        loadShortDeck();
      }
    } else if (app.mode === "word") {
      if (!app.engine || !app.engine.skipSegment()) loadWordRound();
    } else if (app.mode === "long") {
      // 003-7: 장문의 '다음 줄 ⏭'은 다음 줄로만 이동한다. 마지막 줄에는 다음 줄이 없으므로 아무 일도 하지 않는다.
      // (다음 작품은 별도 '다음 작품 ⏭' 버튼으로 이동)
      if (app.engine) app.engine.skipSegment();
    }
    focusTypingInputSoon();
  });

  // 003-7: 장문 전용 '다음 작품 ⏭' — 현재 몇 번째 줄이든 바로 다음 장문 덱의 첫 줄로 이동
  if (skipWorkBtn) {
    skipWorkBtn.addEventListener("click", function () {
      if (!app.data || app.mode !== "long") return;
      if (app.engine && (app.engine.isComposing || app.engine.ready)) beginImeTailSuppress();
      hideResult();
      nextLongWork();
      focusTypingInputSoon();
    });
  }

  copyBtn.addEventListener("click", copyShareText);
  if (shareBtn) shareBtn.addEventListener("click", shareResult);
  if (certSaveBtn) {
    certSaveBtn.addEventListener("click", function () {
      saveCertCard();
    });
  }
  if (certNickname) {
    const saveNick = function () {
      const v = String(certNickname.value || "").replace(/\s+/g, " ").trim().slice(0, 12);
      app.settings = Storage.saveSettings({ certNickname: v });
    };
    certNickname.addEventListener("input", saveNick);
    certNickname.addEventListener("change", saveNick);
    certNickname.addEventListener("blur", saveNick);
  }
  nextBtn.addEventListener("click", goNext);
  if (resultNextStageBtn) {
    resultNextStageBtn.addEventListener("click", function () {
      if (app.mode !== "mental") return;
      const nextStage = resultNextStageBtn.dataset.stage;
      if (nextStage) startMentalStage(nextStage);
    });
  }
  retryBtn.addEventListener("click", retry);

  // 타깃 스테이지 아무 곳이나 눌러도 숨김 input 으로 포커스 (표시 = 입력이 하나로 합쳐진 인라인 영역)
  if (stage) {
    stage.addEventListener("click", function (e) {
      const tag = e.target && e.target.tagName;
      if (tag === "BUTTON" || tag === "SELECT" || tag === "A" || tag === "INPUT" || tag === "TEXTAREA") return;
      if (app.mode !== "mental" && typeInput) focusTypingInput();
    });
  }

  // 캔버스 높이 전환(가상 키보드 숨김/표시)이 끝나면 캔버스 크기를 다시 맞춘다
  if (mdCanvasWrap) {
    mdCanvasWrap.addEventListener("transitionend", function (e) {
      if (e && e.propertyName === "height" && app.mental) app.mental.resize();
    });
  }

  // 멘탈 방어전: 캔버스(하단 리드아웃 포함)를 누르면 숨김 input 으로 포커스 (모바일 OS 키보드 열기)
  mdCanvasWrap.addEventListener("pointerdown", function () {
    if (app.mental && app.mental.isRunning()) {
      try { mdInput.focus({ preventScroll: true }); } catch (e) { mdInput.focus(); }
    }
  });

  // 커스텀 덱 모달
  customDeckBtn.addEventListener("click", openCustomModal);
  customCloseBtn.addEventListener("click", closeCustomModal);
  customModal.addEventListener("click", function (e) {
    if (e.target === customModal) closeCustomModal();
  });
  customTypeBtns.forEach(function (btn) {
    btn.addEventListener("click", function () {
      setCustomType(btn.dataset.type);
    });
  });
  customAddBtn.addEventListener("click", handleCustomAdd);
  customExportBtn.addEventListener("click", exportCustomDecks);

  window.addEventListener("keydown", function (e) {
    // 한/영 상태 감지: 영문 키 → English 키캡, 한/영 키(Lang1/HangulMode/AltRight/KanaMode 등) → 즉시 토글
    if (kb) kb.handleKeyEvent(e, "down");
    if (isModalOpen()) {
      if (e.key === "Escape") closeCustomModal();
      return;
    }
    if (mdRulesPanel && !mdRulesPanel.hidden && e.key === "Escape") {
      setMentalRulesOpen(false);
      return;
    }
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const target = e.target;
    if (target && (target.tagName === "TEXTAREA" || target.tagName === "SELECT")) return;
    if (e.code === "Tab" || e.code === "Escape") return;

    // 완료 상태 진행(Space/Enter)을 typeInput/mdInput 에서 이미 처리한 경우
    if (e.__jptAdvanceHandled) {
      if (kb) kb.pressVisual(e.code);
      return;
    }

    const advanceKey = isAdvanceKey(e);
    const resultOpen = !resultCard.hidden;
    const ae = document.activeElement;
    const aeTag = ae ? ae.tagName : "BODY";
    const interactive = aeTag === "BUTTON" || aeTag === "A" || aeTag === "SELECT" || aeTag === "TEXTAREA";

    // 결과 요약 카드: Space 는 스크롤·공백 삽입만 막는다 (누를 때마다 새 판이 도는 오해 방지)
    if (resultOpen && (e.code === "Space" || e.key === " ") && !interactive) {
      e.preventDefault();
      return;
    }

    // 결과 요약 카드: Enter 로 바로 다음 덱 / 다시 도전
    if ((e.key === "Enter" || e.code === "Enter" || e.code === "NumpadEnter" || e.keyCode === 13) && resultOpen) {
      // 003-7: 카드가 열린 직후의 Enter 는 이중 소비하지 않는다
      //  (한글 IME 는 Enter 한 번에 keydown 이 두 번 오거나, 열림 직후 잔여 Enter 가 도착한다)
      if (Date.now() - resultShownAt < RESULT_ENTER_GUARD_MS) {
        e.preventDefault();
        return;
      }
      if (interactive) {
        // 포커스된 버튼/링크/드롭다운은 기본 동작에 맡긴다
      } else if (aeTag === "BODY" || ae === typeInput || ae === mdInput) {
        e.preventDefault();
        if (!e.repeat) {
          if (app.mode === "mental" && resultNextStageBtn && !resultNextStageBtn.hidden && resultNextStageBtn.dataset.stage) {
            startMentalStage(resultNextStageBtn.dataset.stage);
          } else if (!nextBtn.hidden) goNext();
          else retry();
        }
        return;
      }
    }

    // 완료(ready)·오타·미완성 상태: 포커스가 숨김 input 밖(BODY/버튼)에 있어도 Space/Enter 로 진행
    if (app.mode !== "mental" && app.engine && advanceKey && engineCanAdvanceWith(e) && ae !== typeInput && !interactive) {
      e.preventDefault();
      e.__jptAdvanceHandled = true;
      if (kb) kb.pressVisual(e.code);
      if (!e.repeat) {
        const composing = !!(e.isComposing || app.engine.isComposing || e.keyCode === 229);
        advanceFromReady(composing);
      }
      return;
    }

    // 멘탈 방어전: 포커스가 mdInput 밖이어도 Enter/Space 로 락온 단어 격파
    if (app.mode === "mental" && advanceKey && app.mental && app.mental.isRunning() && ae !== mdInput && !interactive) {
      e.preventDefault();
      e.__jptAdvanceHandled = true;
      if (kb) kb.pressVisual(e.code);
      if (!e.repeat) app.mental.submit(e);
      return;
    }

    const typing = app.mode !== "mental";
    const active = document.activeElement;

    if (active && active.tagName === "INPUT" && active !== typeInput && active !== mdInput) return;

    if (typing && active !== typeInput) {
      const tag = active ? active.tagName : "BODY";
      if (tag === "BODY" || tag === "BUTTON") {
        if (app.engine && !app.engine.finished) {
          try { typeInput.focus({ preventScroll: true }); } catch (err) { typeInput.focus(); }
        }
      }
    } else if (!typing && active !== mdInput) {
      const tag = active ? active.tagName : "BODY";
      if ((tag === "BODY" || tag === "BUTTON") && app.mental && app.mental.isRunning()) {
        try { mdInput.focus({ preventScroll: true }); } catch (err) { mdInput.focus(); }
      }
    }

    const nowActive = document.activeElement;
    if (e.code === "Backspace" && nowActive !== typeInput && nowActive !== mdInput) {
      e.preventDefault(); // 브라우저 뒤로가기 방지
    }

    if (kb) kb.pressVisual(e.code);
    if (!e.repeat) Sound.playKeyThrottled(e.code);
  });

  // keydown 이 OS/브라우저에서 억제된 한/영 키는 keyup 에서 폴백 토글한다 (중복 토글은 keyboard.js 가 방지)
  window.addEventListener("keyup", function (e) {
    if (kb) kb.handleKeyEvent(e, "up");
  });
}

/* ---------------- 초기화 ---------------- */

async function loadData() {
  const urls = ["data/sentences.json", "data/words.json", "data/stressWords.json", "data/longTexts.json"];
  const results = await Promise.all(urls.map(function (u) {
    return fetch(u).then(function (r) {
      if (!r.ok) throw new Error(u + " → HTTP " + r.status);
      return r.json();
    });
  }));
  return { sentences: results[0], words: results[1], stress: results[2], longTexts: results[3] };
}

async function init() {
  wireStaticHandlers();
  wireTypingInput();

  // 설정 복원
  Sound.setSoundMode(app.settings.sound);
  applySoundUI(app.settings.sound);
  applyTheme(app.settings.theme);
  applyHudUI(app.settings.hud);
  app.settings.keyboardTheme = applyKbTheme(app.settings.keyboardTheme);
  hud.reset();

  // 가상 키보드 (모바일은 기본 숨김)
  kb = createKeyboard({
    rowsEl: kbRows,
    wrapEl: kbWrap,
    toggleBtn: kbToggle,
    badgeEl: $("kbLangBadge"),
    onPress: handleVirtualKey,
    onLangChange: function (lang) {
      app.inputLang = lang;
    },
    onToggle: function (visible) {
      app.settings = Storage.saveSettings({ keyboardVisible: visible });
      applyKbVisibility(visible);
    }
  });
  const coarse = isCoarsePointer();
  const initialVisible = app.settings.keyboardVisible === null ? !coarse : app.settings.keyboardVisible;
  kb.setVisible(initialVisible);
  kbToggle.setAttribute("aria-pressed", String(initialVisible));
  applyKbVisibility(initialVisible);

  try {
    app.data = await loadData();
  } catch (e) {
    showLoadError();
    return;
  }

  // 003-4: 저장된 멘탈 방어전 역할 복원(기본 dad · 40대 가장)
  app.mentalRole = normalizeMentalRole(app.settings.mentalRole);
  applyMentalRoleUI();

  initMental();
  switchMode("word"); // 기본 탭: 낱말 연습
  focusTypingInputSoon();
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", init);
} else {
  init();
}
