// keyboard.js — 2벌식/영문(QWERTY) 가상 키보드 + 물리 키(e.code) 시각 피드백 + 클릭용 한글 조합기
//  - 누름 애니메이션: 살짝 떠오르며 커졌다가 꾹 눌리며 작아진 뒤 제자리 (keyPop keyframes)
//    + 퍼져 나가는 링 버스트 (::after → keyRing), 색상 테마는 kb-wrap[data-kb-theme] CSS 변수로 전환
//  - 입력 언어(한글/영어) 감지: 물리 키 e.key(ASCII 영문) · compositionstart/한글 입력 ·
//    한/영 토글 키(Lang1 / HangulMode / AltRight) · 가상 키보드 한/영 키 → 키캡 라벨과 배지 [한글]/[ENG] 전환
//    (브라우저는 OS IME 의 첫 키 입력 전 초기 상태를 읽을 수 없어 기본값은 한글이다)
//  - 모바일(pointer: coarse / ≤640px)은 기본 숨김, 토글 버튼으로 표시
//  - 가상 키 클릭은 간단한 두벌식 자모 조합기로 음절을 만든다 (영문 모드에서는 영문 글자를 그대로 붙인다).

export const INPUT_LANGS = ["ko", "en"];
export const LANG_BADGE = { ko: "[한글]", en: "[ENG]" };

export const KEY_ROWS = [
  [
    { code: "KeyQ", ko: "ㅂ", en: "Q" },
    { code: "KeyW", ko: "ㅈ", en: "W" },
    { code: "KeyE", ko: "ㄷ", en: "E" },
    { code: "KeyR", ko: "ㄱ", en: "R" },
    { code: "KeyT", ko: "ㅅ", en: "T" },
    { code: "KeyY", ko: "ㅛ", en: "Y" },
    { code: "KeyU", ko: "ㅕ", en: "U" },
    { code: "KeyI", ko: "ㅑ", en: "I" },
    { code: "KeyO", ko: "ㅐ", en: "O" },
    { code: "KeyP", ko: "ㅔ", en: "P" },
    { code: "Backspace", ko: "← Back", en: "← Back", wide: true }
  ],
  [
    { code: "KeyA", ko: "ㅁ", en: "A" },
    { code: "KeyS", ko: "ㄴ", en: "S" },
    { code: "KeyD", ko: "ㅇ", en: "D" },
    { code: "KeyF", ko: "ㄹ", en: "F" },
    { code: "KeyG", ko: "ㅎ", en: "G" },
    { code: "KeyH", ko: "ㅗ", en: "H" },
    { code: "KeyJ", ko: "ㅓ", en: "J" },
    { code: "KeyK", ko: "ㅏ", en: "K" },
    { code: "KeyL", ko: "ㅣ", en: "L" },
    { code: "Enter", ko: "Enter", en: "Enter", wide: true }
  ],
  [
    { code: "ShiftLeft", ko: "Shift", en: "Shift", wide: true },
    { code: "KeyZ", ko: "ㅋ", en: "Z" },
    { code: "KeyX", ko: "ㅌ", en: "X" },
    { code: "KeyC", ko: "ㅊ", en: "C" },
    { code: "KeyV", ko: "ㅍ", en: "V" },
    { code: "KeyB", ko: "ㅠ", en: "B" },
    { code: "KeyN", ko: "ㅜ", en: "N" },
    { code: "KeyM", ko: "ㅡ", en: "M" },
    { code: "ShiftRight", ko: "Shift", en: "Shift", wide: true }
  ],
  [
    { code: "LangToggle", ko: "한/영", en: "한/영", toggle: true, wide: true },
    { code: "Space", ko: "Space", en: "Space", space: true }
  ]
];

const CODE_TO_JAMO = {};
KEY_ROWS.forEach(function (row) {
  row.forEach(function (k) {
    if (typeof k.ko === "string" && k.ko.length === 1 && /[ㄱ-ㅎㅏ-ㅣ]/.test(k.ko)) CODE_TO_JAMO[k.code] = k.ko;
  });
});

/* ---------------- 입력 언어 감지 헬퍼 ---------------- */

export function isHangulText(text) {
  return /[ㄱ-ㅎㅏ-ㅣ가-힣]/.test(String(text == null ? "" : text));
}

