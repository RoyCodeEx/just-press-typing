// filter.js — 커스텀 덱 입력 1차 필터 (클라이언트)
//  - 정규화(NFC · 제어문자 제거 · 공백 정리) 후 길이/문자셋/반복/금칙어 검사
//  - 단어 경계(공백 단위 토큰) 기준 검사 + 예외 허용 목록(allowlist, 예: 시발점 · 수박 · 새끼손가락)
//  - 반복 글자 4회 이상 차단 (ㅋㅋㅋ 는 3회까지 허용)
//  - 덱 종류(deckProfile) 분리: default(일반 텍스트) / code(v2 개발 코드 덱 예약)
//  - 반려 시 친절한 한 줄 사유 반환, 입력 내용은 지우지 않고 그대로 남긴다.

export const DECK_PROFILES = {
  default: {
    minLen: 2,
    maxLen: 80,
    wordMinLen: 2,
    wordMaxLen: 12,
    // 한글(완성형/자모) · 영문 · 숫자 · 공백 · 일반 문장부호만 허용
    allowed: /^[가-힣ㄱ-ㅎㅏ-ㅣA-Za-z0-9 .,!?'"()~…·:;%\-+&=_/]+$/,
    requireWordChar: /[\uAC00-\uD7A3\u3131-\u318EA-Za-z0-9]/
  },
  // v2 코드 덱(C / Pro*C / SQL 스니펫) 대비 프로필 훅 — 기호 제한을 풀고 길이를 늘린다
  code: {
    minLen: 1,
    maxLen: 300,
    wordMinLen: 1,
    wordMaxLen: 120,
    allowed: /^[\x20-\x7E가-힣ㄱ-ㅎㅏ-ㅣ\t\n]+$/,
    requireWordChar: /[\uAC00-\uD7A3A-Za-z0-9]/
  }
};

// 금칙어(부분 일치 검사). 공백 단위 토큰 안에서만 검사해 단어 경계를 지킨다.
const BANNED_SUBSTRINGS = [
  "씨발", "시발", "ㅅㅂ", "ㅆㅂ", "병신", "ㅂㅅ", "개새끼", "새끼", "지랄", "좆",
  "존나", "느금", "엠창", "니미", "창녀", "애미", "애비", "쌍놈", "개년", "개놈",
  "빡대가리", "미친놈", "미친년", "ㅈㄴ", "ㅁㅊ", "야동", "섹스", "강간"
];

// 허용 목록(allowlist): 금칙어 부분 문자열이 정상 단어 안에 들어 있는 경우 오탐 방지
const ALLOWLIST = [
  "시발점", "수박", "수박씨", "수박화채", "새끼손가락", "새끼줄", "새끼고양이"
];

const RE_REPEAT = /(.)\1{3,}/u; // 같은 글자 4회 이상
const RE_ONLY_MASH = /^[ㄱ-ㅎ]+$/; // 자음만 나열
const RE_SINGLE_REPEAT_UP_TO_3 = /^(.)\1{0,2}$/u;

export function normalizeText(raw) {
  let s = String(raw == null ? "" : raw);
  try {
    s = s.normalize("NFC");
  } catch (e) {
    /* 구형 엔진: 원문 유지 */
  }
  // 제로폭·제어문자 제거 (줄바꿈/탭은 공백으로)
  s = s.replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F\u200B-\u200D\uFEFF]/g, "");
  s = s.replace(/[\t\n\r]+/g, " ");
  s = s.replace(/\s+/g, " ").trim();
  return s;
}

function hasBannedWord(token) {
  let scrubbed = token;
  for (let i = 0; i < ALLOWLIST.length; i++) {
    const safe = ALLOWLIST[i];
    if (scrubbed.indexOf(safe) !== -1) {
      scrubbed = scrubbed.split(safe).join(" ");
    }
  }
  for (let i = 0; i < BANNED_SUBSTRINGS.length; i++) {
    if (scrubbed.indexOf(BANNED_SUBSTRINGS[i]) !== -1) return true;
  }
  return false;
}

/**
 * 커스텀 텍스트 한 줄 검증.
 * @param {string} rawText 사용자 입력 원문
 * @param {object} [options] { deckType: "default" | "code", kind: "sentence" | "word" | "stress" }
 * @returns {{ok: true, value: string} | {ok: false, reason: string}}
 */
