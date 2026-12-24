// engine.js — 타자 판정 엔진
//  - 숨김 <input> 의 한글 IME 조합(compositionstart / update / end · isComposing) 처리
//    · 조합 중 글자는 "입력 중"(파랑)으로만 표시하고, 음절 확정 시 정오 판정 (오타 깜빡임 방지)
//    · 조합 글자가 목표 끝까지 정확히 닿으면(마지막 음절이 조합 중이어도) 완료(ready) 상태로 전환
//  - 완료(ready) 상태: 목표 문자열을 모두 정확히 입력했지만 아직 다음 구간으로 넘어가지 않는다.
//    · 이때 타수(CPM) 타이머를 멈춰 Space/Enter 를 누르기까지 기다린 시간이 타수를 깎지 않는다.
//    · advance() 를 호출해야(앱에서는 Space 또는 Enter) 다음 구간으로 넘어가거나 판을 끝낸다.
//    · 완료 상태에서는 input.value 를 건드리지 않는다 — 조합 중인 한글 IME 를 강제로 비우면
//      버퍼에 남은 음절이 다시 들어와 "알알림장" 같은 중복 입력이 생기기 때문.
//  - 오타 규칙: 오타가 확정돼도 입력을 멈추지 않는다(빨간 표시만 남김) → 그대로 이어 치거나 Backspace 로 고친다
//    · 같은 자리의 반복 오타는 최초 1회만 오타 수에 기록
//  - 오타·미입력 상태로도 진행 가능: 글자를 1개 이상 입력했으면 Enter/Space 로 다음 구간으로 넘어간다.
//    · 낱말처럼 공백이 없는 목표는 Space 로도 진행, 문장·장문은 끝까지 치면(오타가 있어도) Space 로 진행
//    · 남은(건너뛴) 글자와 조합 중이던 글자는 오타 수(errorCount)에 반영되어 정확도가 정직하게 내려간다
//  - 타수(CPM): 국내 표준 자소(타) 단위 — NFD 자소 1개 = 1타, 공백·문장부호·숫자도 1타
//  - 정확도: 정타 확정 수 / (정타 확정 수 + 최초 오타 수)
//  - 콤보/최고 콤보(스트릭), 글자별 오타 맵(charErrors, v2 예약 필드) 수집
//  - 다중 구간(segments): 단문 1개 / 낱말 여러 개 / 장문 여러 줄을 한 판으로 이어서 측정

export function countJamo(text) {
  // NFD 자소 분해: 한글 음절 → 초성+중성(+종성), 그 외 문자(공백·기호·영숫자)는 1타
  return Array.from(String(text == null ? "" : text).normalize("NFD")).length;
}

const MIN_ELAPSED_MS = 1200;
const IGNORED_INPUT = /[\r\n\t]/g;

export class TypingEngine {
  /**
   * @param {object} options
   *   input               숨김 <input> 요소 (없어도 동작)
   *   segments            구간 문자열 배열 (단문=문장 1개, 낱말=낱말 배열, 장문=줄 배열)
   *   ignoreLeadingSpace  낱말 모드: 낱말 앞에 습관적으로 누른 공백 무시
   *   onUpdate(snapshot)  매 입력마다
   *   onCharCommit(info)  확정 글자마다 { index, char, expected, ok }
   *   onSegmentComplete(index)  구간 완료(ready) 시
   *   onSegmentStart(index)     다음 구간으로 넘어갈 때
   *   onComplete(result)        마지막 구간에서 advance() 한 뒤 (판 완료)
   */
  constructor(options) {
    const opts = options || {};
    this.input = opts.input || null;
    this.ignoreLeadingSpace = !!opts.ignoreLeadingSpace;
    this.onUpdate = opts.onUpdate || function () {};
    this.onCharCommit = opts.onCharCommit || function () {};
    this.onSegmentComplete = opts.onSegmentComplete || function () {};
    this.onSegmentStart = opts.onSegmentStart || function () {};
    this.onComplete = opts.onComplete || function () {};
    this.segments = Array.isArray(opts.segments) ? opts.segments.slice() : [];
    this.reset(this.segments);
  }

  reset(segments) {
    if (Array.isArray(segments)) this.segments = segments.slice();
    this.segIndex = 0;
    this.target = this.segments[0] || "";
    this.loadSegmentState();
    this.stats = {
      jamo: 0,
      correct: 0,
      errors: 0,
      combo: 0,
      maxCombo: 0,
      startTime: 0,
      activeMs: 0, // 완료(ready) 상태로 멈춘 시간을 제외한 실제 입력 시간
      activeSince: 0,
      endTime: 0,
      charErrors: {}
    };
    this.finished = false;
    if (this.input) this.input.value = "";
    this.emitUpdate();
  }