export function isAsciiLetter(ch) {
  return typeof ch === "string" && ch.length === 1 && /[A-Za-z]/.test(ch);
}

/** PC 키보드의 한/영 전환 키 코드 (Windows 한/영 키 = Lang1/HangulMode/KanaMode, 오른쪽 Alt = AltRight) */
export function isLangToggleCode(code) {
  return code === "Lang1" || code === "HangulMode" || code === "AltRight" || code === "KanaMode";
}

/**
 * 물리 키 이벤트가 한/영 전환 키인지 판별한다 (Windows/macOS/Linux/모바일 브라우저 공통).
 *  - e.code: Lang1 · HangulMode · AltRight · KanaMode
 *  - e.key: HangulMode · KanjiMode · (Process + keyCode/which 21)
 *  - e.keyCode 229 + e.code AltRight (일부 IME 브라우저)
 */
export function isLangToggleEvent(e) {
  if (!e || typeof e !== "object") return false;
  const code = typeof e.code === "string" ? e.code : "";
  const key = typeof e.key === "string" ? e.key : "";
  let keyCode = 0;
  if (typeof e.keyCode === "number" && e.keyCode) keyCode = e.keyCode;
  else if (typeof e.which === "number" && e.which) keyCode = e.which;
  if (isLangToggleCode(code)) return true;
  if (key === "HangulMode" || key === "KanjiMode") return true;
  if (key === "Process" && keyCode === 21) return true;
  if (keyCode === 229 && code === "AltRight") return true;
  return false;
}

/**
 * 물리 키 이벤트에서 입력 언어 힌트를 판별한다.
 * @returns {"ko"|"en"|"toggle"|null}
 */
export function detectInputLang(e) {
  if (!e || typeof e !== "object") return null;
  if (isLangToggleEvent(e)) return "toggle";
  if (e.ctrlKey || e.metaKey || e.altKey) return null;
  const key = e.key;
  if (typeof key !== "string") return null;
  if (isAsciiLetter(key)) return "en";
  if (isHangulText(key)) return "ko";
  return null;
}

/**
 * 입력된 문자열에서 입력 언어 힌트를 판별한다.
 * @returns {"ko"|"en"|null}
 */
export function detectLangFromText(text) {
  const s = String(text == null ? "" : text);
  if (isHangulText(s)) return "ko";
  if (/[A-Za-z]/.test(s)) return "en";
  return null;
}

/** 가상 키보드 영문 모드에서 KeyQ→"q" 같은 영문 글자를 돌려준다 */
export function englishCharForCode(code) {
  const m = /^Key([A-Z])$/.exec(String(code || ""));
  return m ? m[1].toLowerCase() : "";
}

/**
 * 가상 키보드 UI 생성
 */
