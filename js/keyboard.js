// keyboard.js — 2벌식 가상 키보드 + 물리 키(e.code) 시각 피드백 + 클릭용 한글 조합기
//  - 누름 애니메이션: 살짝 떠오르며 커졌다가 꾹 눌리며 작아진 뒤 제자리 (keyPop keyframes)
//    + 퍼져 나가는 링 버스트 (::after → keyRing), 색상 테마는 kb-wrap[data-kb-theme] CSS 변수로 전환
//  - 모바일(pointer: coarse / ≤640px)은 기본 숨김, 토글 버튼으로 표시
//  - 가상 키 클릭은 간단한 두벌식 자모 조합기로 음절을 만든다.

export const KEY_ROWS = [
  [
    { code: "KeyQ", label: "ㅂ" },
    { code: "KeyW", label: "ㅈ" },
    { code: "KeyE", label: "ㄷ" },
    { code: "KeyR", label: "ㄱ" },
    { code: "KeyT", label: "ㅅ" },
    { code: "KeyY", label: "ㅛ" },
    { code: "KeyU", label: "ㅕ" },
    { code: "KeyI", label: "ㅑ" },
    { code: "KeyO", label: "ㅐ" },
    { code: "KeyP", label: "ㅔ" },
    { code: "Backspace", label: "← Back", wide: true }
  ],
  [
    { code: "KeyA", label: "ㅁ" },
    { code: "KeyS", label: "ㄴ" },
    { code: "KeyD", label: "ㅇ" },
    { code: "KeyF", label: "ㄹ" },
    { code: "KeyG", label: "ㅎ" },
    { code: "KeyH", label: "ㅗ" },
    { code: "KeyJ", label: "ㅓ" },
    { code: "KeyK", label: "ㅏ" },
    { code: "KeyL", label: "ㅣ" },
    { code: "Enter", label: "Enter", wide: true }
  ],
  [
    { code: "ShiftLeft", label: "Shift", wide: true },
    { code: "KeyZ", label: "ㅋ" },
    { code: "KeyX", label: "ㅌ" },
    { code: "KeyC", label: "ㅊ" },
    { code: "KeyV", label: "ㅍ" },
    { code: "KeyB", label: "ㅠ" },
    { code: "KeyN", label: "ㅜ" },
    { code: "KeyM", label: "ㅡ" },
    { code: "ShiftRight", label: "Shift", wide: true }
  ],
  [
    { code: "Space", label: "Space", space: true }
  ]
];

const CODE_TO_JAMO = {};
KEY_ROWS.forEach(function (row) {
  row.forEach(function (k) {
    if (k.label.length === 1 && /[ㄱ-ㅎㅏ-ㅣ]/.test(k.label)) CODE_TO_JAMO[k.code] = k.label;
  });
});

/**
 * 가상 키보드 UI 생성
 */
export function createKeyboard(options) {
  const rowsEl = options.rowsEl;
  const wrapEl = options.wrapEl;
  const toggleBtn = options.toggleBtn;
  const onPress = options.onPress || function () {};
  const keyEls = {};

  rowsEl.innerHTML = "";
  KEY_ROWS.forEach(function (row) {
    const rowEl = document.createElement("div");
    rowEl.className = "kb-row";
    row.forEach(function (k) {
      const el = document.createElement("div");
      el.className = "key" + (k.wide ? " wide" : "") + (k.space ? " space" : "");
      el.dataset.code = k.code;
      el.textContent = k.label;
      el.setAttribute("role", "button");
      el.setAttribute("aria-label", k.label);
      el.addEventListener("pointerdown", function (e) {
        // preventDefault: 숨김 input 의 포커스가 빠지지 않게 한다
        e.preventDefault();
        pressVisual(k.code);
        onPress(k.code, "virtual");
      });
      keyEls[k.code] = el;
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

  return {
    pressVisual: pressVisual,
    setVisible: setVisible,
    isVisible: function () { return visible; }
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