export function validateCustomText(rawText, options) {
  const opts = options || {};
  const deckType = opts.deckType === "code" ? "code" : "default";
  const profile = DECK_PROFILES[deckType];
  const kind = opts.kind || "sentence";
  const value = normalizeText(rawText);

  if (!value) {
    return { ok: false, reason: "내용을 입력해 주세요." };
  }

  // 길이 제한
  let minLen = profile.minLen;
  let maxLen = profile.maxLen;
  let minLabel = profile.minLen;
  let maxLabel = profile.maxLen;
  if (deckType === "default" && (kind === "word" || kind === "stress")) {
    minLen = profile.wordMinLen;
    maxLen = profile.wordMaxLen;
    minLabel = profile.wordMinLen;
    maxLabel = profile.wordMaxLen;
  }
  if (value.length < minLen) {
    return { ok: false, reason: "조금 더 길게 입력해 주세요. (" + minLabel + "자 이상)" };
  }
  if (value.length > maxLen) {
    return { ok: false, reason: "최대 " + maxLabel + "자까지 입력할 수 있어요." };
  }

  // 글자가 하나도 없는 경우 (공백·기호만)
  if (!profile.requireWordChar.test(value)) {
    return { ok: false, reason: "글자가 들어 있어야 해요. 기호나 공백만으로는 쓸 수 없어요." };
  }

  // 허용 문자셋
  if (!profile.allowed.test(value)) {
    return { ok: false, reason: "사용할 수 없는 특수문자가 들어 있어요." };
  }

  // 같은 글자 4회 이상 반복 (ㅋㅋㅋ 3회까지 허용)
  const repeatMatch = RE_REPEAT.exec(value);
  if (repeatMatch) {
    return { ok: false, reason: "같은 글자가 너무 많이 반복돼요. 'ㅋㅋㅋ'까지 3번만 허용돼요." };
  }

  // 자음만 나열한 도배 (예: ㅁㄴㅇㄹ) — 같은 자음 3회 이하 반복(ㅋㅋㅋ)은 통과
  if (deckType === "default") {
    const tokens = value.split(" ");
    for (let i = 0; i < tokens.length; i++) {
      const t = tokens[i];
      if (t.length >= 3 && RE_ONLY_MASH.test(t) && !RE_SINGLE_REPEAT_UP_TO_3.test(t)) {
        return { ok: false, reason: "자음만 나열한 입력은 사용할 수 없어요." };
      }
    }

    // 금칙어 (단어 경계 + 허용 목록)
    for (let i = 0; i < tokens.length; i++) {
      if (hasBannedWord(tokens[i])) {
        return { ok: false, reason: "사용할 수 없는 표현이 들어 있어요. 다른 내용으로 바꿔 주세요." };
      }
    }
  }

  return { ok: true, value: value };
}

/**
 * 여러 줄 입력을 한 줄씩 검증.
 * @returns {{ accepted: string[], rejected: Array<{text: string, reason: string}>, keptText: string, message: string }}
 */
export function validateLines(rawText, options) {
  const lines = String(rawText == null ? "" : rawText)
    .split(/\r?\n/)
    .map(function (l) { return l.trim(); })
    .filter(function (l) { return l.length > 0; });

  const accepted = [];
  const rejected = [];
  let duplicates = 0;

  for (let i = 0; i < lines.length; i++) {
    const res = validateCustomText(lines[i], options);
    if (res.ok) {
      if (accepted.indexOf(res.value) !== -1) {
        duplicates++;
      } else {
        accepted.push(res.value);
      }
    } else {
      rejected.push({ text: lines[i], reason: res.reason });
    }
  }

  // 반려된 줄은 지우지 않고 남겨 사용자가 바로 고칠 수 있게 한다
  const keptText = rejected.map(function (r) { return r.text; }).join("\n");

  let message = "";
  if (accepted.length && !rejected.length) {
    message = accepted.length + "개 추가됐어요." + (duplicates ? " (중복 " + duplicates + "개는 건너뜀)" : "");
  } else if (accepted.length && rejected.length) {
    message = accepted.length + "개 추가 · " + rejected.length + "개는 반려됐어요 — " + rejected[0].reason;
  } else if (rejected.length) {
    message = rejected[0].reason;
  } else if (duplicates) {
    message = "이미 들어 있는 항목이에요.";
  } else {
    message = "내용을 입력해 주세요.";
  }

  return { accepted: accepted, rejected: rejected, keptText: keptText, message: message };
}