  loadSegmentState() {
    this.committed = "";
    this.composing = "";
    this.status = new Array(this.target.length).fill("pending");
    this.errorIdx = new Set();
    this.ready = false;
    this.isComposing = false;
  }

  /* ---------- 타이머 (완료 상태에서 일시정지) ---------- */

  ensureStart() {
    if (!this.stats.startTime) {
      this.stats.startTime = Date.now();
      this.stats.activeSince = this.stats.startTime;
    }
  }

  pauseTimer() {
    const s = this.stats;
    if (s.activeSince) {
      s.activeMs += Math.max(0, Date.now() - s.activeSince);
      s.activeSince = 0;
    }
  }

  resumeTimer() {
    if (this.finished) return;
    if (this.stats.startTime && !this.stats.activeSince) {
      this.stats.activeSince = Date.now();
    }
  }

  activeElapsedMs() {
    const s = this.stats;
    return s.activeMs + (s.activeSince ? Math.max(0, Date.now() - s.activeSince) : 0);
  }

  getElapsedMs() {
    if (!this.stats.startTime) return 0;
    return Math.max(MIN_ELAPSED_MS, this.activeElapsedMs());
  }

  getCpm() {
    if (!this.stats.startTime) return 0;
    return Math.round(this.stats.jamo / (this.getElapsedMs() / 60000));
  }

  getAccuracy() {
    const attempts = this.stats.correct + this.stats.errors;
    if (!attempts) return 100;
    return Math.round((this.stats.correct / attempts) * 1000) / 10;
  }

  snapshot() {
    const lastWrong =
      this.committed.length > 0 && this.status[this.committed.length - 1] === "wrong";
    let wrongCount = 0;
    for (let i = 0; i < this.committed.length; i++) {
      if (this.status[i] === "wrong") wrongCount += 1;
    }
    const typedLen = this.committed.length + this.composing.length;
    return {
      segIndex: this.segIndex,
      segmentsCount: this.segments.length,
      target: this.target,
      committed: this.committed,
      composing: this.composing,
      status: this.status,
      cpm: this.getCpm(),
      accuracy: this.getAccuracy(),
      errors: this.stats.errors,
      combo: this.stats.combo,
      maxCombo: this.stats.maxCombo,
      jamo: this.stats.jamo,
      finished: this.finished,
      ready: this.ready,
      needsFix: lastWrong,
      wrongCount: wrongCount,
      atEnd: typedLen >= this.target.length,
      canAdvance: this.canAdvance()
    };
  }

  result() {
    return {
      cpm: this.getCpm(),
      accuracy: this.getAccuracy(),
      errorCount: this.stats.errors,
      maxCombo: this.stats.maxCombo,
      sessionDuration: Math.max(0, this.activeElapsedMs()),
      jamo: this.stats.jamo,
      charErrors: Object.assign({}, this.stats.charErrors)
    };
  }

  emitUpdate() {
    this.onUpdate(this.snapshot());
  }

  syncInput(nextValue) {
    if (!this.input) return;
    const desired = typeof nextValue === "string" ? nextValue : this.committed;
    if (this.input.value !== desired) this.input.value = desired;
  }

  allCommittedOk() {
    for (let i = 0; i < this.committed.length; i++) {
      if (this.status[i] !== "ok") return false;
    }
    return true;
  }

  /** 조합 글자가 목표의 남은 부분 전체를 정확히 덮는가 (앞선 확정 글자도 모두 정타일 때) */
  coversRemaining(rest) {
    const remain = this.target.length - this.committed.length;
    if (remain <= 0) return false;
    if (rest.length < remain) return false;
    if (rest.slice(0, remain) !== this.target.slice(this.committed.length)) return false;
    return this.allCommittedOk();
  }

  /* ---------- IME 조합 ---------- */

  compositionStart() {
    if (this.finished || this.ready) return;
    this.isComposing = true;
    this.ensureStart();
  }