export function createKeyboard(options) {
  const rowsEl = options.rowsEl;
  const wrapEl = options.wrapEl;
  const toggleBtn = options.toggleBtn;
  const badgeEl = options.badgeEl || null;
  const onPress = options.onPress || function () {};
  const onLangChange = options.onLangChange || function () {};
  const keyEls = {};
  const keyDefs = {};
  let lang = "ko"; // 브라우저는 첫 키 입력 전 OS IME 상태를 알 수 없으므로 기본값은 한글

  rowsEl.innerHTML = "";
  KEY_ROWS.forEach(function (row) {
    const rowEl = document.createElement("div");
    rowEl.className = "kb-row";
    row.forEach(function (k) {
      const el = document.createElement("div");
      el.className =
        "key" +
        (k.wide ? " wide" : "") +
        (k.space ? " space" : "") +
        (k.toggle ? " lang-key" : "");
      el.dataset.code = k.code;
      el.textContent = k[lang] || k.ko || "";
      el.setAttribute("role", "button");
      el.setAttribute("aria-label", k.ko === k.en ? k.ko : k.ko + " / " + k.en);
      el.addEventListener("pointerdown", function (e) {
        // preventDefault: 숨김 input 의 포커스가 빠지지 않게 한다
        e.preventDefault();
        pressVisual(k.code);
        if (k.toggle) {
          toggleLang();
          return;
        }
        onPress(k.code, "virtual");
      });
      keyEls[k.code] = el;
      keyDefs[k.code] = k;
      rowEl.appendChild(el);
    });
    rowsEl.appendChild(rowEl);
  });

  function pressVisual(code) {
    const el = keyEls[code];
    if (!el) return;
    el.classList.remove("popping");
    // 강제 리플로우로 애니메이션 재시작
    void el.offsetWidth;
    el.classList.add("popping");
    globalThis.setTimeout(function () {
      el.classList.remove("popping");
    }, 460);
  }

  function applyLang() {
    Object.keys(keyDefs).forEach(function (code) {
      const def = keyDefs[code];
      const el = keyEls[code];
      if (!el) return;
      if (def.ko !== def.en) el.textContent = def[lang] || def.ko;
    });
    const toggleEl = keyEls.LangToggle;
    if (toggleEl) {
      toggleEl.classList.toggle("lang-en", lang === "en");
      toggleEl.setAttribute("aria-pressed", String(lang === "en"));
      toggleEl.setAttribute("aria-label", lang === "ko" ? "한/영 전환 (현재 한글)" : "한/영 전환 (현재 English)");
    }
    if (badgeEl) {
      badgeEl.textContent = LANG_BADGE[lang];
      badgeEl.setAttribute("data-lang", lang);
      badgeEl.setAttribute("aria-label", "현재 입력 언어: " + (lang === "ko" ? "한글" : "English"));
    }
    if (wrapEl) wrapEl.setAttribute("data-input-lang", lang);
  }

  function setLang(next) {
    if (next !== "ko" && next !== "en") return lang;
    if (next === lang) return lang;
    lang = next;
    applyLang();
    onLangChange(lang);
    return lang;
  }

  function toggleLang() {
    setLang(lang === "ko" ? "en" : "ko");
    return lang;
  }

  /* 한/영 키 중복 토글 방지
     - 일부 브라우저는 같은 누름에 keydown 과 keyup 을 모두 보내고, 일부 OS/브라우저는
       keydown 을 억제하고 keyup 만 보낸다.
     - keydown 에서 토글하면 그 키의 keyup 은 눌림 해제만 하고 다시 토글하지 않는다(heldToggleKey).
     - keydown 이 없이 keyup 만 온 경우에는 keyup 으로 폴백 토글하고,
       아주 짧은 간격의 중복 keyup 만 무시한다. */
  const TOGGLE_KEYDOWN_BOUNCE_MS = 500;
  const TOGGLE_KEYUP_DUPLICATE_MS = 120;
  let heldToggleKey = "";
  let lastToggleAt = 0;
  let lastToggleKey = "";
  let lastTogglePhase = ""; // "down" | "up"

  function toggleFromKey(e, phase) {
    const id = String(e.code || e.key || "LangToggle");
    const now = Date.now();
    const dt = now - lastToggleAt;
    if (phase !== "up") {
      if (e.repeat) return lang;
      // 같은 키를 누른 채 반복/중복 keydown → 이미 토글됨
      if (heldToggleKey === id && dt < TOGGLE_KEYDOWN_BOUNCE_MS) return lang;
      heldToggleKey = id;
      lastToggleAt = now;
      lastToggleKey = id;
      lastTogglePhase = "down";
      toggleLang();
      pressVisual("LangToggle");
      return lang;
    }
    // keyup: 직전 keydown 에서 이미 토글한 같은 누름 → 눌림만 해제하고 무시
    if (heldToggleKey === id) {
      heldToggleKey = "";
      return lang;
    }
    // keydown 이 억제된 환경: keyup 으로 폴백 토글 (짧은 중복 keyup 만 무시)
    if (lastTogglePhase === "up" && lastToggleKey === id && dt < TOGGLE_KEYUP_DUPLICATE_MS) {
      return lang;
    }
    heldToggleKey = "";
    lastToggleAt = now;
    lastToggleKey = id;
    lastTogglePhase = "up";
    toggleLang();
    pressVisual("LangToggle");
    return lang;
  }

  /** 물리 키 이벤트로 입력 언어 전환/감지. phase: "down"(기본) | "up" */
  function handleKeyEvent(e, phase) {
    if (!e || typeof e !== "object") return lang;
    const isUp = phase === "up";
    if (isLangToggleEvent(e)) return toggleFromKey(e, isUp ? "up" : "down");
    if (isUp) return lang;
    const hint = detectInputLang(e);
    if (hint === "ko" || hint === "en") setLang(hint);
    return lang;
  }

  /** 입력 문자열로 언어 감지 (조합 중/확정 텍스트) */
  function handleText(text) {
    const hint = detectLangFromText(text);
    if (hint) setLang(hint);
    return lang;
  }

  let visible = true;
  function setVisible(next) {
    visible = !!next;
    wrapEl.classList.toggle("kb-hidden", !visible);
    toggleBtn.setAttribute("aria-pressed", String(visible));
    toggleBtn.textContent = visible ? "키보드 숨김" : "키보드 표시";
  }

  toggleBtn.addEventListener("click", function () {
    setVisible(!visible);
    if (options.onToggle) options.onToggle(visible);
  });

  applyLang();

  return {
    pressVisual: pressVisual,
    setVisible: setVisible,
    isVisible: function () { return visible; },
    setLang: setLang,
    toggleLang: toggleLang,
    getLang: function () { return lang; },
    handleKeyEvent: handleKeyEvent,
    handleText: handleText
  };
}