  updateComposition(rawValue) {
    if (this.finished || this.ready) return;
    this.isComposing = true;
    let v = String(rawValue == null ? "" : rawValue).replace(IGNORED_INPUT, "");
    // 새 구간 첫 글자 앞에 스며든 공백(IME/모바일 키보드 잔여물)은 조합 표시에서도 제거
    if (this.ignoreLeadingSpace && this.committed.length === 0) {
      v = v.replace(/^\s+/, "");
    }
    if (v.length) this.ensureStart();
    if (v.length < this.committed.length) {
      this.deleteTo(v.length);
    }
    // 목표를 오타 포함으로 이미 다 채운 뒤의 추가 조합은 받지 않는다
    if (this.committed.length >= this.target.length) {
      this.composing = "";
      this.syncInput();
      this.emitUpdate();
      return;
    }
    const rest = v.slice(this.committed.length);

    // 마지막 음절이 아직 조합 중이어도, 목표 끝까지 정확히 닿으면 완료(ready) 상태로 전환한다.
    // 여기서 다음 구간으로 자동 이동하거나 input.value 를 비우지 않는다 (IME 조합 보호).
    if (this.coversRemaining(rest)) {
      this.composing = "";
      this.gradeText(rest);
      if (this.checkComplete()) return;
      this.syncInput();
      this.emitUpdate();
      return;
    }

    const remain = Math.max(0, this.target.length - this.committed.length);
    // 조합 중 글자는 화면 표시용으로만 잘라 놓는다 (input.value 는 건드리지 않음)
    this.composing = rest.slice(0, remain);
    this.emitUpdate();
  }

  /** 조합 확정(또는 비조합 입력·삭제)된 input.value 를 처리 */
  handleInput(rawValue, composing) {
    if (this.finished || this.ready) return;
    const v = String(rawValue == null ? "" : rawValue).replace(IGNORED_INPUT, "");
    if (composing) {
      this.updateComposition(v);
      return;
    }
    this.isComposing = false;
    this.composing = "";

    if (v.length < this.committed.length) {
      this.deleteTo(v.length);
      this.syncInput();
      this.emitUpdate();
      return;
    }

    let delta = v.slice(this.committed.length);
    if (this.ignoreLeadingSpace && this.committed.length === 0) {
      delta = delta.replace(/^\s+/, "");
    }
    if (delta.length === 0) {
      this.syncInput();
      this.emitUpdate();
      return;
    }
    this.ensureStart();
    this.gradeText(delta);
    if (this.checkComplete()) return;
    this.syncInput();
    this.emitUpdate();
  }

  /** 가상 키보드(클릭) 입력: 전체 텍스트와 "조합 중 음절 시작 위치"를 받는다 */
  setVirtualValue(text, composingStart) {
    if (this.finished || this.ready) return;
    let v = String(text == null ? "" : text).replace(IGNORED_INPUT, "");
    let rawStart = typeof composingStart === "number" ? composingStart : v.length;
    // 새 구간 첫 글자 앞에 스며든 공백(가상 키보드 Space 잔여물 등) 제거
    if (this.ignoreLeadingSpace && this.committed.length === 0) {
      const lead = v.match(/^\s+/);
      if (lead) {
        const cut = lead[0].length;
        v = v.slice(cut);
        rawStart = Math.max(0, rawStart - cut);
      }
    }
    if (v.length) this.ensureStart();
    if (v.length < this.committed.length) {
      this.deleteTo(v.length);
    }
    let start = rawStart;
    start = Math.max(this.committed.length, Math.min(start, v.length));

    const previewRest = v.slice(this.committed.length);
    if (this.coversRemaining(previewRest)) {
      start = v.length; // 목표 끝까지 정확히 닿으면 남은 조합 글자도 확정으로 판정
    }
    const commitPart = v.slice(this.committed.length, start);
    if (commitPart) {
      this.gradeText(commitPart);
      if (this.checkComplete()) return;
    }
    const rest = v.slice(this.committed.length);
    const remain = Math.max(0, this.target.length - this.committed.length);
    this.composing = rest.slice(0, remain);
    this.syncInput(this.committed + this.composing);
    this.emitUpdate();
  }

  deleteTo(len) {
    len = Math.max(0, Math.min(len, this.committed.length));
    for (let i = this.committed.length - 1; i >= len; i--) {
      this.status[i] = "pending";
    }
    this.committed = this.committed.slice(0, len);
  }

  gradeText(text) {
    const chars = Array.from(text);
    for (let k = 0; k < chars.length; k++) {
      if (this.committed.length >= this.target.length) break;
      const ch = chars[k];
      const idx = this.committed.length;
      const expected = this.target[idx];
      this.committed += ch;
      this.stats.jamo += countJamo(ch);
      if (ch === expected) {
        this.status[idx] = "ok";
        this.stats.correct += 1;
        this.stats.combo += 1;
        if (this.stats.combo > this.stats.maxCombo) this.stats.maxCombo = this.stats.combo;
        this.onCharCommit({ index: idx, char: ch, expected: expected, ok: true });
      } else {
        this.status[idx] = "wrong";
        if (!this.errorIdx.has(idx)) {
          this.errorIdx.add(idx);
          this.stats.errors += 1;
          this.stats.charErrors[expected] = (this.stats.charErrors[expected] || 0) + 1;
        }
        this.stats.combo = 0;
        this.onCharCommit({ index: idx, char: ch, expected: expected, ok: false });
        // 오타가 나도 멈추지 않는다: 빨간 표시만 남기고 그대로 이어서 입력할 수 있다
      }
    }
  }