/* ---------------- 가상 키 클릭용 두벌식 자모 조합기 ---------------- */

const CHO = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ";
const JUNG = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ";
const JONG = ["", "ㄱ", "ㄲ", "ㄳ", "ㄴ", "ㄵ", "ㄶ", "ㄷ", "ㄹ", "ㄺ", "ㄻ", "ㄼ", "ㄽ", "ㄾ", "ㄿ", "ㅀ", "ㅁ", "ㅂ", "ㅄ", "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ"];

const JUNG_COMB = { "ㅗㅏ": "ㅘ", "ㅗㅐ": "ㅙ", "ㅗㅣ": "ㅚ", "ㅜㅓ": "ㅝ", "ㅜㅔ": "ㅞ", "ㅜㅣ": "ㅟ", "ㅡㅣ": "ㅢ" };
const JUNG_SPLIT = { "ㅘ": ["ㅗ", "ㅏ"], "ㅙ": ["ㅗ", "ㅐ"], "ㅚ": ["ㅗ", "ㅣ"], "ㅝ": ["ㅜ", "ㅓ"], "ㅞ": ["ㅜ", "ㅔ"], "ㅟ": ["ㅜ", "ㅣ"], "ㅢ": ["ㅡ", "ㅣ"] };
const JONG_COMB = { "ㄱㅅ": "ㄳ", "ㄴㅈ": "ㄵ", "ㄴㅎ": "ㄶ", "ㄹㄱ": "ㄺ", "ㄹㅁ": "ㄻ", "ㄹㅂ": "ㄼ", "ㄹㅅ": "ㄽ", "ㄹㅌ": "ㄾ", "ㄹㅍ": "ㄿ", "ㄹㅎ": "ㅀ", "ㅂㅅ": "ㅄ" };
const JONG_SPLIT = { "ㄳ": ["ㄱ", "ㅅ"], "ㄵ": ["ㄴ", "ㅈ"], "ㄶ": ["ㄴ", "ㅎ"], "ㄺ": ["ㄹ", "ㄱ"], "ㄻ": ["ㄹ", "ㅁ"], "ㄼ": ["ㄹ", "ㅂ"], "ㄽ": ["ㄹ", "ㅅ"], "ㄾ": ["ㄹ", "ㅌ"], "ㄿ": ["ㄹ", "ㅍ"], "ㅀ": ["ㄹ", "ㅎ"], "ㅄ": ["ㅂ", "ㅅ"] };

function isVowel(ch) {
  return JUNG.indexOf(ch) !== -1;
}

function composeSyllable(syl) {
  if (!syl) return "";
  if (syl.cho && syl.jung) {
    const ci = CHO.indexOf(syl.cho);
    const vi = JUNG.indexOf(syl.jung);
    const ti = JONG.indexOf(syl.jong || "");
    if (ci === -1 || vi === -1 || ti === -1) {
      return (syl.cho || "") + (syl.jung || "") + (syl.jong || "");
    }
    return String.fromCharCode(0xac00 + (ci * 21 + vi) * 28 + ti);
  }
  return (syl.cho || "") + (syl.jung || "");
}