  hasWrong() {
    for (let i = 0; i < this.status.length; i++) {
      if (this.status[i] === "wrong") return true;
    }
    return false;
  }

  /** 목표를 모두 정타로 채웠으면 자동 이동 대신 완료(ready) 상태로 들어간다 */
  checkComplete() {
    if (this.finished) return false;
    if (this.ready) return true;
    if (this.committed.length < this.target.length) return false;
    for (let i = 0; i < this.status.length; i++) {
      if (this.status[i] !== "ok") return false;
    }
    this.ready = true;
    this.composing = "";
    this.isComposing = false;
    this.pauseTimer(); // Space/Enter 대기 시간은 타수에서 제외
    this.onSegmentComplete(this.segIndex);
    this.emitUpdate();
    return true;
  }

  isReady() {
    return this.ready && !this.finished;
  }

  /** 글자를 1개 이상 입력했으면(조합 중 포함) 오타·미완성 상태에서도 다음 구간으로 진행할 수 있다 */
  canAdvance() {
    if (this.finished) return false;
    if (this.ready) return true;
    return this.committed.length > 0 || this.composing.length > 0;
  }

  /**
   * Space 로도 진행할 수 있는지:
   *  - 완료(ready) 상태
   *  - 목표에 공백이 없는 구간(낱말) → 1글자 이상 입력했으면 언제든
   *  - 목표 끝까지 입력했거나(오타 포함) 조합 글자가 끝까지 닿았을 때
   *  - 문장 중간(아직 칠 글자가 남음)이면 Space 는 입력 글자로 둔다
   */
  canAdvanceWithSpace() {
    if (this.finished) return false;
    if (this.ready) return true;
    if (!this.canAdvance()) return false;
    if (this.target.indexOf(" ") === -1) return true;
    if (this.committed.length >= this.target.length) return true;
    if (this.composing && this.committed.length + this.composing.length >= this.target.length) return true;
    return false;
  }

  /**
   * 완성되지 않은 구간을 진행할 때: 조합 중이던 글자를 확정 판정하고,
   * 남은(건너뛴) 글자는 미입력 오타로 오타 수에 반영한다(정확도 정직 계산).
   */
  finalizeIncomplete() {
    if (this.composing) {
      const rest = this.composing;
      this.composing = "";
      this.isComposing = false;
      this.gradeText(rest);
    }
    for (let i = this.committed.length; i < this.target.length; i++) {
      this.status[i] = "missed";
      const expected = this.target[i];
      this.stats.errors += 1;
      this.stats.combo = 0;
      this.stats.charErrors[expected] = (this.stats.charErrors[expected] || 0) + 1;
    }
  }

  isLastSegment() {
    return this.segIndex >= this.segments.length - 1;
  }

  /**
   * 완료(ready) 상태 또는 오타·미완성 상태(1글자 이상 입력)에서 다음 구간으로 이동하거나 판을 끝낸다.
   * @param {object} [opts] { keepInput: true } → input.value 를 건드리지 않는다 (IME 조합 중 호출 시)
   */
  advance(opts) {
    if (this.finished) return false;
    if (!this.canAdvance()) return false;
    const keepInput = !!(opts && opts.keepInput);
    if (!this.ready) this.finalizeIncomplete();
    const doneIndex = this.segIndex;
    if (doneIndex >= this.segments.length - 1) {
      this.finish(keepInput);
      return true;
    }
    this.segIndex += 1;
    this.target = this.segments[this.segIndex];
    this.loadSegmentState();
    if (this.input && !keepInput) this.input.value = "";
    this.resumeTimer();
    this.onSegmentStart(this.segIndex);
    this.emitUpdate();
    return true;
  }

  /** 현재 구간 건너뛰기 (마지막 구간이면 false) */
  skipSegment() {
    if (this.finished) return false;
    if (this.segIndex >= this.segments.length - 1) return false;
    this.segIndex += 1;
    this.target = this.segments[this.segIndex];
    this.loadSegmentState();
    if (this.input) this.input.value = "";
    this.resumeTimer();
    this.onSegmentStart(this.segIndex);
    this.emitUpdate();
    return true;
  }

  finish(keepInput) {
    if (this.finished) return;
    this.pauseTimer();
    this.stats.endTime = Date.now();
    this.finished = true;
    this.ready = false;
    if (this.input && !keepInput) this.input.value = "";
    this.emitUpdate();
    this.onComplete(this.result());
  }
}