export function createVirtualComposer() {
  const state = { text: "", syl: null };

  function commitSyl() {
    if (state.syl) {
      state.text += composeSyllable(state.syl);
      state.syl = null;
    }
  }

  function pressJamo(jamo) {
    if (!jamo) return;
    const syl = state.syl;
    if (isVowel(jamo)) {
      if (!syl) {
        state.syl = { cho: null, jung: jamo, jong: null };
      } else if (syl.cho && !syl.jung) {
        syl.jung = jamo;
      } else if (syl.jung && !syl.jong) {
        const comb = JUNG_COMB[syl.jung + jamo];
        if (comb) {
          syl.jung = comb;
        } else if (syl.cho) {
          commitSyl();
          state.syl = { cho: null, jung: jamo, jong: null };
        } else {
          commitSyl();
          state.syl = { cho: null, jung: jamo, jong: null };
        }
      } else if (syl.jung && syl.jong) {
        const split = JONG_SPLIT[syl.jong];
        if (split) {
          syl.jong = split[0];
          commitSyl();
          state.syl = { cho: split[1], jung: jamo, jong: null };
        } else if (CHO.indexOf(syl.jong) !== -1) {
          const nextCho = syl.jong;
          syl.jong = null;
          commitSyl();
          state.syl = { cho: nextCho, jung: jamo, jong: null };
        } else {
          commitSyl();
          state.syl = { cho: null, jung: jamo, jong: null };
        }
      } else {
        commitSyl();
        state.syl = { cho: null, jung: jamo, jong: null };
      }
      return;
    }

    // 자음
    if (!syl) {
      state.syl = { cho: jamo, jung: null, jong: null };
    } else if (syl.cho && !syl.jung) {
      commitSyl();
      state.syl = { cho: jamo, jung: null, jong: null };
    } else if (syl.jung && !syl.jong) {
      if (JONG.indexOf(jamo) !== -1) {
        syl.jong = jamo;
      } else {
        commitSyl();
        state.syl = { cho: jamo, jung: null, jong: null };
      }
    } else if (syl.jung && syl.jong) {
      const comb = JONG_COMB[syl.jong + jamo];
      if (comb) {
        syl.jong = comb;
      } else {
        commitSyl();
        state.syl = { cho: jamo, jung: null, jong: null };
      }
    } else {
      commitSyl();
      state.syl = { cho: jamo, jung: null, jong: null };
    }
  }

  function pressSpace() {
    commitSyl();
    state.text += " ";
  }

  /** 영문 모드 등에서 글자 하나를 조합기 버퍼에 그대로 붙인다 */
  function pressChar(ch) {
    if (!ch) return;
    commitSyl();
    state.text += ch;
  }

  function backspace() {
    const syl = state.syl;
    if (syl) {
      if (syl.jong) {
        const split = JONG_SPLIT[syl.jong];
        syl.jong = split ? split[0] : null;
      } else if (syl.jung) {
        const split = JUNG_SPLIT[syl.jung];
        if (split) {
          syl.jung = split[0];
        } else if (syl.cho) {
          syl.jung = null;
        } else {
          state.syl = null;
        }
      } else {
        state.syl = null;
      }
      return;
    }
    if (state.text.length) {
      state.text = Array.from(state.text).slice(0, -1).join("");
    }
  }

  function reset(baseText) {
    state.text = typeof baseText === "string" ? baseText : "";
    state.syl = null;
  }

  function pressCode(code) {
    if (code === "Space") {
      pressSpace();
    } else if (code === "Backspace") {
      backspace();
    } else if (code === "Enter") {
      commitSyl();
    } else if (CODE_TO_JAMO[code]) {
      pressJamo(CODE_TO_JAMO[code]);
    }
  }

  function getState() {
    const rendered = state.text + composeSyllable(state.syl);
    return {
      text: rendered,
      composingStart: state.syl ? state.text.length : rendered.length
    };
  }

  return {
    pressCode: pressCode,
    pressJamo: pressJamo,
    pressSpace: pressSpace,
    pressChar: pressChar,
    backspace: backspace,
    reset: reset,
    getState: getState
  };
}

export function isCoarsePointer() {
  try {
    return (
      (globalThis.matchMedia && globalThis.matchMedia("(pointer: coarse)").matches) ||
      (globalThis.innerWidth || 1024) <= 640
    );
  } catch (e) {
    return false;
  }
}
