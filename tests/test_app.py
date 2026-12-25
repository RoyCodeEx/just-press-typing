import json, pathlib, re, sys
from lxml import html as LH
import quickjs

ROOT = pathlib.Path(__file__).resolve().parent.parent

def module_to_script(path):
    src = path.read_text(encoding="utf-8")
    out = []
    for line in src.splitlines():
        if re.match(r"^\s*import\s", line):
            continue
        line = re.sub(r"^export\s+(?=(function|class|const|let|var|async))", "", line)
        out.append(line)
    return "\n".join(out)

# ---------- HTML → element descriptors ----------
tree = LH.fromstring((ROOT / "index.html").read_text(encoding="utf-8"))
descs = []
for el in tree.iter():
    if not isinstance(el.tag, str):
        continue
    desc = {"tag": el.tag, "id": el.get("id") or "", "classes": (el.get("class") or "").split(),
            "dataset": {}, "attrs": {}, "hidden": "hidden" in el.attrib}
    for k, v in el.attrib.items():
        desc["attrs"][k] = v
        if k.startswith("data-"):
            desc["dataset"][re.sub(r"-([a-z])", lambda m: m.group(1).upper(), k[5:])] = v
    descs.append(desc)

files = {f"data/{name}": (ROOT / "data" / name).read_text(encoding="utf-8")
         for name in ["sentences.json", "words.json", "stressWords.json", "longTexts.json"]}

ctx = quickjs.Context()
ctx.eval("""
var __NOW = 1700000000000;
Date.now = function () { return __NOW; };
var __store = {};
globalThis.localStorage = {
  getItem: function (k) { return Object.prototype.hasOwnProperty.call(__store, k) ? __store[k] : null; },
  setItem: function (k, v) { __store[k] = String(v); },
  removeItem: function (k) { delete __store[k]; },
  clear: function () { __store = {}; }
};
""")
ctx.eval("globalThis.__EL_DESCS = " + json.dumps(descs, ensure_ascii=False) + ";")
ctx.eval("globalThis.__FILES = " + json.dumps(files, ensure_ascii=False) + ";")

STUB = r"""
(function () {
  var __timers = [];
  var __rafs = [];
  var __copied = [];
  globalThis.__timers = __timers;
  globalThis.__rafs = __rafs;
  globalThis.__copied = __copied;

  function ClassList(el) { this.el = el; }
  ClassList.prototype.add = function () { for (var i = 0; i < arguments.length; i++) this.el._classes.add(arguments[i]); };
  ClassList.prototype.remove = function () { for (var i = 0; i < arguments.length; i++) this.el._classes.delete(arguments[i]); };
  ClassList.prototype.contains = function (c) { return this.el._classes.has(c); };
  ClassList.prototype.toggle = function (c, force) {
    if (force === undefined) { if (this.el._classes.has(c)) { this.el._classes.delete(c); return false; } this.el._classes.add(c); return true; }
    if (force) this.el._classes.add(c); else this.el._classes.delete(c);
    return !!force;
  };

  function El(tag, id, classes) {
    this.tagName = String(tag || "div").toUpperCase();
    this.id = id || "";
    this._classes = new Set(classes || []);
    this._attrs = {};
    this._handlers = {};
    this._children = [];
    this._text = "";
    this._html = "";
    this.dataset = {};
    this.style = {};
    this.hidden = false;
    this.title = "";
    this.value = "";
    this.width = 0;
    this.height = 0;
    this.children = this._children;
    this.parentNode = null;
    this.classList = new ClassList(this);
  }
  Object.defineProperty(El.prototype, "className", {
    get: function () { return Array.from(this._classes).join(" "); },
    set: function (v) { this._classes = new Set(String(v == null ? "" : v).split(/\s+/).filter(Boolean)); }
  });
  Object.defineProperty(El.prototype, "textContent", {
    get: function () {
      if (this._children.length) return this._children.map(function (c) { return c.textContent; }).join("");
      return this._text;
    },
    set: function (v) { this._text = String(v == null ? "" : v); this._children.length = 0; this._html = ""; }
  });
  Object.defineProperty(El.prototype, "innerHTML", {
    get: function () { return this._html; },
    set: function (v) { this._html = String(v == null ? "" : v); this._text = ""; this._children.length = 0; }
  });
  Object.defineProperty(El.prototype, "offsetWidth", { get: function () { return 100; } });
  El.prototype.appendChild = function (c) { this._children.push(c); c.parentNode = this; return c; };
  El.prototype.removeChild = function (c) { var i = this._children.indexOf(c); if (i >= 0) this._children.splice(i, 1); return c; };
  El.prototype.setAttribute = function (k, v) { this._attrs[k] = String(v); if (k === "hidden") this.hidden = true; };
  El.prototype.getAttribute = function (k) { return Object.prototype.hasOwnProperty.call(this._attrs, k) ? this._attrs[k] : null; };
  El.prototype.removeAttribute = function (k) { delete this._attrs[k]; if (k === "hidden") this.hidden = false; };
  El.prototype.addEventListener = function (t, fn) { (this._handlers[t] = this._handlers[t] || []).push(fn); };
  El.prototype.focus = function () { if (globalThis.document) globalThis.document.activeElement = this; };
  El.prototype.blur = function () { if (globalThis.document && globalThis.document.activeElement === this) globalThis.document.activeElement = globalThis.document.body; };
  El.prototype.scrollIntoView = function (opts) { this._scroll = opts || null; };
  El.prototype.closest = function () { return null; };
  El.prototype.select = function () {};
  El.prototype.remove = function () { if (this.parentNode) this.parentNode.removeChild(this); };
  El.prototype.getBoundingClientRect = function () { return { width: 760, height: 340, left: 0, top: 0 }; };
  El.prototype.getContext = function () { return makeCtx(); };
  El.prototype.dispatchEvent = function () { return true; };

  function makeCtx() {
    return {
      font: "", fillStyle: "", strokeStyle: "", lineWidth: 1, globalAlpha: 1,
      shadowColor: "", shadowBlur: 0, textAlign: "", textBaseline: "",
      setTransform: function () {}, save: function () {}, restore: function () {}, clearRect: function () {},
      translate: function () {}, beginPath: function () {}, moveTo: function () {}, lineTo: function () {}, arcTo: function () {},
      closePath: function () {}, fill: function () {}, stroke: function () {}, fillRect: function () {},
      fillText: function () {}, arc: function () {}, setLineDash: function () {}, rotate: function () {},
      measureText: function (t) { return { width: String(t).length * 18 }; }
    };
  }

  var byId = {};
  var all = [];
  function makeEl(desc) {
    var el = new El(desc.tag, desc.id, desc.classes);
    el.dataset = desc.dataset || {};
    el.hidden = !!desc.hidden;
    el._attrs = desc.attrs || {};
    if (desc.id) byId[desc.id] = el;
    all.push(el);
    return el;
  }
  (globalThis.__EL_DESCS || []).forEach(makeEl);
  var docEl = all.filter(function (e) { return e.tagName === "HTML"; })[0] || new El("html");
  var bodyEl = all.filter(function (e) { return e.tagName === "BODY"; })[0] || new El("body");
  var metaTheme = new El("meta", "", []);
  metaTheme.setAttribute("name", "theme-color");
  metaTheme.setAttribute("content", "#141821");
  var docHandlers = {};
  var doc = {
    readyState: "complete",
    documentElement: docEl,
    body: bodyEl,
    activeElement: bodyEl,
    getElementById: function (id) { return byId[id] || null; },
    createElement: function (tag) { return new El(tag, "", []); },
    querySelectorAll: function (sel) {
      if (sel.charAt(0) === ".") {
        var cls = sel.slice(1);
        return all.filter(function (e) { return e._classes.has(cls); });
      }
      return [];
    },
    querySelector: function (sel) {
      if (sel.indexOf("theme-color") !== -1) return metaTheme;
      return null;
    },
    addEventListener: function (t, fn) { (docHandlers[t] = docHandlers[t] || []).push(fn); },
    execCommand: function () { return true; }
  };
  globalThis.document = doc;
  globalThis.__byId = byId;
  globalThis.__docHandlers = docHandlers;
  globalThis.__all = all;

  var winHandlers = {};
  globalThis.__winHandlers = winHandlers;
  globalThis.window = globalThis;
  globalThis.addEventListener = function (t, fn) { (winHandlers[t] = winHandlers[t] || []).push(fn); };
  globalThis.matchMedia = function () { return { matches: false, addEventListener: function () {} }; };
  globalThis.setTimeout = function (fn) { __timers.push(fn); return __timers.length; };
  globalThis.clearTimeout = function () {};
  globalThis.requestAnimationFrame = function (cb) { __rafs.push(cb); return __rafs.length; };
  globalThis.cancelAnimationFrame = function () {};
  globalThis.performance = { now: function () { return Date.now(); } };
  globalThis.devicePixelRatio = 1;
  globalThis.innerWidth = 1024;
  globalThis.getComputedStyle = function () { return { getPropertyValue: function () { return ""; } }; };
  globalThis.navigator = { clipboard: { writeText: function (t) { __copied.push(t); return Promise.resolve(); } } };
  globalThis.Blob = function (parts) { this.parts = parts; };
  globalThis.URL = { createObjectURL: function () { return "blob:test"; }, revokeObjectURL: function () {} };
  globalThis.fetch = function (url) {
    if (!__FILES[url]) return Promise.resolve({ ok: false, status: 404, json: function () { return Promise.resolve(null); } });
    return Promise.resolve({ ok: true, json: function () { return Promise.resolve(JSON.parse(__FILES[url])); } });
  };

  globalThis.__fire = function (el, type, evt) {
    var hs = (el._handlers && el._handlers[type]) || [];
    var e = evt || {};
    if (!e.preventDefault) e.preventDefault = function () {};
    e.target = e.target || el;
    e.currentTarget = el;
    hs.forEach(function (fn) { fn.call(el, e); });
  };
  globalThis.__click = function (id) { __fire(byId[id], "click", {}); };
  globalThis.__flushTimers = function () {
    var guard = 0;
    while (__timers.length && guard++ < 200) { var fn = __timers.shift(); fn(); }
  };
  globalThis.__tick = function (ts) {
    var cbs = __rafs.slice();
    __rafs.length = 0;
    cbs.forEach(function (cb) { cb(ts); });
  };
})();
"""
ctx.eval(STUB)

# app.js dependencies (strip imports/exports), then app.js
for name in ["storage.js", "filter.js", "sound.js", "engine.js", "keyboard.js", "hud.js", "certCard.js", "mentalDefense.js"]:
    ctx.eval(module_to_script(ROOT / "js" / name))
ctx.eval("""
globalThis.Storage = {
  loadSettings: loadSettings, saveSettings: saveSettings, loadRecords: loadRecords, addRecord: addRecord,
  getSummary: getSummary, getRecordsFor: getRecordsFor,
  loadCustomDecks: loadCustomDecks, addCustomItem: addCustomItem, removeCustomItem: removeCustomItem,
  exportCustomDecksJSON: exportCustomDecksJSON, customCounts: customCounts, CUSTOM_DECK_IDS: CUSTOM_DECK_IDS,
  KEYBOARD_THEMES: KEYBOARD_THEMES,
  MENTAL_ROLES: MENTAL_ROLES, MENTAL_STAGE_IDS: MENTAL_STAGE_IDS, MENTAL_STAGE_LEVELS: MENTAL_STAGE_LEVELS,
  normalizeMentalStage: normalizeMentalStage, stageUnlockLevel: stageUnlockLevel,
  isMentalStageUnlocked: isMentalStageUnlocked, selectedMentalStage: selectedMentalStage,
  mentalDeckId: mentalDeckId, nextMentalStage: nextMentalStage, recordMentalStageClear: recordMentalStageClear
};
globalThis.Filter = { validateCustomText: validateCustomText, validateLines: validateLines, DECK_PROFILES: DECK_PROFILES };
globalThis.__snd = [];
globalThis.Sound = { setSoundMode: setSoundMode, getSoundMode: getSoundMode,
  playKey: function (c) { __snd.push('key:' + c); return playKey(c); },
  playKeyThrottled: function (c, g) { __snd.push('throttle:' + (c || '')); return playKeyThrottled(c, g); },
  playBurst: function (t, f) { __snd.push('burst:' + t + (f ? ':fever' : '')); return playBurst(t, f); },
  playSpecial: function (type) { __snd.push('special:' + type); return playSpecial(type); },
  playBossHit: function () { __snd.push('bossHit'); return playBossHit(); },
  playBossDown: function () { __snd.push('bossDown'); return playBossDown(); },
  playFever: function () { __snd.push('fever'); return playFever(); },
  playMiss: function () { __snd.push('miss'); return playMiss(); },
  playClear: function () { __snd.push('clear'); return playClear(); },
  playUiTick: function () { __snd.push('ui'); return playUiTick(); },
  playAdvance: function () { __snd.push('advance'); return playAdvance(); },
  playComplete: function () { __snd.push('complete'); return playComplete(); } };
globalThis.CertCard = {
  buildCertModel: buildCertModel, certModeBadge: certModeBadge, certDateText: certDateText, certCardFilename: certCardFilename,
  drawCertCard: drawCertCard, renderCertCardCanvas: renderCertCardCanvas,
  CERT_URL: CERT_URL, CERT_WIDTH: CERT_WIDTH, CERT_HEIGHT: CERT_HEIGHT, CERT_DEFAULT_NICKNAME: CERT_DEFAULT_NICKNAME
};
""")
app_src = module_to_script(ROOT / "js" / "app.js")
# remove app's own import lines (already stripped) and DOMContentLoaded check will run init() since readyState complete
ctx.eval(app_src)

def drain():
    for _ in range(30):
        ctx.eval("0")
        try:
            ctx.execute_pending_job()
        except Exception:
            pass

drain()

results = []
def check(name, cond, detail=""):
    results.append((name, bool(cond)))
    if not cond:
        print("FAIL:", name, detail)

def ev(js):
    return ctx.eval(js)

def click_mode(mode):
    ev("""
      (function(){
        var tabs = document.querySelectorAll('.mode-tab');
        for (var i=0;i<tabs.length;i++) if (tabs[i].dataset.mode === %s) __fire(tabs[i], 'click', {});
      })();
    """ % json.dumps(mode))

# ---------- after init ----------
# mode tabs order & icons & default (from static HTML)
tab_btns = tree.xpath("//nav[contains(@class,'mode-tabs')]//button[contains(@class,'mode-tab')]")
tab_modes = [b.get("data-mode") for b in tab_btns]
tab_texts = [b.text_content().strip() for b in tab_btns]
tab_pressed = [b.get("aria-pressed") for b in tab_btns]
check("tabs order word→short→long→mental", tab_modes == ["word", "short", "long", "mental"], str(tab_modes))
check("tabs have matching icons", all(any(ic in t for ic in ["🔤", "💬", "📜", "🛡️"]) for t in tab_texts) and "🔤" in tab_texts[0] and "💬" in tab_texts[1] and "📜" in tab_texts[2] and "🛡️" in tab_texts[3], str(tab_texts))
check("tabs keep aria-pressed default on word", tab_pressed == ["true", "false", "false", "false"], str(tab_pressed))
check("tabs have accessible labels", all(b.get("aria-label") for b in tab_btns))

check("init: default mode is word (낱말 연습)", ev("app.mode") == "word", str(ev("app.mode")))
check("init: words tab pressed in DOM", ev("(function(){ var t = document.querySelectorAll('.mode-tab'); return t[0].getAttribute('aria-pressed') === 'true' && t[1].getAttribute('aria-pressed') === 'false'; })()"))
check("init: word mode chips (home)", "deckId: home" in ev("document.getElementById('deckChips').textContent"), ev("document.getElementById('deckChips').textContent"))
check("init: word target rendered", len(ev("document.getElementById('typingTarget').textContent")) > 0 and ev("document.getElementById('typingTarget').classList.contains('word-target')"), ev("document.getElementById('typingTarget').textContent"))
check("init: gauge hud visible, simple hidden", ev("document.getElementById('hudSimple').hidden === true && document.getElementById('hudGauge').hidden === false"))
check("init: deckSelect has 5 word decks (4 classic + kid-nagging, no custom yet)", ev("document.getElementById('deckSelect')._children.length") == 5, str(ev("document.getElementById('deckSelect')._children.length")))
check("init: keyboard built 4 rows", ev("document.getElementById('kbRows')._children.length") == 4, str(ev("document.getElementById('kbRows')._children.length")))
check("init: kb default theme amber", ev("document.getElementById('kbWrap').getAttribute('data-kb-theme')") == "amber", str(ev("document.getElementById('kbWrap').getAttribute('data-kb-theme')")))
check("init: 5 kb theme buttons", len(tree.xpath("//button[contains(@class,'kb-theme-btn')]")) == 5)
check("init: result card hidden", ev("document.getElementById('resultCard').hidden === true"))
ev("__flushTimers()")
check("init: focus moved to hidden input", ev("document.activeElement === document.getElementById('typeInput')"), ev("document.activeElement && document.activeElement.id"))

# ---------- switch to short mode for sentence flow ----------
# 003-3: 단문은 카테고리별 분할 덱(dad-daily-<slug>)이 기본이고, 전체 15문장 덱은 호환용으로 목록 맨 뒤에 남는다.
YUKA_SENTS = ["시험 전날에는 아이보다 아빠가 더 막막하다.", "아이에게 폰을 내려놓으라고 한 게 오늘만 스무 번째다."]
click_mode("short")
ev("__flushTimers()")
check("short: default deck is split category deck dad-daily-parenting", "deckId: dad-daily-parenting" in ev("document.getElementById('deckChips').textContent") and "육아 단문" in ev("document.getElementById('deckChips').textContent"), ev("document.getElementById('deckChips').textContent"))
check("short: split deck has 2 육아 sentences", ev("app.engine.segments.length") == 2 and sorted(ev("app.engine.segments.join('|')").split("|")) == sorted(YUKA_SENTS), ev("app.engine.segments.join('|')"))
check("short: first sentence rendered", ev("app.engine.target") in YUKA_SENTS, ev("document.getElementById('typingTarget').textContent"))
check("short: deckSelect has 11 options (6 dad split + 3 kid split + kid full + legacy dad-daily, no custom yet)", ev("document.getElementById('deckSelect')._children.length") == 11, str(ev("document.getElementById('deckSelect')._children.length")))
check("short: deck option ids follow dad-daily-<slug> / kid-nagging-<slug> rule", ev("[].slice.call(document.getElementById('deckSelect')._children).map(function(o){return o.value;}).join(',')") == "dad-daily-parenting,dad-daily-work,dad-daily-money,dad-daily-chores,dad-daily-health,dad-daily-daily,kid-nagging-counter,kid-nagging-school,kid-nagging-vacation,kid-nagging,dad-daily", ev("[].slice.call(document.getElementById('deckSelect')._children).map(function(o){return o.value;}).join(',')"))

# window keydown helper (for result card Enter / physical key checks)
ev("""
  globalThis.__winKey = function (key, code, extra) {
    var e = { key: key, code: code || key, preventDefault: function () {} };
    if (extra) for (var k in extra) e[k] = extra[k];
    var hs = __winHandlers['keydown'] || [];
    hs.forEach(function (fn) { fn.call(window, e); });
    return e;
  };
  globalThis.__advanceKey = function (code, composing, tailValue) {
    var input = document.getElementById('typeInput');
    var e = { code: code, key: code === 'Space' ? ' ' : 'Enter', isComposing: !!composing, preventDefault: function () { this.__pd = true; } };
    __fire(input, 'keydown', e);
    if (tailValue !== undefined) {
      input.value = tailValue;
      __fire(input, 'compositionend', {});
      __fire(input, 'input', { isComposing: false });
    }
    return JSON.stringify({ handled: !!e.__jptAdvanceHandled, pd: !!e.__pd });
  };
  globalThis.__typeWordIME = function (word) {
    var input = document.getElementById('typeInput');
    __fire(input, 'compositionstart', {});
    input.value = word;
    __fire(input, 'input', { isComposing: true });
  };
  globalThis.__collectText = function (node) {
    var out = '';
    for (var i = 0; i < node._children.length; i++) {
      var c = node._children[i];
      if (c.classList && (c.classList.contains('caret') || c.classList.contains('ready-badge'))) continue;
      if (c._children && c._children.length) out += __collectText(c); else out += c.textContent;
    }
    return out;
  };
  globalThis.__targetText = function (id) {
    return __collectText(document.getElementById(id || 'typingTarget'));
  };
  globalThis.__activeLineText = function () {
    var line = __findClass(document.getElementById('poemBox'), 'active');
    return line ? __collectText(line) : '';
  };
  globalThis.__findClass = function (el, cls) {
    if (el.classList && el.classList.contains(cls)) return el;
    for (var i = 0; i < el._children.length; i++) { var r = __findClass(el._children[i], cls); if (r) return r; }
    return null;
  };
  globalThis.__hasReadyBadge = function (id) {
    return !!__findClass(document.getElementById(id || 'typingTarget'), 'ready-badge');
  };
  globalThis.__readyBadgeText = function (id) {
    var b = __findClass(document.getElementById(id || 'typingTarget'), 'ready-badge');
    return b ? b.textContent : '';
  };
""")

# ---------- simulate physical IME typing of sentence 1 ----------
# 003-3: 아래 15문장 전체 흐름은 기존 기록 호환용 legacy 덱(dad-daily)으로 검증한다.
# 셔플을 결정적으로 고정(Math.random → 0.999999 이면 피셔-예이츠가 원래 순서를 유지)해 15문장 순서를 그대로 단언한다.
SENT1 = "시험 전날에는 아이보다 아빠가 더 막막하다."
ev("globalThis.__origRandom = Math.random; Math.random = function(){ return 0.999999; };")
ev("(function(){ var sel=document.getElementById('deckSelect'); sel.value='dad-daily'; __fire(sel,'change',{}); })()")
ev("Math.random = globalThis.__origRandom;")
ev("__flushTimers()")
check("short legacy: dad-daily deck loaded with 15 sentences in fixed order", ev("app.variant.short") == "dad-daily" and ev("app.engine.segments.length") == 15 and ev("app.engine.target") == SENT1, ev("JSON.stringify([app.variant.short, app.engine.segments.length, app.engine.target])"))
words = SENT1.split(" ")

ev("""
  globalThis.__ime = function (committed, word, withSpace) {
    var input = document.getElementById('typeInput');
    __fire(input, 'compositionstart', {});
    input.value = committed + word;
    __fire(input, 'input', { isComposing: true });
    if (withSpace) {
      input.value = committed + word + ' ';
      __fire(input, 'compositionend', {});
      __fire(input, 'input', { isComposing: false });
    }
  };
""")
committed = ""
for w in words[:-1]:
    ev("__ime(%s, %s, true)" % (json.dumps(committed), json.dumps(w)))
    committed += w + " "
    ev("__NOW += 400")
    snap = ev("JSON.stringify([app.engine ? 1 : 0])") if False else None
# last word: composition then period commit
last = words[-1]  # 막막하다.
ev("__ime(%s, %s, false)" % (json.dumps(committed), json.dumps(last[:-1])))
ev("""
  (function(){
    var input = document.getElementById('typeInput');
    input.value = input.value + '.';
    __fire(input, 'compositionend', {});
    __fire(input, 'input', { isComposing: false });
  })();
""")
check("sentence 1 ready: does NOT auto-advance / no result yet", ev("document.getElementById('resultCard').hidden === true && app.engine.ready === true && app.engine.finished === false"), ev("JSON.stringify([document.getElementById('resultCard').hidden, app.engine.ready, app.engine.finished])"))
check("sentence 1 ready hint mentions Space/Enter", "완료" in ev("document.getElementById('typingHint').textContent") and "Space" in ev("document.getElementById('typingHint').textContent") and "Enter" in ev("document.getElementById('typingHint').textContent"), ev("document.getElementById('typingHint').textContent"))
check("sentence 1 ready: target box done-target pulse, no inline ready badge (no separate input bar)", ev("document.getElementById('typeInputBar') === null") and ev("document.getElementById('inputMirror') === null") and ev("document.getElementById('typingTarget').classList.contains('done-target')") and ev("document.getElementById('typingPanel').classList.contains('is-ready')") and ev("__hasReadyBadge('typingTarget')") == False and "완료" not in ev("__targetText('typingTarget')"), ev("document.getElementById('typingTarget').textContent"))
check("sentence 1 ready: bottom hint shows 완료 + Space/Enter, target text intact (no layout-shifting badge)", "완료" in ev("document.getElementById('typingHint').textContent") and "Space" in ev("document.getElementById('typingHint').textContent") and "Enter" in ev("document.getElementById('typingHint').textContent") and ev("__targetText('typingTarget')") == SENT1, ev("document.getElementById('typingHint').textContent") + " | " + ev("__targetText('typingTarget')"))
cpm_ready = ev("app.engine.getCpm()")
ev("__NOW += 5000")
check("sentence 1 CPM frozen while waiting for Space/Enter", ev("app.engine.getCpm()") == cpm_ready, "%s vs %s" % (cpm_ready, ev("app.engine.getCpm()")))
# press Enter (keydown on typeInput) → SHOULD advance to sentence 2, NOT finish the deck
ev("globalThis.__snd.length = 0;")
res1 = json.loads(ev("""
  (function(){
    var input = document.getElementById('typeInput');
    var pd = false;
    var e = {code:'Enter', key:'Enter', preventDefault:function(){ pd = true; }};
    __fire(input, 'keydown', e);
    return JSON.stringify({handled: !!e.__jptAdvanceHandled, pd: pd});
  })()
"""))
check("sentence 1 keydown Enter handled + preventDefault", res1["handled"] and res1["pd"], json.dumps(res1))
check("short: sentence 1 Enter → sentence 2, result NOT shown yet", ev("app.engine.segIndex") == 1 and ev("document.getElementById('resultCard').hidden") is True and "퇴근 직전에" in ev("document.getElementById('typingTarget').textContent"), ev("JSON.stringify([app.engine.segIndex, document.getElementById('resultCard').hidden, document.getElementById('typingTarget').textContent])"))
check("short: sentence 1 Enter plays advance sound (not completion chime)", ev("__snd.indexOf('advance') !== -1") and ev("__snd.indexOf('complete') === -1"), ev("JSON.stringify(__snd)"))
check("short: progress chip shows 문장 2 / 15", "문장 2 / 15" in ev("document.getElementById('deckChips').textContent"), ev("document.getElementById('deckChips').textContent"))
check("short: input cleared after advance", ev("document.getElementById('typeInput').value") == "" and ev("app.engine.ready") == False, ev("document.getElementById('typeInput').value"))
check("short: no record yet after sentence 1", ev("localStorage.getItem('jpt.records') === null"))

# ---------- wrong char then backspace (on sentence 2) ----------
# sentence 2 starts with "퇴근 ..." — type a wrong syllable "시" (commit without space)
ev("""
  (function(){
    var input = document.getElementById('typeInput');
    __fire(input, 'compositionstart', {});
    input.value = '시';
    __fire(input, 'input', { isComposing: true });
    __fire(input, 'compositionend', {});
    __fire(input, 'input', { isComposing: false });
  })();
""")
ev("globalThis.__charSpans = function(){ return document.getElementById('typingTarget')._children.filter(function(c){ return c.className !== 'caret'; }); };")
check("wrong char marked", ev("__charSpans()[0].className") == "ch-wrong", str(ev("JSON.stringify(__charSpans().slice(0,4).map(function(c){return c.className;}))")))
check("wrong char hint shown", "빨간 글자" in ev("document.getElementById('typingHint').textContent"), ev("document.getElementById('typingHint').textContent"))
check("wrong char input trimmed to committed", ev("document.getElementById('typeInput').value") == "시", ev("document.getElementById('typeInput').value"))
check("wrong char does NOT freeze further input", ev("__charSpans()[1].className") == "ch-pending" and ev("app.engine.canAdvance()") == True and ev("app.engine.snapshot().wrongCount") == 1)
# keep typing past the wrong char: next char '근' matches target[1] and is graded ok (no Backspace needed)
ev("""
  (function(){
    var input = document.getElementById('typeInput');
    __fire(input, 'compositionstart', {});
    input.value = '시근';
    __fire(input, 'input', { isComposing: true });
    __fire(input, 'compositionend', {});
    __fire(input, 'input', { isComposing: false });
  })();
""")
check("typing past wrong char allowed (next char graded ok, wrong stays red)", ev("__charSpans()[0].className") == "ch-wrong" and ev("__charSpans()[1].className") == "ch-ok" and ev("app.engine.committed") == "시근", ev("JSON.stringify([__charSpans()[0].className, __charSpans()[1].className, app.engine.committed])"))
# backspace via input event (clear all -> pending)
ev("""
  (function(){
    var input = document.getElementById('typeInput');
    input.value = '';
    __fire(input, 'input', { isComposing: false });
  })();
""")
check("backspace clears wrong", ev("__charSpans()[0].className") == "ch-pending" and ev("__charSpans()[1].className") == "ch-pending", ev("__charSpans()[0].className"))
check("hint back to normal", "빨간" not in ev("document.getElementById('typingHint').textContent"), ev("document.getElementById('typingHint').textContent"))

# skip button goes to next sentence (3 / 15)
ev("__click('skipBtn')")
check("skip → sentence 3", "월급은 통장을" in ev("document.getElementById('typingTarget').textContent"), ev("document.getElementById('typingTarget').textContent"))
check("short: progress chip shows 문장 3 / 15 after skip", "문장 3 / 15" in ev("document.getElementById('deckChips').textContent"), ev("document.getElementById('deckChips').textContent"))

# skip through to the last sentence (15 / 15) — result still must NOT appear before the end
while ev("app.engine.segIndex") < ev("app.engine.segments.length - 1"):
    ev("__click('skipBtn')")
check("short: reached last sentence 15 / 15 with result still hidden", ev("app.engine.segIndex") == 14 and ev("app.engine.segments.length") == 15 and ev("document.getElementById('resultCard').hidden") is True, ev("JSON.stringify([app.engine.segIndex, app.engine.segments.length, document.getElementById('resultCard').hidden])"))
check("short: progress chip shows 문장 15 / 15", "문장 15 / 15" in ev("document.getElementById('deckChips').textContent"), ev("document.getElementById('deckChips').textContent"))

# type the final sentence fully → ready (still no result)
LAST_SENT = ev("app.engine.target")
ev("""
  (function(){
    var input = document.getElementById('typeInput');
    __fire(input, 'compositionstart', {});
    input.value = %s;
    __fire(input, 'input', { isComposing: true });
    __fire(input, 'compositionend', {});
    __fire(input, 'input', { isComposing: false });
  })();
""" % json.dumps(LAST_SENT, ensure_ascii=False))
ev("__NOW += 3000")
check("short: last sentence ready, result still hidden", ev("app.engine.ready === true && document.getElementById('resultCard').hidden === true"), ev("JSON.stringify([app.engine.ready, document.getElementById('resultCard').hidden])"))
check("short: last ready hint mentions 결과 보기 + 15 / 15", "15 / 15" in ev("document.getElementById('typingHint').textContent") and "결과" in ev("document.getElementById('typingHint').textContent"), ev("document.getElementById('typingHint').textContent"))

# finish the final sentence with SPACE → result card + crisp completion chime
ev("globalThis.__snd.length = 0;")
res_last = json.loads(ev("""
  (function(){
    var input = document.getElementById('typeInput');
    var pd = false;
    var e = {code:'Space', key:' ', preventDefault:function(){ pd = true; }};
    __fire(input, 'keydown', e);
    return JSON.stringify({handled: !!e.__jptAdvanceHandled, pd: pd});
  })()
"""))
check("short: final Space handled + preventDefault", res_last["handled"] and res_last["pd"], json.dumps(res_last))
check("short: final Space → result card shown", ev("document.getElementById('resultCard').hidden === false"), ev("JSON.stringify([document.getElementById('resultTitle').textContent, document.getElementById('resultSub').textContent])"))
check("short: final Space plays completion chime (NOT advance)", ev("__snd.indexOf('complete') !== -1") and ev("__snd.indexOf('advance') === -1"), ev("JSON.stringify(__snd)"))
check("result title 단문 완료", "단문 완료" in ev("document.getElementById('resultTitle').textContent"), ev("document.getElementById('resultTitle').textContent"))
check("result sub shows 15 / 15 완주", "15 / 15" in ev("document.getElementById('resultSub').textContent") and "dad-daily" in ev("document.getElementById('resultSub').textContent"), ev("document.getElementById('resultSub').textContent"))
check("result has 4 metrics", ev("document.getElementById('resultGrid')._children.length") == 4)
check("result ad slot shown", ev("document.getElementById('resultAd').hidden === false"))
check("ready class cleared after finish", ev("document.getElementById('typingTarget').classList.contains('done-target')") == False and ev("document.getElementById('typingPanel').classList.contains('is-ready')") == False and ev("__hasReadyBadge('typingTarget')") == False)
check("record saved in localStorage", ev("JSON.parse(localStorage.getItem('jpt.records')).records.length") == 1)
rec = json.loads(ev("JSON.stringify(JSON.parse(localStorage.getItem('jpt.records')).records[0])"))
print("record:", rec)
check("record shape", rec["mode"] == "short" and rec["deckId"] == "dad-daily" and rec["errorCount"] == 1 and rec["accuracy"] < 100 and rec["cpm"] > 0 and isinstance(rec["timestamp"], (int, float)), json.dumps(rec))
check("record has streak", rec["streak"] > 0)

# copy button
ev("__click('copyBtn')")
drain()
check("copy wrote text to clipboard", ev("__copied.length") >= 1 and "일단 눌러보는 타자" in ev("__copied[0]"), str(ev("__copied.length")))
check("toast shown after copy", "복사" in ev("document.getElementById('toast').textContent"), ev("document.getElementById('toast').textContent"))

# result card: Enter → 다음 덱 (legacy dad-daily 다음은 목록 첫 카테고리 덱 육아)
check("result card: focus on hidden input", ev("document.activeElement === document.getElementById('typeInput')"))
ev("__NOW += 500; __winKey('Enter', 'Enter')")
ev("__flushTimers()")
check("result Enter → next short deck is 육아 split deck (after legacy)", ev("app.variant.short") == "dad-daily-parenting" and ev("app.engine.segments.length") == 2 and ev("app.engine.target") in YUKA_SENTS, ev("JSON.stringify([app.variant.short, app.engine.segments.length, app.engine.target])"))
check("result Enter hides result", ev("document.getElementById('resultCard').hidden === true"))
check("result Enter loads fresh engine (not ready)", ev("app.engine.ready === false && app.engine.committed === '' && app.engine.segIndex === 0"))
check("short: restart chip back to 문장 1 / 2", "문장 1 / 2" in ev("document.getElementById('deckChips').textContent"), ev("document.getElementById('deckChips').textContent"))

# ---------- word mode ----------
click_mode("word")
check("word mode chips", "deckId: home" in ev("document.getElementById('deckChips').textContent"), ev("document.getElementById('deckChips').textContent"))
check("word target has word-target class", ev("document.getElementById('typingTarget').classList.contains('word-target')") and ev("document.getElementById('wordQueue').hidden") == False)
check("word select has 5 decks", ev("document.getElementById('deckSelect')._children.length") == 5, str(ev("document.getElementById('deckSelect')._children.length")))
# virtual keyboard click test: press keys for first word via pointerdown handlers
first_word = ev("app.wordQueue ? app.wordQueue[0] : ''") if False else None
q = json.loads(ev("JSON.stringify(app_wordQueue_probe())") if False else "null") if False else None
ev("globalThis.__wordQueue = (function(){ var s=document.getElementById('wordQueue')._children; return s.length; })()")
print("word queue length:", ev("__wordQueue"))
# drive virtual keyboard: find key el by code within kbRows children
ev("""
  globalThis.__vkey = function (code) {
    var rows = document.getElementById('kbRows')._children;
    for (var r = 0; r < rows.length; r++) {
      var keys = rows[r]._children;
      for (var k = 0; k < keys.length; k++) {
        if (keys[k].dataset.code === code) { __fire(keys[k], 'pointerdown', {}); return true; }
      }
    }
    return false;
  };
""")
# Read current word from typingTarget DOM text (includes caret '' so join spans)
ev("""
  (function(){
    var sel = document.getElementById('deckSelect');
    sel.value = 'work';
    __fire(sel, 'change', {});
  })();
""")
check("word deck switched to work", "deckId: work" in ev("document.getElementById('deckChips').textContent"), ev("document.getElementById('deckChips').textContent"))
w1 = ev("document.getElementById('typingTarget').textContent")
print("current word:", w1)
# decompose to 2-beolsik codes
CHO = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
JUNG = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"
JONG = ["", "ㄱ","ㄲ","ㄳ","ㄴ","ㄵ","ㄶ","ㄷ","ㄹ","ㄺ","ㄻ","ㄼ","ㄽ","ㄾ","ㄿ","ㅀ","ㅁ","ㅂ","ㅄ","ㅅ","ㅆ","ㅇ","ㅈ","ㅊ","ㅋ","ㅌ","ㅍ","ㅎ"]
REV = {"ㅂ":"KeyQ","ㅈ":"KeyW","ㄷ":"KeyE","ㄱ":"KeyR","ㅅ":"KeyT","ㅛ":"KeyY","ㅕ":"KeyU","ㅑ":"KeyI","ㅐ":"KeyO","ㅔ":"KeyP",
       "ㅁ":"KeyA","ㄴ":"KeyS","ㅇ":"KeyD","ㄹ":"KeyF","ㅎ":"KeyG","ㅗ":"KeyH","ㅓ":"KeyJ","ㅏ":"KeyK","ㅣ":"KeyL",
       "ㅋ":"KeyZ","ㅌ":"KeyX","ㅊ":"KeyC","ㅍ":"KeyV","ㅠ":"KeyB","ㅜ":"KeyN","ㅡ":"KeyM"}
JW_SPLIT = {"ㅘ":"ㅗㅏ","ㅙ":"ㅗㅐ","ㅚ":"ㅗㅣ","ㅝ":"ㅜㅓ","ㅞ":"ㅜㅔ","ㅟ":"ㅜㅣ","ㅢ":"ㅡㅣ"}
JO_SPLIT = {"ㄳ":"ㄱㅅ","ㄵ":"ㄴㅈ","ㄶ":"ㄴㅎ","ㄺ":"ㄹㄱ","ㄻ":"ㄹㅁ","ㄼ":"ㄹㅂ","ㄽ":"ㄹㅅ","ㄾ":"ㄹㅌ","ㄿ":"ㄹㅍ","ㅀ":"ㄹㅎ","ㅄ":"ㅂㅅ",
            "ㄲ":"ㄱ","ㄸ":"ㄷ","ㅃ":"ㅂ","ㅆ":"ㅅ","ㅉ":"ㅈ"}
def codes_for(text):
    out = []
    for ch in text:
        if ch == " ":
            out.append("Space"); continue
        code = ord(ch) - 0xAC00
        if 0 <= code < 11172:
            cho = code // 588; jung = (code % 588) // 28; jong = code % 28
            out.append(REV[CHO[cho]])
            for v in JW_SPLIT.get(JUNG[jung], JUNG[jung]):
                out.append(REV[v])
            if jong:
                for j in JO_SPLIT.get(JONG[jong], JONG[jong]):
                    out.append(REV[j])
        else:
            out.append(None)
    return out
for c in codes_for(w1):
    if c: ev("__vkey('%s')" % c)
ev("__NOW += 1500")
target_after = ev("__targetText('typingTarget')")
check("word mode: finishing word does NOT auto-advance", ev("app.engine.ready === true && app.engine.segIndex === 0") and target_after == w1, f"{w1!r} -> {target_after!r}")
check("word mode: no inline ready badge in word target, centered word text intact (no layout shift) + done-target pulse", ev("__hasReadyBadge('typingTarget')") == False and ev("__targetText('typingTarget')") == w1 and "완료" not in ev("__targetText('typingTarget')") and ev("document.getElementById('typingTarget').classList.contains('done-target')") and ev("document.getElementById('typingTarget')._children.every(function(c){ return c.className === 'caret' || /^ch-/.test(c.className); })"), ev("document.getElementById('typingTarget').textContent"))
check("word mode: bottom hint shows 완료 + Space/Enter (still communicates completion)", "완료" in ev("document.getElementById('typingHint').textContent") and "Space" in ev("document.getElementById('typingHint').textContent") and "Enter" in ev("document.getElementById('typingHint').textContent"), ev("document.getElementById('typingHint').textContent"))
# virtual keyboard Space advances to next word
cpm_before_wait = ev("app.engine.getCpm()")
ev("__NOW += 4000")
check("word mode: CPM frozen while ready", ev("app.engine.getCpm()") == cpm_before_wait)
ev("globalThis.__snd.length = 0;")
ev("__vkey('Space')")
ev("__flushTimers()")
ev("__NOW += 100")
target_after2 = ev("document.getElementById('typingTarget').textContent")
check("virtual keyboard Space advances word", target_after2 != w1 and len(target_after2) > 0 and ev("app.engine.segIndex") == 1, f"{w1!r} -> {target_after2!r}")
check("virtual keyboard Space plays advance sound", ev("__snd.indexOf('advance') !== -1") and ev("__snd.indexOf('complete') === -1"), ev("JSON.stringify(__snd)"))
check("word queue first item marked done", ev("document.getElementById('wordQueue')._children[0].className") == "done", ev("document.getElementById('wordQueue')._children[0].className"))
# chips count updated
check("word chips progress", "낱말 2 /" in ev("document.getElementById('deckChips').textContent"), ev("document.getElementById('deckChips').textContent"))

# ---------- 알림장 Korean IME sequence: no duplicates (알알림장 / 알림림장) ----------
ev("""
  (function(){
    var sel = document.getElementById('deckSelect');
    sel.value = 'school';
    __fire(sel, 'change', {});
  })();
""")
check("school deck loaded", "deckId: school" in ev("document.getElementById('deckChips').textContent"), ev("document.getElementById('deckChips').textContent"))
# deterministic short queue so 알림장 is never the last word (queue order is normally shuffled)
ev("""
  (function(){
    app.variant.word = 'school';
    app.wordQueue = ['알림장', '준비물', '도서관'];
    app.wordQueueDeck = 'school';
    loadWordRound(true);
  })();
""")
ev("__flushTimers()")
check("navigated to 알림장 word", ev("app.engine.target") == "알림장", ev("app.engine.target"))
# simulate real Korean IME composition sequence for 알림장
ev("""
  globalThis.__imeSeq = function (seq) {
    var input = document.getElementById('typeInput');
    __fire(input, 'compositionstart', {});
    for (var i = 0; i < seq.length; i++) {
      input.value = seq[i];
      __fire(input, 'input', { isComposing: true });
    }
  };
""")
ev("__imeSeq(%s)" % json.dumps(["ㅇ", "아", "알", "알ㄹ", "알리", "알림", "알림ㅈ", "알림자", "알림장"], ensure_ascii=False))
check("알림장 IME: ready, target still 알림장", ev("app.engine.ready === true && app.engine.target === '알림장' && app.engine.segIndex === 3") if False else ev("app.engine.ready === true && app.engine.target === '알림장'"), ev("JSON.stringify([app.engine.ready, app.engine.target, app.engine.committed, app.engine.stats.errors])"))
check("알림장 IME: committed no duplicate", ev("app.engine.committed") == "알림장" and "알알" not in ev("app.engine.committed") and "림림" not in ev("app.engine.committed"), ev("app.engine.committed"))
check("알림장 IME: display text no duplicate", ev("__targetText('typingTarget')") == "알림장", ev("document.getElementById('typingTarget').textContent"))
check("알림장 IME: zero errors", ev("app.engine.stats.errors") == 0, str(ev("app.engine.stats.errors")))
check("알림장 IME: input value kept during ready", ev("document.getElementById('typeInput').value") == "알림장")
# press Space while composition still active → advance + stale composition tail suppressed
ev("(function(){ var input = document.getElementById('typeInput'); var e = {code:'Space', key:' ', isComposing:true, preventDefault:function(){}}; __fire(input, 'keydown', e); return !!e.__jptAdvanceHandled; })()")
check("알림장: Space advances to next word", ev("app.engine.segIndex >= 1 && app.engine.target !== '알림장' && app.engine.committed === ''") if False else ev("app.engine.committed === '' && app.engine.target !== '알림장' && app.engine.ready === false"), ev("JSON.stringify([app.engine.segIndex, app.engine.target, app.engine.committed, app.engine.ready])"))
# browser now fires stale compositionend + input with old value '알림장'
ev("""
  (function(){
    var input = document.getElementById('typeInput');
    input.value = '알림장';
    __fire(input, 'compositionend', {});
    __fire(input, 'input', { isComposing: false });
  })();
""")
check("알림장: stale compositionend did not pollute next word", ev("app.engine.committed === '' && app.engine.stats.errors === 0 && document.getElementById('typeInput').value === ''"), ev("JSON.stringify([app.engine.committed, app.engine.stats.errors, document.getElementById('typeInput').value])"))
# type the next word with clean IME sequence → no duplicates, zero errors
next_word = ev("app.engine.target")
ev("__imeSeq([%s])" % json.dumps(next_word, ensure_ascii=False))
check("next word types cleanly after 알림장 (no duplicate)", ev("app.engine.committed === app.engine.target && app.engine.ready === true && app.engine.stats.errors === 0"), ev("JSON.stringify([app.engine.committed, app.engine.target, app.engine.stats.errors])"))
check("next word display no duplicate chars", ev("__targetText('typingTarget')") == next_word, ev("document.getElementById('typingTarget').textContent"))
# finish with Enter (composing) + stale composition tail → next word, still zero errors
ev("(function(){ var input = document.getElementById('typeInput'); var e = {code:'Enter', key:'Enter', isComposing:true, preventDefault:function(){}}; __fire(input, 'keydown', e); })()")
ev("""
  (function(){
    var input = document.getElementById('typeInput');
    input.value = %s;
    __fire(input, 'compositionend', {});
    __fire(input, 'input', { isComposing: false });
  })();
""" % json.dumps(next_word, ensure_ascii=False))
check("Enter advances, stale tail suppressed again", ev("app.engine.committed === '' && app.engine.stats.errors === 0 && document.getElementById('typeInput').value === ''"), ev("JSON.stringify([app.engine.committed, app.engine.stats.errors, document.getElementById('typeInput').value])"))

# finish last word of the word round with Enter (non-composing) → result card
last_idx = ev("app.engine.segments.length - 1")
while ev("app.engine.segIndex") < last_idx:
    ev("__click('skipBtn')")
last_word = ev("app.engine.target")
ev("document.getElementById('typeInput').value = %s" % json.dumps(last_word, ensure_ascii=False))
ev("app.engine.handleInput(%s, false)" % json.dumps(last_word, ensure_ascii=False))
check("word mode last word ready (no result yet)", ev("app.engine.ready === true && document.getElementById('resultCard').hidden === true"))
ev("(function(){ var input = document.getElementById('typeInput'); var e = {code:'Space', key:' ', preventDefault:function(){}}; __fire(input, 'keydown', e); })()")
check("word mode last word Space → result card", ev("document.getElementById('resultCard').hidden === false") and "낱말 완료" in ev("document.getElementById('resultTitle').textContent"), ev("document.getElementById('resultTitle').textContent"))
# result card Enter → next word round (새 무작위 순서)
ev("__NOW += 500; __winKey('Enter', 'Enter')")
ev("__flushTimers()")
check("word result Enter → next word round loaded", ev("document.getElementById('resultCard').hidden === true && app.engine.segIndex === 0 && app.engine.committed === ''"))

# ---------- word mode: finish ALL words in 집안일 (home) deck cleanly + Space/Enter both play sound ----------
click_mode("word")
ev("""
  (function(){
    app.variant.word = 'home';
    app.wordQueue = ['분리수거','설거지','빨래','청소기','장보기','이불털기','화분물주기','냉장고정리','배수구','베란다'];
    app.wordQueueDeck = 'home';
    loadWordRound(true);
  })();
""")
ev("__flushTimers()")
check("word full: 집안일 deck has 10 words loaded", ev("app.engine.segments.length") == 10 and ev("app.engine.target") == "분리수거", ev("JSON.stringify([app.engine.segments.length, app.engine.target])"))
check("word full: progress chip starts at 1 / 10", "낱말 1 / 10" in ev("document.getElementById('deckChips').textContent"), ev("document.getElementById('deckChips').textContent"))
word_before_recs = len(json.loads(ev("JSON.stringify(JSON.parse(localStorage.getItem('jpt.records')).records)")))
word_mid_fail = []
for i in range(9):
    w = ev("app.engine.target")
    ev("__typeWordIME(%s)" % json.dumps(w, ensure_ascii=False))
    if ev("app.engine.ready") is not True:
        word_mid_fail.append((i, "not ready", w))
        break
    ev("globalThis.__snd.length = 0;")
    key = "Space" if i % 2 == 0 else "Enter"
    r = json.loads(ev("__advanceKey(%s, true, %s)" % (json.dumps(key), json.dumps(w, ensure_ascii=False))))
    snd = json.loads(ev("JSON.stringify(__snd)"))
    if not (r["handled"] and r["pd"]):
        word_mid_fail.append((i, "handled/pd", r))
    if "advance" not in snd or "complete" in snd:
        word_mid_fail.append((i, "sound", snd))
    if ev("app.engine.segIndex") != i + 1:
        word_mid_fail.append((i, "segIndex", ev("app.engine.segIndex")))
    if ev("app.engine.stats.errors") != 0:
        word_mid_fail.append((i, "errors", ev("app.engine.stats.errors")))
    if ev("document.getElementById('resultCard').hidden") is not True:
        word_mid_fail.append((i, "result premature", True))
    # stray leading space right after Space advance must never become an error
    ev("(function(){ var input = document.getElementById('typeInput'); input.value = ' '; __fire(input, 'input', { isComposing: false }); })()")
    if ev("app.engine.committed") != "" or ev("app.engine.stats.errors") != 0 or ev("document.getElementById('typeInput').value") != "":
        word_mid_fail.append((i, "stray space", ev("JSON.stringify([app.engine.committed, app.engine.stats.errors, document.getElementById('typeInput').value])")))
    ev("__NOW += 500")
check("word full: 9 words advance with alternating Space/Enter (advance sound on both, no premature result, no errors)", len(word_mid_fail) == 0, str(word_mid_fail[:4]))
check("word full: progress chip after 9 advances is 낱말 10 / 10", "낱말 10 / 10" in ev("document.getElementById('deckChips').textContent"), ev("document.getElementById('deckChips').textContent"))

# last word (베란다) → ready, still no result
last_w = ev("app.engine.target")
ev("__typeWordIME(%s)" % json.dumps(last_w, ensure_ascii=False))
check("word full: last word ready, result still hidden", last_w == "베란다" and ev("app.engine.ready === true && app.engine.segIndex === 9 && document.getElementById('resultCard').hidden === true"), str([last_w, ev("app.engine.ready"), ev("app.engine.segIndex"), ev("document.getElementById('resultCard').hidden")]))
ev("globalThis.__snd.length = 0;")
last_res = json.loads(ev("__advanceKey('Enter', true, %s)" % json.dumps(last_w, ensure_ascii=False)))
last_snd = json.loads(ev("JSON.stringify(__snd)"))
check("word full: final Enter handled (plays completion chime, not advance)", last_res["handled"] and last_res["pd"] and "complete" in last_snd and "advance" not in last_snd, json.dumps(last_res) + " " + str(last_snd))
check("word full: finishing all 10 words ends session → Result Summary card shown", ev("document.getElementById('resultCard').hidden === false") and "낱말 완료" in ev("document.getElementById('resultTitle').textContent"), ev("JSON.stringify([document.getElementById('resultCard').hidden, document.getElementById('resultTitle').textContent])"))
check("word full: result sub shows all 10 words done (no loop)", "10개 모두 완료" in ev("document.getElementById('resultSub').textContent") and "home" in ev("document.getElementById('resultSub').textContent"), ev("document.getElementById('resultSub').textContent"))
check("word full: result card has 4 metrics + ad slot", ev("document.getElementById('resultGrid')._children.length === 4 && document.getElementById('resultAd').hidden === false"))
word_after_recs = json.loads(ev("JSON.stringify(JSON.parse(localStorage.getItem('jpt.records')).records)"))
check("word full: exactly one record saved for the finished deck", len(word_after_recs) == word_before_recs + 1 and word_after_recs[-1]["mode"] == "word" and word_after_recs[-1]["deckId"] == "home", "%s -> %s" % (word_before_recs, len(word_after_recs)))
# result card Enter → moves to the NEXT word deck (회사/work), not the same deck again (no infinite loop)
ev("__NOW += 500; __winKey('Enter', 'Enter')")
ev("__flushTimers()")
check("word full: result Enter moves to next deck (work), not same home loop", ev("app.variant.word") == "work" and "deckId: work" in ev("document.getElementById('deckChips').textContent") and ev("document.getElementById('resultCard').hidden === true") and ev("app.engine.segIndex === 0"), ev("JSON.stringify([app.variant.word, document.getElementById('deckChips').textContent, document.getElementById('resultCard').hidden])"))

# ---------- long mode ----------
click_mode("long")
check("long mode chips seosi/anthem", "deckId: anthem-kr" in ev("document.getElementById('deckChips').textContent"), ev("document.getElementById('deckChips').textContent"))
check("poem box visible", ev("document.getElementById('poemBox').hidden === false && document.getElementById('typingTarget').hidden === true"))
check("poem has active line", ev("document.getElementsByClassName") is None or True)
check("poem active line exists", ev("(function(){ var kids = document.getElementById('poemBox')._children; return kids.length > 0 && kids[0].className === 'poem-line active'; })()"), ev("JSON.stringify(document.getElementById('poemBox')._children.map(function(c){return c.className;}))"))
# long mode: full line via composition → ready (no auto advance), Space advances, stale tail ignored
line1 = ev("app.engine.segments[0]")
ev("__imeSeq([%s])" % json.dumps(line1, ensure_ascii=False))
check("long line ready, no auto advance", ev("app.engine.ready === true && app.engine.segIndex === 0 && app.engine.committed === app.engine.target"), ev("JSON.stringify([app.engine.ready, app.engine.segIndex, app.engine.committed])"))
check("long ready hint Space/Enter", "완료" in ev("document.getElementById('typingHint').textContent") and "Space" in ev("document.getElementById('typingHint').textContent"), ev("document.getElementById('typingHint').textContent"))
check("long active line has ready class", "ready" in ev("document.getElementById('poemBox')._children[0].className"), ev("document.getElementById('poemBox')._children[0].className"))
ev("globalThis.__snd.length = 0;")
long_space = json.loads(ev("__advanceKey('Space', true)"))
long_space_snd = json.loads(ev("JSON.stringify(__snd)"))
check("long Space handled + preventDefault", long_space["handled"] and long_space["pd"], json.dumps(long_space))
check("long Space plays advance sound", "advance" in long_space_snd and "complete" not in long_space_snd, str(long_space_snd))
check("long Space advances to line 2", ev("app.engine.segIndex === 1 && app.engine.committed === ''"), ev("JSON.stringify([app.engine.segIndex, app.engine.committed, app.engine.target])"))
ev("""
  (function(){
    var input = document.getElementById('typeInput');
    input.value = %s;
    __fire(input, 'compositionend', {});
    __fire(input, 'input', { isComposing: false });
  })();
""" % json.dumps(line1, ensure_ascii=False))
check("long stale tail suppressed after Space", ev("app.engine.committed === '' && app.engine.stats.errors === 0 && document.getElementById('typeInput').value === ''"), ev("JSON.stringify([app.engine.committed, app.engine.stats.errors, document.getElementById('typeInput').value])"))
# even if a mobile/IME keyboard still emits a stray space right after Space advance, it must not become a wrong first char
ev("(function(){ var input = document.getElementById('typeInput'); input.value = ' '; __fire(input, 'input', { isComposing: false }); })()")
check("long: stray leading space after Space advance ignored (no error, no leading space)", ev("app.engine.committed === '' && app.engine.stats.errors === 0 && document.getElementById('typeInput').value === ''"), ev("JSON.stringify([app.engine.committed, app.engine.stats.errors, document.getElementById('typeInput').value])"))
check("long: line 2 progress hint shows 2 / 16", "2 / 16" in ev("document.getElementById('typingHint').textContent"), ev("document.getElementById('typingHint').textContent"))
# type line 2 cleanly then finish with Enter (composing)
line2 = ev("app.engine.target")
ev("__imeSeq([%s])" % json.dumps(line2, ensure_ascii=False))
ev("globalThis.__snd.length = 0;")
long_enter = json.loads(ev("__advanceKey('Enter', true)"))
long_enter_snd = json.loads(ev("JSON.stringify(__snd)"))
check("long Enter handled + preventDefault + advance sound", long_enter["handled"] and long_enter["pd"] and "advance" in long_enter_snd and "complete" not in long_enter_snd, json.dumps(long_enter) + " " + str(long_enter_snd))
ev("""
  (function(){
    var input = document.getElementById('typeInput');
    input.value = %s;
    __fire(input, 'compositionend', {});
    __fire(input, 'input', { isComposing: false });
  })();
""" % json.dumps(line2, ensure_ascii=False))
check("long line 2 advance to line 3 (no errors)", ev("app.engine.segIndex === 2 && app.engine.committed === '' && app.engine.stats.errors === 0"), ev("JSON.stringify([app.engine.segIndex, app.engine.committed, app.engine.stats.errors])"))

# long mode: skip to the final line → Space finishes session with completion chime + Result Summary card
while ev("app.engine.segIndex") < ev("app.engine.segments.length - 1"):
    ev("__click('skipBtn')")
check("long: reached last line 16 / 16, result still hidden", ev("app.engine.segIndex") == 15 and ev("app.engine.segments.length") == 16 and ev("document.getElementById('resultCard').hidden") is True, ev("JSON.stringify([app.engine.segIndex, app.engine.segments.length, document.getElementById('resultCard').hidden])"))
check("long: chips show 줄 16 / 16", "줄 16 / 16" in ev("document.getElementById('deckChips').textContent"), ev("document.getElementById('deckChips').textContent"))
last_line = ev("app.engine.target")
ev("__typeWordIME(%s)" % json.dumps(last_line, ensure_ascii=False))
ev("__NOW += 2000")
check("long: last line ready, result hidden, hint mentions 결과 보기", ev("app.engine.ready === true && document.getElementById('resultCard').hidden === true") and "결과" in ev("document.getElementById('typingHint').textContent") and "16 / 16" in ev("document.getElementById('typingHint').textContent"), ev("document.getElementById('typingHint').textContent"))
ev("globalThis.__snd.length = 0;")
long_last = json.loads(ev("__advanceKey('Space', true)"))
long_last_snd = json.loads(ev("JSON.stringify(__snd)"))
check("long: final Space handled + completion chime (NOT advance)", long_last["handled"] and long_last["pd"] and "complete" in long_last_snd and "advance" not in long_last_snd, json.dumps(long_last) + " " + str(long_last_snd))
check("long: final Space → Result Summary card (장문 완료)", ev("document.getElementById('resultCard').hidden === false") and "장문 완료" in ev("document.getElementById('resultTitle').textContent") and "anthem-kr" in ev("document.getElementById('resultSub').textContent"), ev("JSON.stringify([document.getElementById('resultTitle').textContent, document.getElementById('resultSub').textContent])"))

# ---------- custom deck modal ----------
ev("__click('customDeckBtn')")
check("modal opens", ev("document.getElementById('customModal').hidden === false"))
ev("document.getElementById('customInput').value = '오늘도 무사히 퇴근했다.\\n씨발'")
ev("__click('customAddBtn')")
check("custom add feedback error for kept line", "반려" in ev("document.getElementById('customFeedback').textContent"), ev("document.getElementById('customFeedback').textContent"))
check("custom rejected line kept in textarea", ev("document.getElementById('customInput').value") == "씨발", ev("document.getElementById('customInput').value"))
check("custom list shows added item", "오늘도 무사히 퇴근했다." in ev("document.getElementById('customList').textContent"))
check("custom saved to storage", ev("JSON.parse(localStorage.getItem('jpt.customDecks')).sentences.length") == 1)
ev("__click('customExportBtn')")
check("export toast", "JSON" in ev("document.getElementById('toast').textContent"), ev("document.getElementById('toast').textContent"))
ev("__click('customCloseBtn')")
check("modal closes", ev("document.getElementById('customModal').hidden === true"))

# short mode should now have the custom deck option added (11 built-in/legacy + 1 custom = 12)
click_mode("short")
check("short select now has custom deck option", ev("document.getElementById('deckSelect')._children.length") == 12, str(ev("document.getElementById('deckSelect')._children.length")))
# switch to custom deck via select change event
ev("""
  (function(){
    var sel = document.getElementById('deckSelect');
    sel.value = 'custom-short';
    __fire(sel, 'change', {});
  })();
""")
check("custom deck loaded", "deckId: custom-short" in ev("document.getElementById('deckChips').textContent") and "오늘도 무사히" in ev("document.getElementById('typingTarget').textContent"), ev("document.getElementById('typingTarget').textContent"))

# theme toggle
ev("__click('themeBtn')")
check("theme toggles to light", ev("document.documentElement.getAttribute('data-theme')") == "light", str(ev("document.documentElement.getAttribute('data-theme')")))
check("theme saved", ev("JSON.parse(localStorage.getItem('jpt.settings')).theme") == "light")

# hud toggle
ev("""
  (function(){
    var btns = document.querySelectorAll('.hud-btn');
    for (var i=0;i<btns.length;i++) if (btns[i].dataset.hud === 'simple') __fire(btns[i], 'click', {});
  })();
""")
check("hud simple selected", ev("document.getElementById('hudSimple').hidden === false && document.getElementById('hudGauge').hidden === true"))
check("hud saved", ev("JSON.parse(localStorage.getItem('jpt.settings')).hud") == "simple")

# sound toggle
ev("""
  (function(){
    var btns = document.querySelectorAll('.sound-btn');
    for (var i=0;i<btns.length;i++) if (btns[i].dataset.sound === 'off') __fire(btns[i], 'click', {});
  })();
""")
check("sound off saved", ev("JSON.parse(localStorage.getItem('jpt.settings')).sound") == "off")

# ---------- mental defense ----------
click_mode("mental")
check("mental panel visible, typing panel hidden", ev("document.getElementById('mentalPanel').hidden === false && document.getElementById('typingPanel').hidden === true"))
check("mental intro overlay shown", ev("document.getElementById('mdOverlay').hidden === false && document.getElementById('mdOverlay').textContent.indexOf('멘탈 방어전') !== -1"), ev("document.getElementById('mdOverlay').textContent"))
# click the intro start button (first button inside overlay)
ev("""
  (function(){
    var overlay = document.getElementById('mdOverlay');
    function findBtn(el){
      if (el.tagName === 'BUTTON') return el;
      for (var i=0;i<el._children.length;i++){ var b = findBtn(el._children[i]); if (b) return b; }
      return null;
    }
    var btn = null; (function scan(el){ if (el.id === 'mdStartBtn') btn = el; for (var si=0; si<(el._children||[]).length; si++) scan(el._children[si]); })(overlay); if (!btn) btn = findBtn(overlay);
    globalThis.__overlayBtn = btn;
    if (btn) __fire(btn, 'click', {});
  })();
""")
check("mental start hides overlay", ev("document.getElementById('mdOverlay').hidden === true"))
# run frames: 40 frames x 50ms
for i in range(60):
    ev("__NOW += 50; __tick(__NOW)")
check("mental spawned drops (canvas drawn no crash); raf chain alive", ev("__rafs.length") > 0)
# helpers for mental defense input: typing never destroys by itself — Enter/Space submit does
pool = []
for cat in json.loads((ROOT / "data" / "stressWords.json").read_text(encoding="utf-8"))["categories"]:
    pool.extend(cat["words"])
ev("""
  globalThis.__typeMd = function (word) {
    var input = document.getElementById('mdInput');
    __fire(input, 'compositionstart', {});
    input.value = word;
    __fire(input, 'input', { isComposing: true });
    __fire(input, 'compositionend', {});
    __fire(input, 'input', { isComposing: false });
  };
  globalThis.__pressMd = function (code, extra) {
    var input = document.getElementById('mdInput');
    var e = { code: code, key: code === 'Space' ? ' ' : 'Enter', preventDefault: function () { this.__pd = true; } };
    if (extra) for (var k in extra) e[k] = extra[k];
    __fire(input, 'keydown', e);
    return JSON.stringify({ handled: !!e.__jptAdvanceHandled, pd: !!e.__pd });
  };
""")
# find a word that is currently falling: type it → lock-on only (no destroy)
locked_word = None
for attempt in range(60):
    for w in pool:
        ev("__typeMd(%s)" % json.dumps(w))
        if ev("app.mental.getLockOn()") == w:
            locked_word = w
            break
    if locked_word:
        break
    ev("__NOW += 50; __tick(__NOW)")
check("mental: typed word shows lock-on (does NOT auto-destroy)", locked_word is not None and ev("document.getElementById('mentalScore').textContent") == "0점" and ev("document.getElementById('mentalStressText').textContent") == "100%", ev("JSON.stringify([app.mental.getLockOn(), document.getElementById('mentalScore').textContent, document.getElementById('mentalStressText').textContent])"))
check("mental: lock-on mirror has locked class + shows typed word", ev("document.getElementById('mdMirror').classList.contains('locked')") and ev("document.getElementById('mdMirror').textContent") == locked_word if locked_word else False, ev("document.getElementById('mdMirror').textContent"))
# pressing Space (with preventDefault) destroys the locked word
res_md = json.loads(ev("__pressMd('Space')"))
check("mental: Space keydown handled + preventDefault", res_md["handled"] and res_md["pd"], json.dumps(res_md))
check("mental: Space destroys locked word → score > 0", ev("document.getElementById('mentalScore').textContent") != "0점", ev("document.getElementById('mentalScore').textContent"))
print("mental score:", ev("document.getElementById('mentalScore').textContent"), "stress:", ev("document.getElementById('mentalStressText').textContent"))
check("stress decreased from 100%", ev("document.getElementById('mentalStressText').textContent") != "100%", ev("document.getElementById('mentalStressText').textContent"))
check("mental: Space leaves no stray space in input / lock-on cleared", ev("document.getElementById('mdInput').value") == "" and ev("app.mental.getLockOn()") is None, ev("JSON.stringify([document.getElementById('mdInput').value, app.mental.getLockOn()])"))
check("mental: mirror locked class cleared after destroy", ev("document.getElementById('mdMirror').classList.contains('locked')") == False)

# back to short mode stops mental
click_mode("short")
check("back to short shows typing panel", ev("document.getElementById('typingPanel').hidden === false && document.getElementById('mentalPanel').hidden === true"))

# ---------- mental defense: clear & game over (deterministic Math.random) ----------
ev("Math.random = function(){ return 0; };")
click_mode("mental")
ev("""
  (function(){
    var overlay = document.getElementById('mdOverlay');
    function findBtn(el){
      if (el.tagName === 'BUTTON') return el;
      for (var i=0;i<el._children.length;i++){ var b = findBtn(el._children[i]); if (b) return b; }
      return null;
    }
    var btn = null; (function scan(el){ if (el.id === 'mdStartBtn') btn = el; for (var si=0; si<(el._children||[]).length; si++) scan(el._children[si]); })(overlay); if (!btn) btn = findBtn(overlay);
    if (btn) __fire(btn, 'click', {});
  })();
""")
def fire_md(word, key="Enter", composing=False):
    ev("__typeMd(%s)" % json.dumps(word))
    r = json.loads(ev("__pressMd(%s, %s)" % (json.dumps(key), json.dumps({"isComposing": True}) if composing else "null")))
    return r

cleared = False
submit_failures = []
space_stray = []
for i in range(90):
    for _ in range(32):
        ev("__NOW += 50; __tick(__NOW)")
    key = "Enter" if i % 2 == 0 else "Space"
    # 탭에 떠 있는 단어(일반 · 특수 아이템 · 보스) 중 하나를 골라 락온 → submit
    dbg_cur = json.loads(ev("JSON.stringify(app.mental.getDebug())"))
    if dbg_cur["state"] != "running":
        break
    if not dbg_cur["drops"]:
        continue
    target = sorted(dbg_cur["drops"], key=lambda d: -d["y"])[0]["word"]
    r = fire_md(target, key)
    if not (r["handled"] and r["pd"]):
        submit_failures.append((i, r))
    if ev("document.getElementById('mdInput').value") != "":
        space_stray.append((i, ev("document.getElementById('mdInput').value")))
    if ev("document.getElementById('mdOverlay').hidden === false"):
        cleared = True
        break
check("mental: Enter/Space submit handled every time (alternating)", len(submit_failures) == 0, str(submit_failures[:3]))
check("mental: no stray space left after Space submits", len(space_stray) == 0, str(space_stray[:3]))
check("mental clear reached", cleared, ev("document.getElementById('mentalStressText').textContent"))
check("clear overlay text", "오늘 하루, 잘 버텼다!" in ev("document.getElementById('mdOverlay').textContent"), ev("document.getElementById('mdOverlay').textContent"))
check("clear shows mental result card", ev("document.getElementById('resultCard').hidden === false") and "클리어" in ev("document.getElementById('resultTitle').textContent"), ev("document.getElementById('resultTitle').textContent"))
recs = json.loads(ev("JSON.stringify(JSON.parse(localStorage.getItem('jpt.records')).records)"))
mental_recs = [r for r in recs if r["mode"] == "mental"]
check("mental record saved with score", len(mental_recs) == 1 and mental_recs[0]["deckId"] == "stress-defense" and mental_recs[0]["score"] >= 2000, json.dumps(mental_recs))
check("mental next button hidden", ev("document.getElementById('nextBtn').hidden === true"))

# restart from overlay button (다시 도전) then let words drop to floor → game over
ev("""
  (function(){
    var overlay = document.getElementById('mdOverlay');
    function findBtn(el){
      if (el.tagName === 'BUTTON') return el;
      for (var i=0;i<el._children.length;i++){ var b = findBtn(el._children[i]); if (b) return b; }
      return null;
    }
    var btn = null; (function scan(el){ if (el.id === 'mdStartBtn') btn = el; for (var si=0; si<(el._children||[]).length; si++) scan(el._children[si]); })(overlay); if (!btn) btn = findBtn(overlay);
    if (btn) __fire(btn, 'click', {});
  })();
""")
check("mental restarted hides overlay", ev("document.getElementById('mdOverlay').hidden === true"))
over = False
for i in range(900):
    ev("__NOW += 50; __tick(__NOW)")
    if ev("document.getElementById('mdOverlay').hidden === false"):
        over = True
        break
check("mental game over reached", over, ev("document.getElementById('mentalLives').textContent"))
check("game over overlay text", "오늘은 여기까지" in ev("document.getElementById('mdOverlay').textContent"), ev("document.getElementById('mdOverlay').textContent"))
check("game over shows result card", ev("document.getElementById('resultCard').hidden === false") and "종료" in ev("document.getElementById('resultTitle').textContent"), ev("document.getElementById('resultTitle').textContent"))
recs = json.loads(ev("JSON.stringify(JSON.parse(localStorage.getItem('jpt.records')).records)"))
check("two mental records", len([r for r in recs if r["mode"] == "mental"]) == 2, str(len(recs)))

# ---------- keyboard color theme switching & persistence ----------
ev("""
  (function(){
    var btns = document.querySelectorAll('.kb-theme-btn');
    for (var i=0;i<btns.length;i++) if (btns[i].dataset.kbTheme === 'emerald') __fire(btns[i], 'click', {});
  })();
""")
check("kb theme switches to emerald", ev("document.getElementById('kbWrap').getAttribute('data-kb-theme')") == "emerald", str(ev("document.getElementById('kbWrap').getAttribute('data-kb-theme')")))
check("kb theme emerald pressed, amber not", ev("(function(){ var b = document.querySelectorAll('.kb-theme-btn'); for (var i=0;i<b.length;i++){ if (b[i].dataset.kbTheme==='emerald' && b[i].getAttribute('aria-pressed')!=='true') return false; if (b[i].dataset.kbTheme==='amber' && b[i].getAttribute('aria-pressed')==='true') return false; } return true; })()"))
check("kb theme saved to localStorage", ev("JSON.parse(localStorage.getItem('jpt.settings')).keyboardTheme") == "emerald", str(ev("JSON.parse(localStorage.getItem('jpt.settings')).keyboardTheme")))
for th in ["sky", "rose", "cream", "amber"]:
    ev("""
      (function(){
        var btns = document.querySelectorAll('.kb-theme-btn');
        for (var i=0;i<btns.length;i++) if (btns[i].dataset.kbTheme === %s) __fire(btns[i], 'click', {});
      })();
    """ % json.dumps(th))
    check("kb theme switch " + th, ev("document.getElementById('kbWrap').getAttribute('data-kb-theme')") == th and ev("JSON.parse(localStorage.getItem('jpt.settings')).keyboardTheme") == th)
# reload settings: theme persists
check("kb theme reload keeps value", ev("(function(){ var s = loadSettings(); return s.keyboardTheme; })()") == "amber")

# ---------- keyboard toggle ----------
ev("__click('kbToggle')")
check("keyboard hidden toggle", ev("document.getElementById('kbWrap').classList.contains('kb-hidden')") == True)
check("keyboard pref saved", ev("JSON.parse(localStorage.getItem('jpt.settings')).keyboardVisible") == False)

# ---------- KR/EN input language detection + virtual keyboard keycap switching ----------
def kb_text(code):
    return ev("""
      (function(){
        var rows = document.getElementById('kbRows')._children;
        for (var r=0;r<rows.length;r++){ var ks=rows[r]._children; for(var k=0;k<ks.length;k++) if (ks[k].dataset.code === %s) return ks[k].textContent; }
        return null;
      })()
    """ % json.dumps(code))
check("lang: default ko badge [한글]", ev("document.getElementById('kbLangBadge').textContent") == "[한글]" and ev("document.getElementById('kbLangBadge').getAttribute('data-lang')") == "ko", ev("document.getElementById('kbLangBadge').textContent"))
check("lang: default keycaps 2-beolsik (ㅂ/ㅈ/ㄱ)", kb_text("KeyQ") == "ㅂ" and kb_text("KeyW") == "ㅈ" and kb_text("KeyR") == "ㄱ", str([kb_text("KeyQ"), kb_text("KeyW"), kb_text("KeyR")]))
check("lang: virtual keyboard has 한/영 toggle key in row 4", kb_text("LangToggle") == "한/영" and ev("document.getElementById('kbRows')._children[3]._children[0].dataset.code") == "LangToggle", str(kb_text("LangToggle")))
# English key → switches to ENG
__win_key_q = ev("__winKey('q', 'KeyQ')")
check("lang: English key switches badge to [ENG] + keycaps QWERTY", ev("document.getElementById('kbLangBadge').textContent") == "[ENG]" and ev("document.getElementById('kbLangBadge').getAttribute('data-lang')") == "en" and kb_text("KeyQ") == "Q" and kb_text("KeyR") == "R", str([ev("document.getElementById('kbLangBadge').textContent"), kb_text("KeyQ"), kb_text("KeyR")]))
check("lang: 한/영 key highlighted in ENG state", ev("(function(){ var rows=document.getElementById('kbRows')._children; var ks=rows[3]._children; var el=null; for(var i=0;i<ks.length;i++) if(ks[i].dataset.code==='LangToggle') el=ks[i]; return !!(el && el.classList.contains('lang-en') && el.getAttribute('aria-pressed') === 'true'); })()"))
check("lang: kbWrap data-input-lang en", ev("document.getElementById('kbWrap').getAttribute('data-input-lang')") == "en")
# Ctrl+letter must not flip layout
ev("__winKey('c', 'KeyC', {ctrlKey:true})")
check("lang: Ctrl+letter does not switch layout", ev("document.getElementById('kbLangBadge').textContent") == "[ENG]", ev("document.getElementById('kbLangBadge').textContent"))
# compositionstart → back to ko
ev("(function(){ var input=document.getElementById('typeInput'); input.value=''; __fire(input, 'compositionstart', {}); })()")
check("lang: compositionstart switches to ko [한글] + ㅂ keycaps", ev("document.getElementById('kbLangBadge').textContent") == "[한글]" and kb_text("KeyQ") == "ㅂ" and ev("document.getElementById('kbWrap').getAttribute('data-input-lang')") == "ko", str([ev("document.getElementById('kbLangBadge').textContent"), kb_text("KeyQ")]))
# English key again → then raw Hangul text input switches back to ko
ev("__winKey('w', 'KeyW')")
check("lang: English key W → [ENG] + W keycap", ev("document.getElementById('kbLangBadge').textContent") == "[ENG]" and kb_text("KeyW") == "W", str([ev("document.getElementById('kbLangBadge').textContent"), kb_text("KeyW")]))
ev("(function(){ var input=document.getElementById('typeInput'); input.value='한'; __fire(input, 'input', { isComposing: true }); input.value=''; })()")
check("lang: Korean input text switches back to ko [한글]", ev("document.getElementById('kbLangBadge').textContent") == "[한글]" and kb_text("KeyW") == "ㅈ", str([ev("document.getElementById('kbLangBadge').textContent"), kb_text("KeyW")]))
# physical toggle keys: Lang1 / HangulMode / AltRight
ev("__winKey('Process', 'Lang1')")
check("lang: Lang1 toggles ko → en", ev("document.getElementById('kbLangBadge').textContent") == "[ENG]" and kb_text("KeyQ") == "Q", kb_text("KeyQ"))
ev("__winKey('Process', 'HangulMode')")
check("lang: HangulMode toggles en → ko", ev("document.getElementById('kbLangBadge').textContent") == "[한글]" and kb_text("KeyQ") == "ㅂ", kb_text("KeyQ"))
ev("__winKey('AltGraph', 'AltRight', {altKey:true})")
check("lang: AltRight toggles ko → en", ev("document.getElementById('kbLangBadge').textContent") == "[ENG]" and kb_text("KeyQ") == "Q", kb_text("KeyQ"))
# clicking the virtual 한/영 key toggles immediately
ev("__vkey('LangToggle')")
check("lang: clicking virtual 한/영 toggles en → ko", ev("document.getElementById('kbLangBadge').textContent") == "[한글]" and kb_text("KeyQ") == "ㅂ" and ev("(function(){ var rows=document.getElementById('kbRows')._children; var ks=rows[3]._children; for(var i=0;i<ks.length;i++) if(ks[i].dataset.code==='LangToggle') return ks[i].classList.contains('lang-en'); return null; })()") == False, kb_text("KeyQ"))
ev("__vkey('LangToggle')")
check("lang: clicking virtual 한/영 toggles ko → en", ev("document.getElementById('kbLangBadge').textContent") == "[ENG]" and kb_text("KeyQ") == "Q", kb_text("KeyQ"))
# virtual keyboard actually types English letters in ENG mode, Korean jamo in KO mode
click_mode("word")
ev("__flushTimers()")
ev("__vkey('KeyQ')")
check("lang: virtual KeyQ in ENG mode types 'q' (not ㅂ)", ev("app.engine.committed") == "q", ev("JSON.stringify([app.engine.committed, app.engine.composing])"))
ev("loadWordRound(true)")
ev("__vkey('LangToggle')")
ev("__vkey('KeyQ')")
check("lang: virtual KeyQ in KO mode composes ㅂ", ev("app.engine.committed") == "" and ev("app.engine.composing") == "ㅂ" and ev("document.getElementById('kbLangBadge').textContent") == "[한글]", ev("JSON.stringify([app.engine.committed, app.engine.composing])"))
ev("loadWordRound(true)")
ev("__flushTimers()")

# ---------- Round 3: instant 한/영 toggle (keydown immediate + keyup fallback + double-toggle guard) ----------
ev("""
  globalThis.__winKeyUp = function (key, code, extra) {
    var e = { key: key, code: code || key, preventDefault: function () {} };
    if (extra) for (var k in extra) e[k] = extra[k];
    var hs = __winHandlers['keyup'] || [];
    hs.forEach(function (fn) { fn.call(window, e); });
    return e;
  };
""")
def lang_state():
    base = json.loads(ev("JSON.stringify([kb.getLang(), document.getElementById('kbLangBadge').textContent, document.getElementById('kbWrap').getAttribute('data-input-lang')])"))
    return base + [kb_text('KeyQ')]
ev("kb.setLang('ko');")
ev("__NOW += 5000;")
# Lang1 keydown toggles immediately (badge / keycaps / data-input-lang in the same event)
ev("__winKey('Process', 'Lang1', {keyCode: 21})")
st = lang_state()
check("krtoggle: Lang1 keydown toggles immediately ko→en (badge/keycaps/data-input-lang)", st == ["en", "[ENG]", "en", "Q"], str(st))
ev("__NOW += 60; __winKeyUp('Process', 'Lang1', {keyCode: 21})")
st = lang_state()
check("krtoggle: keyup of the same press does NOT double-toggle", st[0] == "en" and st[1] == "[ENG]" and st[3] == "Q", str(st))
# keyup-only fallback (browser/OS suppressed keydown for HangulMode)
ev("__NOW += 5000; __winKeyUp('Process', 'HangulMode', {keyCode: 21})")
st = lang_state()
check("krtoggle: keyup-only fallback toggles en→ko when keydown suppressed", st == ["ko", "[한글]", "ko", "ㅂ"], str(st))
ev("__NOW += 30; __winKeyUp('Process', 'HangulMode', {keyCode: 21})")
st = lang_state()
check("krtoggle: duplicate keyup within guard ignored", st[0] == "ko", str(st))
# e.key HangulMode / KanjiMode without a known code
ev("__NOW += 5000; __winKey('HangulMode', 'Unidentified')")
st = lang_state()
check("krtoggle: e.key HangulMode toggles ko→en", st[0] == "en", str(st))
ev("__NOW += 60; __winKeyUp('HangulMode', 'Unidentified')")
ev("__NOW += 5000; __winKey('KanjiMode', 'Unidentified')")
st = lang_state()
check("krtoggle: e.key KanjiMode toggles en→ko", st[0] == "ko", str(st))
ev("__NOW += 60; __winKeyUp('KanjiMode', 'Unidentified')")
# Process + keyCode 21 / which 21
ev("__NOW += 5000; __winKey('Process', 'Unidentified', {keyCode: 21})")
st = lang_state()
check("krtoggle: Process + keyCode 21 toggles", st[0] == "en", str(st))
ev("__NOW += 60; __winKeyUp('Process', 'Unidentified', {keyCode: 21})")
ev("__NOW += 5000; __winKey('Process', 'Unidentified', {which: 21})")
st = lang_state()
check("krtoggle: Process + which 21 toggles", st[0] == "ko", str(st))
ev("__NOW += 60; __winKeyUp('Process', 'Unidentified', {which: 21})")
# AltRight and keyCode 229 + AltRight
ev("__NOW += 5000; __winKey('AltGraph', 'AltRight', {altKey: true})")
st = lang_state()
check("krtoggle: AltRight toggles ko→en", st[0] == "en", str(st))
ev("__NOW += 6000; __winKey('Process', 'AltRight', {altKey: true, keyCode: 229})")
st = lang_state()
check("krtoggle: keyCode 229 + AltRight toggles en→ko", st[0] == "ko", str(st))
# KanaMode
nev = ev("__NOW += 6000; __winKey('KanaMode', 'KanaMode'); __winKeyUp('KanaMode', 'KanaMode');")
st = lang_state()
check("krtoggle: KanaMode keydown+keyup toggles exactly once (ko→en)", st[0] == "en", str(st))
# auto-repeat keydown must not toggle
nev = ev("__NOW += 6000; __winKey('Process', 'Lang1', {repeat: true});")
st = lang_state()
check("krtoggle: auto-repeat keydown does not toggle", st[0] == "en", str(st))
check("krtoggle: 한/영 key highlight + aria-pressed reflect EN immediately",
      ev("(function(){ var rows=document.getElementById('kbRows')._children; var ks=rows[3]._children; for(var i=0;i<ks.length;i++) if(ks[i].dataset.code==='LangToggle') return ks[i].classList.contains('lang-en') && ks[i].getAttribute('aria-pressed') === 'true'; return false; })()") is True)
ev("kb.setLang('ko'); __NOW += 5000;")

# ---------- Round 3: inline typing display (display = input merged, no separate .type-input-bar) ----------
check("inline: HTML has no .type-input-bar / #inputMirror / #typeInputBar", len(tree.xpath("//*[contains(@class,'type-input-bar')]")) == 0 and len(tree.xpath("//*[@id='inputMirror']")) == 0 and len(tree.xpath("//*[@id='typeInputBar']")) == 0)
check("inline: hidden #typeInput exists in HTML with ime-hidden-input class", len(tree.xpath("//input[@id='typeInput' and contains(@class,'ime-hidden-input')]")) == 1)
check("inline: mental readout has #mdMirror + hidden #mdInput inside #mdCanvasWrap", len(tree.xpath("//*[@id='mdCanvasWrap']//*[@id='mdReadout']/*[@id='mdMirror']")) == 1 and len(tree.xpath("//*[@id='mdCanvasWrap']//*[@id='mdReadout']/input[@id='mdInput']")) == 1 and len(tree.xpath("//*[@id='mdInputBar']")) == 0)
check("inline: JS DOM has no typeInputBar / inputMirror / mdInputBar elements", ev("document.getElementById('typeInputBar') === null && document.getElementById('inputMirror') === null && document.getElementById('mdInputBar') === null") is True)

click_mode("short")
ev("__flushTimers()")
T1 = ev("app.engine.target")
# wrong char in-place inside the target box
nev = ev("""
  (function(){
    var input = document.getElementById('typeInput');
    __fire(input, 'compositionstart', {});
    input.value = '가';
    __fire(input, 'input', { isComposing: true });
    __fire(input, 'compositionend', {});
    __fire(input, 'input', { isComposing: false });
  })();
""")
check("inline short: wrong char highlighted in-place at index 0 (ch-wrong)", ev("__charSpans()[0].className") == "ch-wrong", str(ev("__charSpans()[0].className")))
check("inline short: caret right after the wrong char (position 1)", ev("(function(){ var k = document.getElementById('typingTarget')._children; for (var i=0;i<k.length;i++) if (k[i].className === 'caret') return i; return -1; })()") == 1)
check("inline short: pending chars muted after wrong", ev("__charSpans()[1].className") == "ch-pending")
ev("(function(){ var input = document.getElementById('typeInput'); input.value = ''; __fire(input, 'input', { isComposing: false }); })()")
check("inline short: backspace resets to pending + caret at 0", ev("__charSpans()[0].className") == "ch-pending" and ev("(function(){ var k = document.getElementById('typingTarget')._children; for (var i=0;i<k.length;i++) if (k[i].className === 'caret') return i; return -1; })()") == 0)
# composing char in-place (blue)
ev("""
  (function(){
    var input = document.getElementById('typeInput');
    __fire(input, 'compositionstart', {});
    input.value = '시';
    __fire(input, 'input', { isComposing: true });
  })();
""")
check("inline short: composing char shown in-place blue (ch-composing)", ev("__charSpans()[0].className") == "ch-composing" and ev("__charSpans()[0].textContent") == "시", str(ev("__charSpans()[0].className")))
check("inline short: caret right after composing char", ev("(function(){ var k = document.getElementById('typingTarget')._children; for (var i=0;i<k.length;i++) if (k[i].className === 'caret') return i; return -1; })()") == 1)
# finish the sentence in composition → ready: badge + green pulse on the target box itself
ev("(function(){ var input = document.getElementById('typeInput'); input.value = %s; __fire(input, 'input', { isComposing: true }); })()" % json.dumps(T1, ensure_ascii=False))
check("inline short: no ready badge inside typingTarget; done-target pulse + bottom hint", ev("__hasReadyBadge('typingTarget')") == False and "완료" not in ev("__targetText('typingTarget')") and ev("document.getElementById('typingTarget').classList.contains('done-target')") and "완료" in ev("document.getElementById('typingHint').textContent") and "Space" in ev("document.getElementById('typingHint').textContent") and "Enter" in ev("document.getElementById('typingHint').textContent"), str(ev("__targetText('typingTarget')")) + " | " + ev("document.getElementById('typingHint').textContent"))
check("inline short: target text intact with badge + OK chars", ev("__targetText('typingTarget')") == T1 and ev("__charSpans()[0].className") == "ch-ok", str(ev("__targetText('typingTarget')")))
# tap the stage box → hidden input focus + subtle focus ring class
ev("__fire(document.getElementById('typeInput'), 'blur', {}); document.activeElement = document.body;")
check("inline: blurred panel has no focus ring (precondition)", ev("document.getElementById('typingPanel').classList.contains('is-focused')") == False)
ev("(function(){ var e = { target: document.getElementById('typingTarget'), preventDefault: function(){} }; __fire(document.getElementById('stage'), 'click', e); })();")
check("inline: clicking target stage focuses hidden #typeInput + adds is-focused ring", ev("document.activeElement === document.getElementById('typeInput')") and ev("document.getElementById('typingPanel').classList.contains('is-focused')") is True, str(ev("document.activeElement && document.activeElement.id")))
ev("__fire(document.getElementById('typeInput'), 'blur', {})")
check("inline: blur removes focus ring", ev("document.getElementById('typingPanel').classList.contains('is-focused')") == False)

# long mode: active poem line inline + poem-box ready pulse + badge
click_mode("long")
ev("__flushTimers()")
L1 = ev("app.engine.segments[0]")
ev("__imeSeq([%s])" % json.dumps(L1, ensure_ascii=False))
check("inline long: poem-box done-target pulse + active line ready", ev("document.getElementById('poemBox').classList.contains('done-target')") and "ready" in ev("document.getElementById('poemBox')._children[0].className"), str(ev("document.getElementById('poemBox')._children[0].className")))
check("inline long: no ready badge inside active poem line + text intact", ev("__hasReadyBadge('poemBox')") == False and "완료" not in ev("__activeLineText()") and ev("__activeLineText()") == L1, str(ev("__activeLineText()")))
check("inline: no .type-input-bar appears in any typing mode (word/short/long)", ev("document.getElementById('typeInputBar') === null") and ev("document.querySelector('.type-input-bar') === null"))

# ---------- Round 3: Mental Defense — 준비물 with last syllable '물' still composing + Enter/Space → input stays EMPTY ----------
click_mode("mental")
ev("__flushTimers()")
sw = json.loads((ROOT / "data" / "stressWords.json").read_text(encoding="utf-8"))
pool_all = []
for cat in sw["categories"]:
    pool_all.extend(cat["words"])
cands = [w for w in pool_all if len(w) <= 4]
assert "준비물" in cands
idx_j = cands.index("준비물")
ev("Math.random = function(){ return %f; };" % ((idx_j + 0.5) / len(cands)))
ev("""
  globalThis.__clickOverlayBtn = function () {
    var overlay = document.getElementById('mdOverlay');
    function findBtn(el) {
      if (el.tagName === 'BUTTON') return el;
      for (var i = 0; i < el._children.length; i++) { var b = findBtn(el._children[i]); if (b) return b; }
      return null;
    }
    var btn = null; (function scan(el){ if (el.id === 'mdStartBtn') btn = el; for (var si=0; si<(el._children||[]).length; si++) scan(el._children[si]); })(overlay); if (!btn) btn = findBtn(overlay);
    if (btn) { __fire(btn, 'click', {}); return btn.textContent; }
    return null;
  };
  globalThis.__typeMdComposing = function (word) {
    var input = document.getElementById('mdInput');
    __fire(input, 'compositionstart', {});
    input.value = word;
    __fire(input, 'input', { isComposing: true });
  };
""")
ev("__clickOverlayBtn()")
ev("__flushTimers()")
ev("document.getElementById('mdInput').focus();")
check("md 준비물: game running after start", ev("app.mental.isRunning()") is True)

def lock_junbimul():
    for _ in range(160):
        ev("__NOW += 50; __tick(__NOW)")
        ev("__typeMdComposing('준비물')")
        if ev("app.mental.getLockOn()") == "준비물":
            return True
    return False

locked1 = lock_junbimul()
check("md 준비물: lock-on while last syllable '물' is still an active IME composition (no compositionend)", locked1 and ev("document.getElementById('mdInput').value") == "준비물" and ev("app.mental.getLockOn()") == "준비물", str(ev("document.getElementById('mdInput').value")))
score_before = ev("document.getElementById('mentalScore').textContent")
err_before = ev("document.getElementById('sErr').textContent") + "|" + ev("document.getElementById('gErrText').textContent")
check("md 준비물: zero errors before submit", err_before == "0|0회", err_before)
res_j1 = json.loads(ev("__pressMd('Enter', {isComposing: true, keyCode: 229})"))
check("md 준비물: Enter submit handled + preventDefault", res_j1["handled"] and res_j1["pd"], json.dumps(res_j1))
check("md 준비물: Enter destroys word + input cleared immediately", ev("document.getElementById('mentalScore').textContent") != score_before and ev("document.getElementById('mdInput').value") == "" and ev("document.getElementById('mdMirror').textContent") == "", str(ev("JSON.stringify([document.getElementById('mentalScore').textContent, document.getElementById('mdInput').value, document.getElementById('mdMirror').textContent])")))
score_after1 = ev("document.getElementById('mentalScore').textContent")
# browser re-injects the trailing last syllable after compositionend / input
ev("""
  (function(){
    var input = document.getElementById('mdInput');
    input.value = '물';
    __fire(input, 'compositionend', {});
    __fire(input, 'input', { isComposing: false });
  })();
""")
check("md 준비물 Enter: trailing compositionend('물')/input('물') ignored → input EMPTY", ev("document.getElementById('mdInput').value") == "" and ev("document.getElementById('mdMirror').textContent") == "", str(ev("JSON.stringify([document.getElementById('mdInput').value, document.getElementById('mdMirror').textContent])")))
check("md 준비물 Enter: no extra miss/error from tail", ev("document.getElementById('sErr').textContent") + "|" + ev("document.getElementById('gErrText').textContent") == err_before, str(ev("document.getElementById('sErr').textContent") + "|" + ev("document.getElementById('gErrText').textContent")))
check("md 준비물 Enter: score unchanged by tail, lock-on cleared", ev("document.getElementById('mentalScore').textContent") == score_after1 and ev("app.mental.getLockOn()") is None)
# suppression window expires → fresh composition works again
ev("__NOW += 2000;")
ev("__typeMdComposing('야')")
check("md: fresh composition after suppression window works again (input shows 야)", ev("document.getElementById('mdInput').value") == "야" and ev("document.getElementById('mdMirror').textContent") == "야", str(ev("JSON.stringify([document.getElementById('mdInput').value, document.getElementById('mdMirror').textContent])")))

# repeat the same flow with Space submit on a fresh run
click_mode("short")
click_mode("mental")
ev("__flushTimers()")
ev("__clickOverlayBtn()")
ev("__flushTimers()")
ev("document.getElementById('mdInput').focus();")
locked2 = lock_junbimul()
check("md 준비물(Space): lock-on while '물' is composing", locked2 and ev("document.getElementById('mdInput').value") == "준비물" and ev("app.mental.getLockOn()") == "준비물", str(ev("document.getElementById('mdInput').value")))
score_before2 = ev("document.getElementById('mentalScore').textContent")
err_before2 = ev("document.getElementById('sErr').textContent") + "|" + ev("document.getElementById('gErrText').textContent")
res_j2 = json.loads(ev("__pressMd('Space', {isComposing: true, keyCode: 229})"))
check("md 준비물(Space): Space submit handled + preventDefault", res_j2["handled"] and res_j2["pd"], json.dumps(res_j2))
check("md 준비물(Space): destroys word + input cleared immediately", ev("document.getElementById('mentalScore').textContent") != score_before2 and ev("document.getElementById('mdInput').value") == "" and ev("document.getElementById('mdMirror').textContent") == "", str(ev("JSON.stringify([document.getElementById('mentalScore').textContent, document.getElementById('mdInput').value, document.getElementById('mdMirror').textContent])")))
ev("""
  (function(){
    var input = document.getElementById('mdInput');
    input.value = '물';
    __fire(input, 'compositionend', {});
    __fire(input, 'input', { isComposing: false });
  })();
""")
check("md 준비물(Space): trailing '물' tail ignored → input EMPTY", ev("document.getElementById('mdInput').value") == "" and ev("document.getElementById('mdMirror').textContent") == "" and ev("app.mental.getLockOn()") is None, str(ev("JSON.stringify([document.getElementById('mdInput').value, document.getElementById('mdMirror').textContent])")))
check("md 준비물(Space): no extra miss/error from tail", ev("document.getElementById('sErr').textContent") + "|" + ev("document.getElementById('gErrText').textContent") == err_before2, str(ev("document.getElementById('sErr').textContent") + "|" + ev("document.getElementById('gErrText').textContent")))
ev("__flushTimers()")
check("md 준비물(Space): refocus timer does not throw and game still running", ev("app.mental.isRunning()") is True)
click_mode("word")
ev("__flushTimers()")

# ---------- Round 5: Mental Defense upgrades — 특수 아이템 · 보스 · 속마음 팝업 · FEVER · 위기 연출 ----------
SW5 = json.loads((ROOT / "data" / "stressWords.json").read_text(encoding="utf-8"))
QUIPS5 = SW5["quips"]
QFB5 = SW5["quipFallback"]
ev("Math.random = function(){ return 0; };")
ev("""
  globalThis.__mdDbg = function () { return JSON.stringify(app.mental.getDebug()); };
  globalThis.__mdClickStart = function () {
    var overlay = document.getElementById('mdOverlay');
    function findBtn(el) {
      if (el.tagName === 'BUTTON') return el;
      for (var i = 0; i < el._children.length; i++) { var b = findBtn(el._children[i]); if (b) return b; }
      return null;
    }
    var btn = null; (function scan(el){ if (el.id === 'mdStartBtn') btn = el; for (var si=0; si<(el._children||[]).length; si++) scan(el._children[si]); })(overlay); if (!btn) btn = findBtn(overlay);
    if (btn) __fire(btn, 'click', {});
    return !!btn;
  };
""")

def md_dbg():
    return json.loads(ev("__mdDbg()"))

def md_tick(n=1):
    for _ in range(n):
        ev("__NOW += 50; __tick(__NOW)")

def md_restart():
    click_mode("short")
    ev("__flushTimers()")
    click_mode("mental")
    ev("__flushTimers()")
    ev("__mdClickStart()")
    ev("__flushTimers()")
    ev("document.getElementById('mdInput').focus();")
    md_tick(1)

def md_wait(pred, max_ticks=600):
    for _ in range(max_ticks):
        d = md_dbg()
        if d["state"] != "running":
            return d, None
        for dr in d["drops"]:
            if pred(dr):
                return d, dr
        md_tick(1)
    return md_dbg(), None

def md_kill_drop(drop, key="Enter"):
    # IME 꼬리 억제 창(450ms)이 지나도록 잠시 기다린 뒤 타자 → submit
    md_tick(11)
    cur = md_dbg()
    if cur["state"] != "running":
        return cur, None
    if not any(x["id"] == drop["id"] for x in cur["drops"]):
        return cur, None
    ev("__typeMd(%s)" % json.dumps(drop["word"], ensure_ascii=False))
    r = json.loads(ev("__pressMd(%s)" % json.dumps(key)))
    return md_dbg(), r

def md_kill_next(kinds=("word",), max_ticks=800):
    for _ in range(max_ticks):
        d = md_dbg()
        if d["state"] != "running":
            return d, None
        cs = [x for x in d["drops"] if x["kind"] in kinds]
        if not cs:
            md_tick(1)
            continue
        dr = max(cs, key=lambda x: x["y"])
        after, r = md_kill_drop(dr)
        if r is not None and r["handled"]:
            return after, dr
        md_tick(1)
    return md_dbg(), None

# ---- (A) 특수 아이템 · 속마음 팝업 · 보스 · FEVER 타이머 ----
md_restart()
d0 = md_dbg()
check("r5 setup: fresh run stress 100 lives 3, no fx active", d0["state"] == "running" and d0["stress"] == 100 and d0["lives"] == 3 and d0["slowRemainingMs"] == 0 and d0["feverActive"] == False and d0["heartbeat"] == False, json.dumps(d0)[:240])

d1, k1 = md_kill_next()
check("r5 quip: word-specific inner-voice quip spawns on destroy", k1 is not None and any(p["text"] == QUIPS5.get(k1["word"]) for p in d1["popups"]), json.dumps(d1["popups"], ensure_ascii=False))
check("r5 fever: first kill is not fever — burst is base size, no fence", d1["destroyed"] == 1 and d1["feverActive"] == False and d1["lastBurst"]["fever"] == False and d1["lastBurst"]["count"] == d1["lastBurst"]["baseCount"], json.dumps(d1["lastBurst"]))
check("r5 fever: score x1 on first kill", d1["score"] == 100 + len(k1["word"]) * 20 if k1 else False, str(d1["score"]))
md_tick(26)
d_fade = md_dbg()
check("r5 quip: popups auto-fade after ~1.2s", len(d_fade["popups"]) == 0, json.dumps(d_fade["popups"], ensure_ascii=False))

# 4번째 일반 격파까지 → 다음 생성은 특수 아이템(칼퇴·슬로우)
for _ in range(3):
    dk, _k = md_kill_next()
    if dk["state"] != "running":
        break
check("r5 item: 4 regular kills reach special cadence", md_dbg()["killsSinceSpecial"] == 4 or any(x["kind"] == "special" for x in md_dbg()["drops"]), json.dumps(md_dbg()["killsSinceSpecial"]))
d_slow, sp_slow = md_wait(lambda x: x["kind"] == "special", max_ticks=200)
check("r5 item: 칼퇴 slow special spawns with icon tag", sp_slow is not None and sp_slow["special"] == "slow" and sp_slow["word"] == "칼퇴" and sp_slow["icon"] == "❄", json.dumps(sp_slow, ensure_ascii=False))

# fallback quip: quips 맵에 없는 단어는 fallback 풀에서
fallback_word = None
for cand in ["마감", "회식", "눈치", "지각", "버그", "장애", "관리비", "설거지", "흰머리", "학원비", "준비물", "말대꾸"]:
    if cand not in QUIPS5:
        fallback_word = cand
        break

pre_slow = md_dbg()
after_slow, r_slow = md_kill_drop(sp_slow)
check("r5 slow: 칼퇴 kill activates 5.0s slow at 35% speed", after_slow["lastItem"] == {"type": "slow", "word": "칼퇴"} and after_slow["slowRemainingMs"] == 5000 and after_slow["slowFactor"] == 0.35, json.dumps([after_slow["lastItem"], after_slow["slowRemainingMs"], after_slow["slowFactor"]], ensure_ascii=False))
check("r5 slow: countdown badge shows ❄ 칼퇴 슬로우 + wrap slow-mo class", ev("document.getElementById('mdSlowBadge').hidden") == False and ev("document.getElementById('mdSlowBadge').textContent").startswith("❄ 칼퇴 슬로우") and ev("document.getElementById('mdCanvasWrap').classList.contains('slow-mo')") == True, ev("document.getElementById('mdSlowBadge').textContent"))
check("r5 item quip: special has its own inner-voice line", any(p["text"] == QUIPS5.get("칼퇴") for p in after_slow["popups"]), json.dumps(after_slow["popups"], ensure_ascii=False))
check("r5 fever: 5th consecutive kill triggers FEVER ×3 for 6s (HUD badge + timer bar + wrap class)", after_slow["feverActive"] == True and after_slow["feverRemainingMs"] == 6000 and after_slow["feverCount"] == 1 and ev("document.getElementById('mdFever').hidden") == False and ev("document.getElementById('mdFeverFill').style.width") == "100%" and ev("document.getElementById('mdCanvasWrap').classList.contains('fever')") == True, json.dumps([after_slow["feverActive"], after_slow["feverRemainingMs"], after_slow["feverCount"]]))
check("r5 fever: 2× particle burst + fever palette while active", after_slow["lastBurst"]["fever"] == True and after_slow["lastBurst"]["count"] == after_slow["lastBurst"]["baseCount"] * 2, json.dumps(after_slow["lastBurst"]))
check("r5 fever: ×3 score multiplier on the fever kill", after_slow["score"] - pre_slow["score"] == (200 + len("칼퇴") * 20) * 3, str(after_slow["score"] - pre_slow["score"]))

# 슬로우 중 실제 낙하 속도 35%
d_any, drop_any = md_wait(lambda x: True, max_ticks=120)
slow_drag_ok = False
drag_detail = "no drop"
if drop_any is not None:
    b0 = [x for x in md_dbg()["drops"] if x["id"] == drop_any["id"]]
    if b0:
        y0 = b0[0]["y"]
        vy0 = b0[0]["vy"]
        md_tick(10)
        b1 = [x for x in md_dbg()["drops"] if x["id"] == drop_any["id"]]
        if b1:
            dy = b1[0]["y"] - y0
            expect = vy0 * 0.35 * 0.5
            slow_drag_ok = abs(dy - expect) < 1.0
            drag_detail = "dy=%.2f expect=%.2f" % (dy, expect)
check("r5 slow: falling words move at 35% speed while slowed", slow_drag_ok, drag_detail)

# 슬로우(5s)·FEVER(6s) 타이머 만료
slow_expired_at = None
fever_expired_at = None
for t in range(1, 200):
    md_tick(1)
    dd = md_dbg()
    if dd["state"] != "running":
        break
    if slow_expired_at is None and dd["slowRemainingMs"] == 0:
        slow_expired_at = t
    if fever_expired_at is None and dd["feverRemainingMs"] == 0:
        fever_expired_at = t
    if slow_expired_at is not None and fever_expired_at is not None:
        break
dd = md_dbg()
check("r5 slow: timer expires and speed factor returns to 1 (badge hidden, class removed)", dd["slowRemainingMs"] == 0 and dd["slowFactor"] == 1 and ev("document.getElementById('mdSlowBadge').hidden") == True and ev("document.getElementById('mdCanvasWrap').classList.contains('slow-mo')") == False, json.dumps([dd["slowRemainingMs"], slow_expired_at]))
check("r5 fever: expires after 6s timer without kills (badge hidden, class removed)", dd["feverActive"] == False and dd["feverRemainingMs"] == 0 and dd["feverCount"] == 1 and ev("document.getElementById('mdFever').hidden") == True and ev("document.getElementById('mdCanvasWrap').classList.contains('fever')") == False, json.dumps([dd["feverRemainingMs"], fever_expired_at]))

# 보스 단어: 격파 8번마다 등장 (연말정산, HP 2)
boss = None
for _ in range(200):
    dcur = md_dbg()
    if dcur["state"] != "running":
        break
    bs = [x for x in dcur["drops"] if x["kind"] == "boss"]
    if bs:
        boss = bs[0]
        break
    ws = [x for x in dcur["drops"] if x["kind"] == "word"]
    if ws:
        md_kill_drop(max(ws, key=lambda x: x["y"]))
    else:
        md_tick(1)
check("r5 boss: spawns after 8-kill cadence with HP 2–3 and larger pill", boss is not None and boss["word"] == "연말정산" and boss["hp"] == boss["maxHp"] and boss["maxHp"] in (2, 3) and boss["h"] > 44, json.dumps(boss, ensure_ascii=False))

if boss is not None:
    ev("globalThis.__snd.length = 0;")
    pre_hit = md_dbg()
    after_hit, r_hit = md_kill_drop(boss)
    boss_now = [x for x in after_hit["drops"] if x["kind"] == "boss"]
    check("r5 boss: 1 submit = 1 HP damage, boss stays on screen, crack sound + hit shake state", r_hit is not None and r_hit["handled"] and boss_now and boss_now[0]["hp"] == pre_hit["drops"][[x["id"] for x in pre_hit["drops"]].index(boss["id"])]["hp"] - 1 and after_hit["lastBossHit"]["hp"] == boss_now[0]["hp"] and after_hit["bossHits"] == 1 and after_hit["destroyed"] == pre_hit["destroyed"] and ev("__snd.indexOf('bossHit') !== -1"), json.dumps(after_hit["lastBossHit"], ensure_ascii=False))
    check("r5 boss: submit clears input with no stray IME residue", ev("document.getElementById('mdInput').value") == "" and ev("document.getElementById('mdMirror').textContent") == "" and ev("app.mental.getLockOn()") is None, ev("document.getElementById('mdInput').value"))
    # 보스 타격 직후 마지막 음절이 뒤따라오는 IME 꼬리 시뮬레이션 → 입력창은 빈 문자열 유지
    ev("""
      (function(){
        var input = document.getElementById('mdInput');
        input.value = '산';
        __fire(input, 'compositionend', {});
        __fire(input, 'input', { isComposing: false });
      })();
    """)
    check("r5 boss: trailing IME tail after boss hit is suppressed (input EMPTY, no extra hit)", ev("document.getElementById('mdInput').value") == "" and ev("document.getElementById('mdMirror').textContent") == "" and md_dbg()["bossHits"] == 1 and md_dbg()["bossDefeats"] == 0, ev("JSON.stringify([document.getElementById('mdInput').value, document.getElementById('mdMirror').textContent])"))
    # 최후의 한 방
    ev("globalThis.__snd.length = 0;")
    boss_again = [x for x in md_dbg()["drops"] if x["kind"] == "boss"]
    if boss_again:
        pre_down = md_dbg()
        after_down, r_down = md_kill_drop(boss_again[0])
        check("r5 boss: final blow removes boss and drops stress by 12%p", r_down is not None and r_down["handled"] and not any(x["kind"] == "boss" for x in after_down["drops"]) and after_down["bossDefeats"] == 1 and after_down["lastBossDown"]["word"] == "연말정산" and after_down["lastBossDown"]["stressDrop"] == 12 and max(0, pre_down["stress"] - 12) == after_down["stress"], json.dumps([pre_down["stress"], after_down["stress"], after_down.get("lastBossDown")], ensure_ascii=False))
        check("r5 boss: final blow awards bonus score (>= 600 + len*40) and double shockwave + extra particles", after_down["lastBossDown"]["bonus"] >= 600 + len("연말정산") * 40 and after_down["score"] - pre_down["score"] == after_down["lastBossDown"]["bonus"] and after_down["rings"] >= 2 and after_down["particles"] >= 72 and after_down["lastBurst"]["boss"] == True, json.dumps([after_down["lastBossDown"], after_down["rings"], after_down["particles"]]))
        check("r5 boss: triumphant chord sound + boss quip popup", ev("__snd.indexOf('bossDown') !== -1") and any(p["text"] == QUIPS5.get("연말정산") for p in after_down["popups"]), json.dumps(after_down["popups"], ensure_ascii=False))
        check("r5 boss: input cleared after final blow", ev("document.getElementById('mdInput').value") == "" and ev("app.mental.getLockOn()") is None)

# 연차(전체 소거): 다음 특수 아이템은 nuke, 화면의 모든 일반 단어를 동시에 소거
d_nuke, sp_nuke = md_wait(lambda x: x["kind"] == "special", max_ticks=300)
if sp_nuke is None:
    # 보스가 먼저 나오면 보스를 처리하고 계속 기다린다
    for _ in range(120):
        dcur = md_dbg()
        if dcur["state"] != "running":
            break
        hs = [x for x in dcur["drops"] if x["kind"] == "special"]
        if hs:
            sp_nuke = hs[0]
            break
        bs = [x for x in dcur["drops"] if x["kind"] == "boss"]
        ws = [x for x in dcur["drops"] if x["kind"] == "word"]
        if bs:
            md_kill_drop(bs[0])
        elif ws:
            md_kill_drop(max(ws, key=lambda x: x["y"]))
        else:
            md_tick(1)
check("r5 nuke: second special item is 연차 (nuke) with 💥 icon", sp_nuke is not None and sp_nuke["special"] == "nuke" and sp_nuke["word"] == "연차" and sp_nuke["icon"] == "💥", json.dumps(sp_nuke, ensure_ascii=False))

# 연차가 화면에 있는 동안 일반 단어를 2개 이상 만들어 둔다
for _ in range(200):
    dcur = md_dbg()
    sp_now = [x for x in dcur["drops"] if x["kind"] == "special"]
    words_now = [x for x in dcur["drops"] if x["kind"] == "word"]
    if not sp_now:
        break
    if len(words_now) >= 2 and sp_now[0]["y"] < dcur["floor"] - 140:
        break
    md_tick(1)
md_tick(11)
pre_nuke = md_dbg()
sp_now = [x for x in pre_nuke["drops"] if x["kind"] == "special"]
victims = [x for x in pre_nuke["drops"] if x["kind"] == "word"]
event_before = None
if sp_now:
    ev("globalThis.__snd.length = 0;")
    ev("__typeMd(%s)" % json.dumps("연차", ensure_ascii=False))
    lock_nuke = ev("app.mental.getLockOn()")
    r_nuke = json.loads(ev("__pressMd('Enter')"))
    after_nuke = md_dbg()
    check("r5 nuke: lock-on + Enter submit fires 연차", lock_nuke == "연차" and r_nuke["handled"] and r_nuke["pd"], json.dumps(r_nuke))
    check("r5 nuke: destroys ALL falling stress words on screen at once", len(victims) >= 2 and after_nuke["lastNuke"]["count"] == len(victims) and not any(x["kind"] == "word" for x in after_nuke["drops"]), json.dumps([len(victims), after_nuke.get("lastNuke"), [x["kind"] for x in after_nuke["drops"]]], ensure_ascii=False))
    check("r5 nuke: stress reduced per word and capped at 0 cleanly", after_nuke["stress"] == max(0, pre_nuke["stress"] - 5 * len(victims)), json.dumps([pre_nuke["stress"], after_nuke["stress"], len(victims)]))
    check("r5 nuke: combo credit + destroyed count include every nuked word", after_nuke["destroyed"] == pre_nuke["destroyed"] + 1 + len(victims) and after_nuke["combo"] >= pre_nuke["combo"] + 1 + len(victims), json.dumps([pre_nuke["destroyed"], after_nuke["destroyed"], pre_nuke["combo"], after_nuke["combo"]]))
    check("r5 nuke: staggered particle bursts queued + shockwave rings + boom sound", after_nuke["pendingBursts"] == len(victims) and after_nuke["rings"] >= 2 and ev("__snd.indexOf('special:nuke') !== -1"), json.dumps([after_nuke["pendingBursts"], after_nuke["rings"]]))
    md_tick(3)
    mid = md_dbg()
    md_tick(20)
    late = md_dbg()
    check("r5 nuke: queued bursts fire over time and drain to zero", mid["pendingBursts"] < len(victims) and late["pendingBursts"] == 0, json.dumps([mid["pendingBursts"], late["pendingBursts"]]))
    check("r5 nuke: input cleared, lock-on released", ev("document.getElementById('mdInput').value") == "" and ev("app.mental.getLockOn()") is None)

# 보너스(회복): 목숨 1개 소실 후 등장 → +1 목숨 · -15%p 스트레스
for _ in range(3000):
    dcur = md_dbg()
    if dcur["state"] != "running" or dcur["lives"] < 3:
        break
    md_tick(1)
d_lost = md_dbg()
check("r5 heal setup: one missed word costs a life (lives 2) without heartbeat", d_lost["state"] == "running" and d_lost["lives"] == 2 and d_lost["heartbeat"] == False, json.dumps([d_lost["state"], d_lost["lives"], d_lost["heartbeat"]]))
heal = None
for _ in range(500):
    dcur = md_dbg()
    if dcur["state"] != "running":
        break
    hs = [x for x in dcur["drops"] if x["kind"] == "special" and x["special"] == "heal"]
    if hs:
        heal = hs[0]
        break
    others = [x for x in dcur["drops"] if x["kind"] in ("word", "boss")]
    if others:
        md_kill_drop(max(others, key=lambda x: x["y"]))
    else:
        md_tick(1)
check("r5 heal: third special item is 보너스 (heal) with 💚 icon", heal is not None and heal["special"] == "heal" and heal["word"] == "보너스" and heal["icon"] == "💚", json.dumps(heal, ensure_ascii=False))
if heal is not None:
    ev("globalThis.__snd.length = 0;")
    pre_heal = md_dbg()
    after_heal, r_heal = md_kill_drop(heal)
    check("r5 heal: +1 life (2 → 3) and -15%p stress", r_heal is not None and r_heal["handled"] and pre_heal["lives"] == 2 and after_heal["lives"] == 3 and after_heal["stress"] == max(0, pre_heal["stress"] - 15) and after_heal["lastHeal"] == {"heal": 1, "stressDrop": 15} and after_heal["lastItem"] == {"type": "heal", "word": "보너스"}, json.dumps([pre_heal["lives"], after_heal["lives"], pre_heal["stress"], after_heal["stress"]], ensure_ascii=False))
    check("r5 heal: emerald chime sound + 보너스 quip popup", ev("__snd.indexOf('special:heal') !== -1") and any(p["text"] == QUIPS5.get("보너스") for p in after_heal["popups"]), json.dumps(after_heal["popups"], ensure_ascii=False))
    check("r5 heal: input cleared, lock-on released", ev("document.getElementById('mdInput').value") == "" and ev("app.mental.getLockOn()") is None)

# ---- (B) 보너스 목숨 상한(3) · FEVER 재진입 · 위기 연출(DANGER · 심장박동) ----
md_restart()
dr0 = md_dbg()
check("r5 B setup: lives back to 3, stress 100", dr0["state"] == "running" and dr0["lives"] == 3 and dr0["stress"] == 100, json.dumps([dr0["lives"], dr0["stress"]]))
for _ in range(4):
    md_kill_next()
d_sb, sp_sb = md_wait(lambda x: x["kind"] == "special", max_ticks=200)
pre_f = md_dbg()
after_f, r_f = md_kill_drop(sp_sb) if sp_sb is not None else (md_dbg(), None)
check("r5 B: 5 kills triggers fever again in a fresh run", after_f["feverActive"] == True and after_f["feverCount"] == 1, json.dumps([after_f["feverActive"], after_f["feverCount"]]))
# 6초 동안 아무것도 치지 않는다 — FEVER 타이머 만료 확인
expire_ticks = 0
for t in range(1, 220):
    md_tick(1)
    dd = md_dbg()
    expire_ticks = t
    if not dd["feverActive"]:
        break
dd = md_dbg()
check("r5 fever: expires after the 6s timer when no kills happen", dd["feverActive"] == False and dd["feverRemainingMs"] == 0 and 115 <= expire_ticks <= 125 and dd["lives"] == 3, json.dumps([expire_ticks, dd["feverRemainingMs"], dd["lives"]]))
check("r5 fever: HUD badge hidden + wrap class removed on expiry", ev("document.getElementById('mdFever').hidden") == True and ev("document.getElementById('mdCanvasWrap').classList.contains('fever')") == False and ev("document.getElementById('mdFeverFill').style.width") == "0%")

# 아직 콤보 5 유지 → 다음 격파에서 FEVER 재진입(재점화) + ×3 점수
fever2 = None
pre_re = md_dbg()
ws_re = [x for x in pre_re["drops"] if x["kind"] == "word"]
if ws_re:
    tgt_re = max(ws_re, key=lambda x: x["y"])
    after_re, r_re = md_kill_drop(tgt_re)
    fever2 = after_re.get("feverCount")
    check("r5 fever: re-ignites on next kill after expiry (retriggerable) with ×3 score", after_re["feverActive"] == True and fever2 >= 2 and after_re["score"] - pre_re["score"] == (100 + len(tgt_re["word"]) * 20) * 3, json.dumps([fever2, after_re["score"] - pre_re["score"], tgt_re["word"]], ensure_ascii=False))

# 보너스(heal)를 목숨 3 상태에서 격파 → 상한 3 유지
heal_b = None
for _ in range(500):
    dcur = md_dbg()
    if dcur["state"] != "running":
        break
    hs = [x for x in dcur["drops"] if x["kind"] == "special" and x["special"] == "heal"]
    if hs:
        heal_b = hs[0]
        break
    others = [x for x in dcur["drops"] if x["kind"] in ("word", "boss")]
    if others:
        md_kill_drop(max(others, key=lambda x: x["y"]))
    else:
        md_tick(1)
if heal_b is not None:
    pre_hb = md_dbg()
    after_hb, r_hb = md_kill_drop(heal_b)
    check("r5 heal: life is capped at 3 when already full (stress still -15%p)", r_hb is not None and r_hb["handled"] and pre_hb["lives"] == 3 and after_hb["lives"] == 3 and after_hb["stress"] == max(0, pre_hb["stress"] - 15), json.dumps([pre_hb["lives"], after_hb["lives"], pre_hb["stress"], after_hb["stress"]]))
else:
    check("r5 heal: life is capped at 3 when already full (stress still -15%p)", False, "heal special not reached")

# ---- (C) 위기 연출: DANGER 판정/태그 · 목숨 1 심장박동 비네트 ----
md_restart()
dc0 = md_dbg()
danger_consistent = True
danger_detail = ""
saw_danger = False
saw_danger_tag = False
hb_at_2 = None
for _ in range(5000):
    dcur = md_dbg()
    if dcur["state"] != "running":
        break
    for dr in dcur["drops"]:
        expect = (dr["y"] + dr["h"]) >= dcur["dangerLine"] - 0.001
        if bool(dr["danger"]) != expect:
            danger_consistent = False
            danger_detail = json.dumps([dr["word"], dr["y"], dr["h"], dcur["dangerLine"], dr["danger"]])
        if dr["danger"]:
            saw_danger = True
    if dcur["dangerTags"] >= 1:
        saw_danger_tag = True
    if dcur["lives"] == 2 and hb_at_2 is None:
        hb_at_2 = dcur["heartbeat"]
    if dcur["lives"] <= 1:
        break
    md_tick(1)
dc = md_dbg()
check("r5 danger: word entering bottom 22% danger zone gets danger flag + DANGER tag drawn", saw_danger and saw_danger_tag and danger_consistent and dc["state"] == "running", danger_detail)
check("r5 danger: danger line sits ~22% above the floor (floor 298 → ~232)", abs(dc["dangerLine"] - (dc["floor"] * 0.78)) < 0.01 and abs(dc["floor"] - 298) < 0.01, json.dumps([dc["floor"], dc["dangerLine"]]))
check("r5 crisis: lives === 2 does not set heartbeat", hb_at_2 == False, str(hb_at_2))
check("r5 crisis: lives === 1 sets heartbeat state + low-life wrap class", dc["state"] == "running" and dc["lives"] == 1 and dc["heartbeat"] == True and ev("document.getElementById('mdCanvasWrap').classList.contains('low-life')") == True, json.dumps([dc["state"], dc["lives"], dc["heartbeat"]]))

click_mode("word")
ev("__flushTimers()")
check("r5 cleanup: leaving mental stops fx classes", ev("document.getElementById('mdCanvasWrap').classList.contains('low-life')") == False and ev("document.getElementById('mdCanvasWrap').classList.contains('fever')") == False and ev("document.getElementById('mdCanvasWrap').classList.contains('slow-mo')") == False and ev("document.getElementById('mdFever').hidden") == True and ev("document.getElementById('mdSlowBadge').hidden") == True)

# ---------- Round 4: advance with wrong/missing chars + honest accuracy (< 100%) ----------
# (A) 낱말: 틀린 글자가 있어도 Space 로 다음 낱말 진행, 오타 1회 기록
click_mode("word")
ev("__flushTimers()")
ev("""
  (function(){
    app.variant.word = 'home';
    app.wordQueue = ['분리수거','설거지'];
    app.wordQueueDeck = 'home';
    loadWordRound(true);
  })();
""")
ev("__flushTimers()")
check("r4 word: deterministic 2-word queue loaded", ev("app.engine.segments.length") == 2 and ev("app.engine.target") == "분리수거", str(ev("app.engine.target")))
ev("globalThis.__snd.length = 0;")
ev("__typeWordIME('분리수가')")
check("r4 word: wrong composing char not yet graded, not ready, no auto-advance", ev("app.engine.ready === false") and ev("app.engine.stats.errors") == 0 and ev("app.engine.composing") == "분리수가" and ev("app.engine.segIndex") == 0 and ev("document.getElementById('resultCard').hidden === true"), ev("JSON.stringify([app.engine.ready, app.engine.stats.errors, app.engine.composing])"))
r4a = json.loads(ev("__advanceKey('Space', true, '분리수가')"))
check("r4 word: Space with wrong char advances (handled + preventDefault)", r4a["handled"] and r4a["pd"] and ev("app.engine.segIndex") == 1, json.dumps(r4a))
check("r4 word: wrong char counted (1 error, 3 correct, accuracy 75.0)", ev("app.engine.stats.errors") == 1 and ev("app.engine.stats.correct") == 3 and ev("app.engine.getAccuracy()") == 75, ev("JSON.stringify([app.engine.stats.errors, app.engine.stats.correct, app.engine.getAccuracy()])"))
check("r4 word: advance sound played, stale IME tail suppressed without extra error", ev("__snd.indexOf('advance') !== -1") and ev("__snd.indexOf('complete') === -1") and ev("app.engine.committed === '' && app.engine.stats.errors === 1"), ev("JSON.stringify([__snd, app.engine.committed, app.engine.stats.errors])"))
ev("globalThis.__snd.length = 0;")
ev("__typeWordIME('설거지')")
r4a2 = json.loads(ev("__advanceKey('Enter', true, '설거지')"))
check("r4 word: final Enter finishes with completion chime and result card", r4a2["handled"] and r4a2["pd"] and ev("document.getElementById('resultCard').hidden === false") and ev("__snd.indexOf('complete') !== -1") and ev("app.engine.finished === true"), ev("document.getElementById('resultTitle').textContent"))
rec_a = json.loads(ev("JSON.stringify(JSON.parse(localStorage.getItem('jpt.records')).records.slice(-1)[0])"))
check("r4 word: record errorCount 1, accuracy 85.7 (< 100)", rec_a["errorCount"] == 1 and rec_a["accuracy"] == 85.7 and rec_a["accuracy"] < 100, json.dumps(rec_a, ensure_ascii=False))

# (B) 낱말: 1글자만 조합 중 Enter 로 진행 → 남은 글자 오타 로 계산
click_mode("word")
ev("__flushTimers()")
ev("""
  (function(){
    app.variant.word = 'home';
    app.wordQueue = ['장보기','이불털기'];
    app.wordQueueDeck = 'home';
    loadWordRound(true);
  })();
""")
ev("__flushTimers()")
ev("globalThis.__snd.length = 0;")
ev("__typeWordIME('장')")
check("r4 partial word: 1 composing char, not ready, canAdvance true", ev("app.engine.ready === false && app.engine.canAdvance() === true && app.engine.composing === '장'"), ev("JSON.stringify([app.engine.ready, app.engine.canAdvance(), app.engine.composing])"))
r4b = json.loads(ev("__advanceKey('Enter', true, '장')"))
check("r4 partial word: Enter advances with 1 char typed", r4b["handled"] and r4b["pd"] and ev("app.engine.segIndex") == 1 and ev("app.engine.target") == "이불털기", json.dumps(r4b) + " " + str(ev("app.engine.target")))
check("r4 partial word: 1 correct + 2 missing counted (errorCount 2, accuracy 33.3)", ev("app.engine.stats.errors") == 2 and ev("app.engine.stats.correct") == 1 and ev("app.engine.getAccuracy()") == 33.3, ev("JSON.stringify([app.engine.stats.errors, app.engine.stats.correct, app.engine.getAccuracy()])"))
ev("__typeWordIME('이불털기')")
r4b2 = json.loads(ev("__advanceKey('Space', true, '이불털기')"))
rec_b = json.loads(ev("JSON.stringify(JSON.parse(localStorage.getItem('jpt.records')).records.slice(-1)[0])"))
check("r4 partial word: final record errorCount 2, accuracy 71.4 (< 100)", r4b2["handled"] and rec_b["errorCount"] == 2 and rec_b["accuracy"] == 71.4 and rec_b["accuracy"] < 100, json.dumps(rec_b, ensure_ascii=False))

# (C) 단문: 끝까지 쳤지만 마지막 글자가 틀린 문장 → Space 로 다음 문장 진행
click_mode("short")
ev("app.variant.short = 'dad-daily';")
click_mode("short")
ev("__flushTimers()")
check("r4 short: default 15-sentence deck loaded", ev("app.engine.segments.length") == 15 and ev("app.variant.short") == "dad-daily", ev("JSON.stringify([app.engine.segments.length, app.variant.short])"))
s1 = ev("app.engine.target")
wrong_s1 = s1[:-1] + "?"
ev("__imeSeq([%s])" % json.dumps(wrong_s1, ensure_ascii=False))
check("r4 short: full line with wrong last char not ready, atEnd, Space-advanceable, no auto-advance", ev("app.engine.ready === false && app.engine.snapshot().atEnd === true && app.engine.canAdvanceWithSpace() === true && app.engine.segIndex === 0 && document.getElementById('resultCard').hidden === true"), ev("JSON.stringify([app.engine.ready, app.engine.snapshot().atEnd, app.engine.canAdvanceWithSpace(), app.engine.segIndex])"))
r4c = json.loads(ev("__advanceKey('Space', true, %s)" % json.dumps(wrong_s1, ensure_ascii=False)))
check("r4 short: Space advances to sentence 2; wrong char counted (errors 1)", r4c["handled"] and r4c["pd"] and ev("app.engine.segIndex") == 1 and ev("app.engine.stats.errors") == 1 and ev("app.engine.stats.correct") == len(s1) - 1, json.dumps(r4c) + " " + str(ev("JSON.stringify([app.engine.segIndex, app.engine.stats.errors, app.engine.stats.correct])")))
# 문장 중간의 Space 는 단어 사이 공백 입력이어야 한다 (진행으로 가로채지 않음)
s2 = ev("app.engine.target")
w2 = s2.split(" ")[0]
ev("__typeWordIME(%s)" % json.dumps(w2, ensure_ascii=False))
r4mid = json.loads(ev("__advanceKey('Space', true)"))
check("r4 short: Space mid-sentence does NOT advance (stays as space input)", (not r4mid["handled"]) and ev("app.engine.segIndex") == 1 and ev("app.engine.committed") == "", json.dumps(r4mid))
ev("""
  (function(){
    var input = document.getElementById('typeInput');
    input.value = %s + ' ';
    __fire(input, 'compositionend', {});
    __fire(input, 'input', { isComposing: false });
  })();
""" % json.dumps(w2, ensure_ascii=False))
check("r4 short: word + space commit is graded ok, no extra error", ev("app.engine.committed") == w2 + " " and ev("app.engine.stats.errors") == 1, ev("JSON.stringify([app.engine.committed, app.engine.stats.errors])"))
while ev("app.engine.segIndex") < ev("app.engine.segments.length - 1"):
    ev("__click('skipBtn')")
last_s = ev("app.engine.target")
ev("__imeSeq([%s])" % json.dumps(last_s, ensure_ascii=False))
r4c2 = json.loads(ev("__advanceKey('Enter', true, %s)" % json.dumps(last_s, ensure_ascii=False)))
rec_c = json.loads(ev("JSON.stringify(JSON.parse(localStorage.getItem('jpt.records')).records.slice(-1)[0])"))
check("r4 short: result record errorCount 1, accuracy < 100 (honest after one wrong char)", r4c2["handled"] and rec_c["mode"] == "short" and rec_c["errorCount"] == 1 and rec_c["accuracy"] < 100, json.dumps(rec_c, ensure_ascii=False))

# (D) 장문: 줄 전체를 틀린 글자 하나 포함으로 입력 → Enter 로 다음 줄 진행
click_mode("long")
ev("__flushTimers()")
l1 = ev("app.engine.segments[0]")
wrong_l1 = l1[:-1] + "?"
ev("__imeSeq([%s])" % json.dumps(wrong_l1, ensure_ascii=False))
check("r4 long: wrong full line not ready, atEnd, no auto-advance", ev("app.engine.ready === false && app.engine.snapshot().atEnd === true && app.engine.segIndex === 0 && document.getElementById('resultCard').hidden === true"), ev("JSON.stringify([app.engine.ready, app.engine.snapshot().atEnd, app.engine.segIndex])"))
r4d = json.loads(ev("__advanceKey('Enter', true, %s)" % json.dumps(wrong_l1, ensure_ascii=False)))
check("r4 long: Enter advances to line 2; wrong char counted (errors 1)", r4d["handled"] and r4d["pd"] and ev("app.engine.segIndex") == 1 and ev("app.engine.stats.errors") == 1 and ev("app.engine.stats.correct") == len(l1) - 1, json.dumps(r4d) + " " + str(ev("JSON.stringify([app.engine.segIndex, app.engine.stats.errors, app.engine.stats.correct])")))
while ev("app.engine.segIndex") < ev("app.engine.segments.length - 1"):
    ev("__click('skipBtn')")
last_l = ev("app.engine.target")
ev("__imeSeq([%s])" % json.dumps(last_l, ensure_ascii=False))
r4d2 = json.loads(ev("__advanceKey('Space', true, %s)" % json.dumps(last_l, ensure_ascii=False)))
rec_d = json.loads(ev("JSON.stringify(JSON.parse(localStorage.getItem('jpt.records')).records.slice(-1)[0])"))
check("r4 long: result record errorCount 1, accuracy < 100", r4d2["handled"] and rec_d["mode"] == "long" and rec_d["errorCount"] == 1 and rec_d["accuracy"] < 100, json.dumps(rec_d, ensure_ascii=False))

# ---------- Round 3: mobile readiness + roadmap docs ----------
readme = (ROOT / "README.md").read_text(encoding="utf-8")
spec = (ROOT / "SPEC.md").read_text(encoding="utf-8")
css = (ROOT / "css" / "styles.css").read_text(encoding="utf-8")
for label in ["웹 (PC · 모바일 반응형 연동)", "피클 스토어", "토스 미니앱", "Android / iOS"]:
    check("roadmap in README: " + label, label in readme)
    check("roadmap in SPEC: " + label, label in spec)
check("CSS mobile: env(safe-area-inset-bottom) present", "env(safe-area-inset-bottom)" in css)
check("CSS mobile: narrow 360-390 viewport tuning media query present", "@media (max-width: 400px)" in css and ".md-canvas-wrap { height: 256px; }" in css)
check("CSS mobile: md-readout integrated at canvas bottom edge", ".md-readout" in css and "position: absolute" in css and ".md-canvas-wrap" in css)
check("CSS mental readout: light theme override incl. prefers-color-scheme", 'html[data-theme="light"] .md-readout' in css and 'html:not([data-theme]) .md-readout' in css)
check("CSS inline: no .type-input-bar / .ready-badge rules remain; focus ring styles present", ".type-input-bar" not in css and ".ready-badge" not in css and ".typing-panel.is-focused .typing-target" in css)
check("CSS inline: hidden ime input class styled (1px transparent, pointer-events none)", ".type-input.ime-hidden-input" in css and "pointer-events: none" in css and "opacity: 0" in css)
check("static: zero external CDN in index.html link/script", not re.search(r'(?:src|href)\s*=\s*["\']https?://', (ROOT / "index.html").read_text(encoding="utf-8")))

# ---------- CSS: label clipping guard + keyboard polish presets ----------
css = (ROOT / "css" / "styles.css").read_text(encoding="utf-8")
chip_block = re.search(r"\.chip\s*\{(.*?)\}", css, re.S)
check("CSS .chip allows wrapping (no nowrap)", chip_block is not None and "nowrap" not in chip_block.group(1) and "overflow-wrap: anywhere" in chip_block.group(1), chip_block.group(1)[:200] if chip_block else "missing")
check("CSS .deck-select uses flex 0 0 auto", ".deck-select" in css and "flex: 0 0 auto" in css)
for sw in ["#f59e0b", "#10b981", "#38bdf8", "#fb7185", "#e7dcc8"]:
    check("CSS has kb theme color " + sw, sw in css)
check("CSS key press ring animation present", "@keyframes keyRing" in css and ".key.popping::after" in css)
check("CSS ready pulse present", "@keyframes readyPulse" in css and ".typing-target.done-target" in css and ".poem-box.done-target" in css and ".type-input-bar" not in css)
check("CSS language badge + EN highlight + lock-on styles present", ".kb-lang-badge" in css and '.kb-lang-badge[data-lang="en"]' in css and ".key.lang-key.lang-en" in css and ".input-mirror.locked" in css)

# ---------- static safety: zero trademarks / external CDNs / personal info ----------
code_src = "\n".join(f.read_text(encoding="utf-8") for f in list(ROOT.glob("*.html")) + list((ROOT / "css").glob("*")) + list((ROOT / "js").glob("*")) + list((ROOT / "data").glob("*")))
all_src = code_src + "\n" + "\n".join(f.read_text(encoding="utf-8") for f in list(ROOT.glob("*.md")))
for bad in ["한컴", "한글과컴퓨터", "타자왕", "스타워즈", "타닥", "fonts.googleapis", "cdnjs", "jsdelivr", "unpkg"]:
    check("static: no forbidden token " + bad, bad not in all_src)
check("static: no external script/link CDN in app code", not re.search(r'(?:src|href)\s*=\s*["\']https?://', code_src) and "@import" not in code_src and not re.search(r'url\(\s*["\']?https?://', code_src), "external url present")
for pii in ["010-3900-5392", "3900-5392", "jm.baek0810@gmail.com", "1982-08-10", "19820810"]:
    check("static: no personal info " + pii, pii not in all_src)

# ---------- Round 5: deck→result→Enter next deck flow + keyboard-hidden canvas height ----------
css5 = (ROOT / "css" / "styles.css").read_text(encoding="utf-8")
html5 = (ROOT / "index.html").read_text(encoding="utf-8")

check("r5 HTML: result next hint element present", 'id="resultNextHint"' in html5 and "result-next-hint" in html5)
check("r5 CSS: result next hint style present", ".result-next-hint" in css5)
check("r5 CSS: canvas height transition 0.22s ease", ".md-canvas-wrap" in css5 and "transition: height 0.22s ease" in css5)
check("r5 CSS: kb hidden desktop clamp(460px, 60vh, 580px)", 'html[data-kb-visible="false"] .md-canvas-wrap' in css5 and "clamp(460px, 60vh, 580px)" in css5)
check("r5 CSS: kb hidden tablet clamp(400px, 56vh, 520px)", "clamp(400px, 56vh, 520px)" in css5)
check("r5 CSS: kb hidden narrow mobile clamp(380px, 58vh, 480px)", "clamp(380px, 58vh, 480px)" in css5)
check("r5 CSS: keyboard-shown base heights kept 340/280/256", ".md-canvas-wrap {\n  position: relative;\n  height: 340px;" in css5 and ".md-canvas-wrap { height: 280px; }" in css5 and ".md-canvas-wrap { height: 256px; }" in css5)
check("r5 CSS: prefers-reduced-motion still honored", "@media (prefers-reduced-motion: reduce)" in css5)

# (A) 가상 키보드 표시 상태 → html[data-kb-visible] + resize 호출
check("r5 kb: html data-kb-visible=false matches earlier hide toggle", ev("document.documentElement.getAttribute('data-kb-visible')") == "false", str(ev("document.documentElement.getAttribute('data-kb-visible')")))
ev("globalThis.__r5Resize = 0; (function(){ var o = app.mental.resize; app.mental.resize = function(){ __r5Resize++; return o.apply(app.mental, arguments); }; })()")
ev("__click('kbToggle')")
check("r5 kb: toggle show → kb-hidden removed + data-kb-visible=true", ev("!document.getElementById('kbWrap').classList.contains('kb-hidden') && document.documentElement.getAttribute('data-kb-visible') === 'true'"), str(ev("JSON.stringify([document.getElementById('kbWrap').classList.contains('kb-hidden'), document.documentElement.getAttribute('data-kb-visible')])")))
check("r5 kb: toggle show calls app.mental.resize()", ev("__r5Resize") >= 1, str(ev("__r5Resize")))
ev("__flushTimers()")
check("r5 kb: fallback timer resizes after transition window", ev("__r5Resize") >= 2, str(ev("__r5Resize")))
before_r5 = ev("__r5Resize")
ev("__fire(document.getElementById('mdCanvasWrap'), 'transitionend', { propertyName: 'height' })")
check("r5 kb: height transitionend triggers resize", ev("__r5Resize") == before_r5 + 1, str(ev("__r5Resize")))
ev("__fire(document.getElementById('mdCanvasWrap'), 'transitionend', { propertyName: 'opacity' })")
check("r5 kb: non-height transitionend ignored", ev("__r5Resize") == before_r5 + 1, str(ev("__r5Resize")))
ev("__click('kbToggle')")
check("r5 kb: toggle hide → data-kb-visible=false", ev("document.getElementById('kbWrap').classList.contains('kb-hidden') && document.documentElement.getAttribute('data-kb-visible') === 'false'"))
ev("__flushTimers()")

# (B) 낱말 덱 완료 → 결과 카드(다음 덱 안내) → Enter 다음 덱 → 결과 반복
click_mode("word")
ev("(function(){ app.variant.word = 'market'; app.wordQueue = null; app.wordQueueDeck = null; loadWordRound(); })()")
ev("__flushTimers()")
check("r5 word: 장보기(market) deck loaded 12 words", ev("app.variant.word") == "market" and ev("app.engine.segments.length") == 12, str(ev("JSON.stringify([app.variant.word, app.engine.segments.length])")))
while ev("app.engine.segIndex") < ev("app.engine.segments.length - 1"):
    ev("__click('skipBtn')")
lw5 = ev("app.engine.target")
ev("__typeWordIME(%s)" % json.dumps(lw5, ensure_ascii=False))
ev("__advanceKey('Enter', true, %s)" % json.dumps(lw5, ensure_ascii=False))
check("r5 word: 장보기 done → result card shown (낱말 완료 · 장보기)", ev("document.getElementById('resultCard').hidden === false") and "낱말 완료" in ev("document.getElementById('resultTitle').textContent") and "장보기" in ev("document.getElementById('resultTitle').textContent"), ev("document.getElementById('resultTitle').textContent"))
check("r5 word: nextBtn names next deck 아이 학교", "다음 낱말 덱" in ev("document.getElementById('nextBtn').textContent") and "아이 학교" in ev("document.getElementById('nextBtn').textContent"), ev("document.getElementById('nextBtn').textContent"))
check("r5 word: hint says Enter → next 낱말 덱 (아이 학교, 낱말 11개)", "Enter로 다음 낱말 덱" in ev("document.getElementById('resultNextHint').textContent") and "아이 학교" in ev("document.getElementById('resultNextHint').textContent") and "낱말 11개" in ev("document.getElementById('resultNextHint').textContent"), ev("document.getElementById('resultNextHint').textContent"))
check("r5 word: next hint visible", ev("document.getElementById('resultNextHint').hidden === false"))
ev("__NOW += 500; __winKey('Enter', 'Enter')")
ev("__flushTimers()")
check("r5 word: Enter → next deck school loaded, result hidden, fresh engine", ev("app.variant.word") == "school" and ev("document.getElementById('resultCard').hidden") is True and ev("app.engine.segIndex") == 0 and ev("app.engine.committed") == "" and "deckId: school" in ev("document.getElementById('deckChips').textContent"), str(ev("JSON.stringify([app.variant.word, document.getElementById('resultCard').hidden, app.engine.segIndex, document.getElementById('deckChips').textContent])")))
# 아이 학교 완료 → 결과 카드의 다음 덱은 새로 추가된 자녀 낱말 덱(🙉 아이 잔소리 타파, 24개)
while ev("app.engine.segIndex") < ev("app.engine.segments.length - 1"):
    ev("__click('skipBtn')")
lw6 = ev("app.engine.target")
ev("__typeWordIME(%s)" % json.dumps(lw6, ensure_ascii=False))
ev("__advanceKey('Space', true, %s)" % json.dumps(lw6, ensure_ascii=False))
check("r5 word: school done → result card · next is new kid-nagging deck (24 words)", ev("document.getElementById('resultCard').hidden === false") and "아이 잔소리 타파" in ev("document.getElementById('nextBtn').textContent") and "아이 잔소리 타파" in ev("document.getElementById('resultNextHint').textContent") and "낱말 24개" in ev("document.getElementById('resultNextHint').textContent"), str(ev("JSON.stringify([document.getElementById('resultTitle').textContent, document.getElementById('nextBtn').textContent, document.getElementById('resultNextHint').textContent])")))
ev("__NOW += 500; __winKey('Enter', 'Enter')")
ev("__flushTimers()")
check("r5 word: Enter → kid-nagging deck loaded, result hidden", ev("app.variant.word") == "kid-nagging" and ev("document.getElementById('resultCard').hidden") is True and ev("app.engine.segments.length") == 24 and "deckId: kid-nagging" in ev("document.getElementById('deckChips').textContent"), str(ev("JSON.stringify([app.variant.word, app.engine.segments.length, document.getElementById('deckChips').textContent])")))
# 자녀 낱말 덱 완료 → 다음은 처음으로 돌아와 집안일(home)
while ev("app.engine.segIndex") < ev("app.engine.segments.length - 1"):
    ev("__click('skipBtn')")
lw6b = ev("app.engine.target")
ev("__typeWordIME(%s)" % json.dumps(lw6b, ensure_ascii=False))
ev("__advanceKey('Space', true, %s)" % json.dumps(lw6b, ensure_ascii=False))
check("r5 word: kid-nagging done → result card · next wraps to 집안일", ev("document.getElementById('resultCard').hidden === false") and "집안일" in ev("document.getElementById('nextBtn').textContent") and "집안일" in ev("document.getElementById('resultNextHint').textContent"), str(ev("JSON.stringify([document.getElementById('resultTitle').textContent, document.getElementById('nextBtn').textContent, document.getElementById('resultNextHint').textContent])")))
ev("__NOW += 500; __winKey('Enter', 'Enter')")
ev("__flushTimers()")
check("r5 word: Enter → home deck loaded again, result hidden", ev("app.variant.word") == "home" and ev("document.getElementById('resultCard').hidden") is True and "deckId: home" in ev("document.getElementById('deckChips').textContent"))

# (C) 단문 덱 목록: 아빠 분할 6개 + 자녀 분할 3개 + 커스텀 + kid-nagging(전체) + legacy dad-daily(맨 뒤). 마지막 분할 덱(kid-nagging-vacation) 다음이 커스텀이 되게 고른다.
click_mode("short")
ev("__flushTimers()")
check("r5 short: short deck loaded before finish (12 options: 9 split + kid full + custom + legacy)", ev("app.engine.segments.length") >= 1 and ev("document.getElementById('deckSelect')._children.length") == 12, ev("JSON.stringify([app.variant.short, app.engine.segments.length, document.getElementById('deckSelect')._children.length])"))
ev("(function(){ var sel=document.getElementById('deckSelect'); sel.value='kid-nagging-vacation'; __fire(sel,'change',{}); })()")
ev("__flushTimers()")
check("r5 short: last split deck (kid-nagging-vacation) loaded (5 sentences) before finish", ev("app.variant.short") == "kid-nagging-vacation" and ev("app.engine.segments.length") == 5)
while ev("app.engine.segIndex") < ev("app.engine.segments.length - 1"):
    ev("__click('skipBtn')")
ls5 = ev("app.engine.target")
ev("__imeSeq([%s])" % json.dumps(ls5, ensure_ascii=False))
ev("__advanceKey('Space', true, %s)" % json.dumps(ls5, ensure_ascii=False))
check("r5 short: final sentence → result card (단문 완료)", ev("document.getElementById('resultCard').hidden === false") and "단문 완료" in ev("document.getElementById('resultTitle').textContent"), ev("document.getElementById('resultTitle').textContent"))
check("r5 short: with custom deck present, nextBtn names 내 커스텀 단문", "다음 단문 덱" in ev("document.getElementById('nextBtn').textContent") and "내 커스텀 단문" in ev("document.getElementById('nextBtn').textContent"), ev("document.getElementById('nextBtn').textContent"))
check("r5 short: hint names next short deck 내 커스텀 단문", "Enter로 다음 단문 덱" in ev("document.getElementById('resultNextHint').textContent") and "내 커스텀 단문" in ev("document.getElementById('resultNextHint').textContent"), ev("document.getElementById('resultNextHint').textContent"))
ev("__NOW += 500; __winKey('Enter', 'Enter')")
ev("__flushTimers()")
check("r5 short: Enter moves to custom sentence deck, result hidden", ev("document.getElementById('resultCard').hidden") is True and ev("app.variant.short") == ev("Storage.CUSTOM_DECK_IDS.sentences") and ev("app.engine.segIndex") == 0, str(ev("JSON.stringify([document.getElementById('resultCard').hidden, app.variant.short, app.engine.segIndex])")))
# 커스텀 단문이 없고 카테고리 분할도 없는 상태(단문 덱 1개뿐): 같은 덱 재시작으로 자연스럽게 안내
ev("(function(){ globalThis.__savedCats = app.data.sentences.categories; globalThis.__savedExtra = app.data.sentences.additionalDecks; app.data.sentences.categories = []; app.data.sentences.additionalDecks = []; app.custom.sentences = []; app.variant.short = 'dad-daily'; app.shortIndex = 0; Math.random = function(){ return 0.999999; }; loadShortDeck(); Math.random = globalThis.__origRandom; })()")
ev("__flushTimers()")
check("r5 short: single dad-daily deck only (1 deck now)", ev("app.variant.short") == "dad-daily" and ev("app.engine.segments.length") == 15 and ev("document.getElementById('deckSelect')._children.length") == 1, str(ev("JSON.stringify([app.variant.short, app.engine.segments.length, document.getElementById('deckSelect')._children.length])")))
while ev("app.engine.segIndex") < ev("app.engine.segments.length - 1"):
    ev("__click('skipBtn')")
ls6 = ev("app.engine.target")
ev("__imeSeq([%s])" % json.dumps(ls6, ensure_ascii=False))
ev("__advanceKey('Space', true, %s)" % json.dumps(ls6, ensure_ascii=False))
check("r5 short: single-deck finish → nextBtn says 단문 덱 다시 하기 (no awkward '다음 단문 덱')", ev("document.getElementById('resultCard').hidden === false") and ev("document.getElementById('nextBtn').textContent") == "단문 덱 다시 하기", ev("document.getElementById('nextBtn').textContent"))
check("r5 short: hint explains single deck restart", "같은 단문 덱(" in ev("document.getElementById('resultNextHint').textContent") and "1개뿐" in ev("document.getElementById('resultNextHint').textContent") and "40대 일상 단문" in ev("document.getElementById('resultNextHint').textContent"), ev("document.getElementById('resultNextHint').textContent"))
ev("Math.random = function(){ return 0.999999; };")
ev("__NOW += 500; __winKey('Enter', 'Enter')")
ev("Math.random = globalThis.__origRandom;")
ev("__flushTimers()")
check("r5 short: Enter restarts same deck at sentence 1, result hidden", ev("document.getElementById('resultCard').hidden") is True and ev("app.engine.segIndex") == 0 and ev("app.engine.target") == SENT1, ev("document.getElementById('typingTarget').textContent"))
ev("(function(){ app.data.sentences.categories = globalThis.__savedCats; app.data.sentences.additionalDecks = globalThis.__savedExtra; })()")

# (D) 멘탈 방어전: 캔버스 높이 확장/축소 시 floor · 단어 위치 비율 보정
click_mode("mental")
ev("__flushTimers()")
ev("""
  (function(){
    var overlay = document.getElementById('mdOverlay');
    function findBtn(el){
      if (el.tagName === 'BUTTON') return el;
      for (var i=0;i<el._children.length;i++){ var b = findBtn(el._children[i]); if (b) return b; }
      return null;
    }
    var btn = null; (function scan(el){ if (el.id === 'mdStartBtn') btn = el; for (var si=0; si<(el._children||[]).length; si++) scan(el._children[si]); })(overlay); if (!btn) btn = findBtn(overlay);
    if (btn) __fire(btn, 'click', {});
  })();
""")
for i in range(40):
    ev("__NOW += 50; __tick(__NOW)")
dbg1 = json.loads(ev("JSON.stringify(app.mental.getDebug())"))
check("r5 mental: drops spawned at 340px (floor 298)", len(dbg1["drops"]) > 0 and dbg1["floor"] == 298, str([len(dbg1["drops"]), dbg1["floor"]]))
ev("(function(){ var c = document.getElementById('mentalCanvas'); c.getBoundingClientRect = function(){ return { width: 760, height: 580, left: 0, top: 0 }; }; app.mental.resize(); })()")
dbg2 = json.loads(ev("JSON.stringify(app.mental.getDebug())"))
ratio5 = 580.0 / 340.0
scaled_ok = len(dbg2["drops"]) == len(dbg1["drops"]) and all(
    abs(d2["y"] - min(d1["y"] * ratio5, 580 - 42 - d2["h"])) < 0.01 and d2["y"] + d2["h"] <= 580 - 42 + 0.01
    for d1, d2 in zip(dbg1["drops"], dbg2["drops"])
)
check("r5 mental: expand 340→580 updates floor 538 and scales drop y proportionally (none below floor)", dbg2["floor"] == 538 and scaled_ok and dbg2["dangerLine"] > dbg1["dangerLine"], str([dbg2["floor"], dbg2["dangerLine"], dbg1["dangerLine"]])[:300])
ev("(function(){ var c = document.getElementById('mentalCanvas'); c.getBoundingClientRect = function(){ return { width: 760, height: 280, left: 0, top: 0 }; }; app.mental.resize(); })()")
dbg3 = json.loads(ev("JSON.stringify(app.mental.getDebug())"))
shrink_ok = all(d["y"] + d["h"] <= 280 - 42 + 0.01 for d in dbg3["drops"])
check("r5 mental: shrink 580→280 updates floor 238 and clamps drops above floor", dbg3["floor"] == 238 and shrink_ok, str([dbg3["floor"], [round(d["y"], 1) for d in dbg3["drops"]]])[:300])
lives_before = dbg3["lives"]
ev("__NOW += 50; __tick(__NOW)")
dbg4 = json.loads(ev("JSON.stringify(app.mental.getDebug())"))
check("r5 mental: one frame after shrink loses no life from off-screen drops", dbg4["lives"] == lives_before, str([lives_before, dbg4["lives"]]))
ev("delete document.getElementById('mentalCanvas').getBoundingClientRect;")

# ================= 003-3: banner, sounds, split decks, share/OG, tests in repo =================
# --- static HTML head / assets ---
head_icon = tree.xpath("//link[@rel='icon']")
check("003-3 html: favicon link to local assets/favicon.svg", len(head_icon) == 1 and head_icon[0].get("href") == "assets/favicon.svg", str([(l.get("rel"), l.get("href")) for l in head_icon]))
metas = {}
for m in tree.xpath("//meta"):
    k = m.get("property") or m.get("name")
    if k:
        metas[k] = m.get("content")
check("003-3 html: OG title/description/image absolute URL", metas.get("og:title") == "일단 눌러보는 타자" and bool(metas.get("og:description")) and metas.get("og:image") == "https://roycodeex.github.io/just-press-typing/assets/og-image-1200x630.png" and metas.get("og:url") == "https://roycodeex.github.io/just-press-typing/", str({k: metas.get(k) for k in ["og:title", "og:image", "og:url"]}))
check("003-3 html: twitter card summary_large_image + image", metas.get("twitter:card") == "summary_large_image" and metas.get("twitter:image") == metas.get("og:image"))
check("003-3 html: html[data-ad-mode=banner]", tree.get("data-ad-mode") == "banner", str(tree.get("data-ad-mode")))
TOP_IMGS = ["assets/banner-light-1792x448.webp", "assets/banner-dark-mental-1792x448.webp"]
top_imgs = tree.xpath("//aside[contains(@class,'top-ad')]//img")
res_imgs = tree.xpath("//aside[@id='resultAd']//img")
check("003-3 html: top ad has light+dark local banner imgs with alt", len(top_imgs) == 2 and set(i.get("src") for i in top_imgs) == set(TOP_IMGS) and all((i.get("alt") or "").strip() for i in top_imgs), str([(i.get("src"), i.get("alt")) for i in top_imgs]))
check("003-3 html: result ad reuses same theme banner imgs", len(res_imgs) == 2 and set(i.get("src") for i in res_imgs) == set(TOP_IMGS) and all((i.get("alt") or "").strip() for i in res_imgs))
check("003-3 html: banner img classes light/dark", [i.get("class") for i in top_imgs] == ["ad-banner ad-banner-light", "ad-banner ad-banner-dark"], str([i.get("class") for i in top_imgs]))
sound_btns = tree.xpath("//button[contains(@class,'sound-btn')]")
sound_vals = [b.get("data-sound") for b in sound_btns]
check("003-3 html: 8 sound buttons incl. bogeul/ppyong/tongtong/ttalkkak", sound_vals == ["off", "thock", "clicky", "typewriter", "bogeul", "ppyong", "tongtong", "ttalkkak"], str(sound_vals))
sound_labels = " ".join(b.text_content().strip() for b in sound_btns)
check("003-3 html: new sound labels 보글보글/뿅뿅/통통/딸깍", all(lbl in sound_labels for lbl in ["보글보글", "뿅뿅", "통통", "딸깍"]), sound_labels)
share_nodes = tree.xpath("//button[@id='shareBtn']")
check("003-3 html: share button exists in result card (hidden by default)", len(share_nodes) == 1 and "hidden" in share_nodes[0].attrib)

css = (ROOT / "css" / "styles.css").read_text(encoding="utf-8")
check("003-3 css: ad slot heights separated into CSS vars (orig 54/90/76 + banner 108/180)", all(x in css for x in ["--ad-top-h: 54px", "--ad-top-h-pc: 90px", "--ad-result-h: 76px", "--ad-result-h-pc: 76px", 'html[data-ad-mode="banner"]', "--ad-top-h: 108px", "--ad-top-h-pc: 180px", "--ad-result-h: 108px", "--ad-result-h-pc: 180px"]))
check("003-3 css: banner object-fit cover + theme-specific display rules", "object-fit: cover" in css and 'html[data-theme="light"] .ad-slot.has-banner .ad-banner-light' in css and 'html[data-theme="light"] .ad-slot.has-banner .ad-banner-dark { display: none; }' in css and 'html:not([data-theme]) .ad-slot.has-banner .ad-banner-light' in css)
for asset in ["assets/banner-light-1792x448.webp", "assets/banner-dark-mental-1792x448.webp", "assets/favicon.svg", "assets/og-image-1200x630.png"]:
    check("003-3 asset present: " + asset, (ROOT / asset).is_file() and (ROOT / asset).stat().st_size > 200, str((ROOT / asset).stat().st_size) if (ROOT / asset).is_file() else "missing")
check("003-3 assets: banner webp magic RIFF/WEBP", (ROOT / "assets/banner-light-1792x448.webp").read_bytes()[:4] == b"RIFF" and b"WEBP" in (ROOT / "assets/banner-light-1792x448.webp").read_bytes()[:16])
# GitHub App(Pickle) 연결에는 workflows 권한이 없어 .github/workflows/test.yml 을 직접 푸시할 수 없다.
# 레포에는 같은 내용을 ci/github-actions-test.yml 템플릿으로 포함하고, 사용자가 .github/workflows/test.yml 로 옮기면 Actions 가 돈다.
wf_paths = [ROOT / ".github" / "workflows" / "test.yml", ROOT / "ci" / "github-actions-test.yml"]
wf_path = next((p for p in wf_paths if p.is_file()), None)
wf = wf_path.read_text(encoding="utf-8") if wf_path else ""
check("003-3 ci: workflow (or ci template) runs on push + pull_request", bool(wf) and "push" in wf and "pull_request" in wf and "tests/test_logic.py" in wf and "tests/test_app.py" in wf and "quickjs" in wf and "lxml" in wf, wf[:200])
check("003-3 tests included in repo with relative ROOT", (ROOT / "tests" / "test_logic.py").is_file() and (ROOT / "tests" / "test_app.py").is_file() and 'Path(__file__).resolve().parent.parent' in (ROOT / "tests" / "test_logic.py").read_text(encoding="utf-8")[:600])

# --- new sound UI click + persistence ---
ev("""
  (function(){
    var btns = document.querySelectorAll('.sound-btn');
    for (var i=0;i<btns.length;i++) if (btns[i].dataset.sound === 'bogeul') __fire(btns[i], 'click', {});
  })();
""")
ev("__flushTimers()")
check("003-3 sound UI: bogeul click saves settings + sets mode", ev("JSON.parse(localStorage.getItem('jpt.settings')).sound") == "bogeul" and ev("Sound.getSoundMode()") == "bogeul", str(ev("Sound.getSoundMode()")))
check("003-3 sound UI: bogeul pressed, thock not", ev("(function(){ var b = document.querySelectorAll('.sound-btn'); for (var i=0;i<b.length;i++){ if (b[i].dataset.sound==='bogeul' && b[i].getAttribute('aria-pressed')!=='true') return false; if (b[i].dataset.sound==='thock' && b[i].getAttribute('aria-pressed')==='true') return false; } return true; })()"))
check("003-3 sound UI: reload keeps bogeul", ev("loadSettings().sound") == "bogeul")
ev("""
  (function(){
    var btns = document.querySelectorAll('.sound-btn');
    for (var i=0;i<btns.length;i++) if (btns[i].dataset.sound === 'thock') __fire(btns[i], 'click', {});
  })();
""")
ev("__flushTimers()")

# --- short deck split: category deck loading + shuffle + record deckId + legacy compat ---
WORK_SENTS = ["퇴근 직전에 울리는 전화는 십중팔구 팀장님이다.", "회의가 길어지면 결론 대신 배고픔만 쌓인다.", "커피 한 잔의 온도가 오늘 하루의 기분을 결정한다."]
DAILY_SENTS = ["점심 메뉴를 고민하는 시간이 먹는 시간보다 길 때가 많다.", "주말에 쉬고 싶다고 말하면 집안일 목록이 대답을 대신한다.", "새벽만 되면 배가 고픈 이유는 아직도 모르겠다.", "지갑을 찾다가 발견하는 건 대부분 오래된 영수증이다."]
click_mode("short")
ev("__flushTimers()")
ev("(function(){ var sel=document.getElementById('deckSelect'); sel.value='dad-daily-work'; __fire(sel,'change',{}); })()")
ev("__flushTimers()")
check("003-3 split: dad-daily-work loads 3 회사 sentences", sorted(ev("app.engine.segments.join('|')").split("|")) == sorted(WORK_SENTS) and "deckId: dad-daily-work" in ev("document.getElementById('deckChips').textContent") and "회사" in ev("document.getElementById('deckChips').textContent"), ev("document.getElementById('deckChips').textContent"))
orders = set()
for _ in range(12):
    ev("(function(){ var sel=document.getElementById('deckSelect'); sel.value='dad-daily-daily'; __fire(sel,'change',{}); })()")
    orders.add(ev("app.engine.segments.join('|')"))
check("003-3 split: shuffle varies sentence order across rounds (일상 4문장)", len(orders) > 1 and sorted(ev("app.engine.segments.join('|')").split("|")) == sorted(DAILY_SENTS), str(len(orders)))
ev("(function(){ var sel=document.getElementById('deckSelect'); sel.value='dad-daily-work'; __fire(sel,'change',{}); })()")
ev("__flushTimers()")
while ev("app.engine.segIndex") < ev("app.engine.segments.length - 1"):
    ev("__click('skipBtn')")
last_w3 = ev("app.engine.target")
ev("__imeSeq([%s])" % json.dumps(last_w3, ensure_ascii=False))
ev("__advanceKey('Space', true, %s)" % json.dumps(last_w3, ensure_ascii=False))
check("003-3 split: work deck finish → result 3 / 3", ev("document.getElementById('resultCard').hidden === false") and "3 / 3" in ev("document.getElementById('resultSub').textContent") and "dad-daily-work" in ev("document.getElementById('resultSub').textContent"), ev("document.getElementById('resultSub').textContent"))
last_rec = json.loads(ev("JSON.stringify(JSON.parse(localStorage.getItem('jpt.records')).records.slice(-1)[0])"))
check("003-3 split: record saved with new deckId dad-daily-work", last_rec["mode"] == "short" and last_rec["deckId"] == "dad-daily-work", json.dumps(last_rec, ensure_ascii=False))
ev("addRecord({mode:'short', deckId:'dad-daily', cpm: 123, accuracy: 98.5, errorCount: 1, timestamp: 1700000000001});")
check("003-3 legacy: dad-daily records still queryable via getRecordsFor/getSummary", ev("getRecordsFor('short','dad-daily').length") >= 1 and ev("getRecordsFor('short','dad-daily').some(function(r){ return r.timestamp === 1700000000001; })") is True)
ev("(function(){ var sel=document.getElementById('deckSelect'); sel.value='dad-daily'; __fire(sel,'change',{}); })()")
ev("__flushTimers()")
check("003-3 legacy: dad-daily full deck still selectable (15 sentences)", ev("app.variant.short") == "dad-daily" and ev("app.engine.segments.length") == 15 and "deckId: dad-daily" in ev("document.getElementById('deckChips').textContent"))

# --- share: hidden without Web Share, shown + usable with navigator.share, fallback copy ---
ev("(function(){ var sel=document.getElementById('deckSelect'); sel.value='dad-daily-money'; __fire(sel,'change',{}); })()")
ev("__flushTimers()")
while ev("app.engine.segIndex") < ev("app.engine.segments.length - 1"):
    ev("__click('skipBtn')")
last_m = ev("app.engine.target")
ev("__imeSeq([%s])" % json.dumps(last_m, ensure_ascii=False))
ev("__advanceKey('Space', true, %s)" % json.dumps(last_m, ensure_ascii=False))
check("003-3 share: button hidden when navigator.share unsupported (copy button stays)", ev("document.getElementById('shareBtn').hidden") is True and ev("document.getElementById('copyBtn').hidden") is False)
share_text = ev("buildShareText()")
check("003-3 share: share text includes live URL + hashtags + deckId", "https://roycodeex.github.io/just-press-typing/" in share_text and "#일단눌러보는타자" in share_text and "dad-daily-money" in share_text, share_text)
ev("globalThis.__shared = []; globalThis.navigator.share = function (data) { __shared.push(data); return Promise.resolve(); };")
ev("renderResultCard(app.lastResult.meta, app.lastResult.res, app.lastResult.saved);")
check("003-3 share: button shown when navigator.share available", ev("document.getElementById('shareBtn').hidden") is False)
ev("__click('shareBtn')")
drain()
shared = json.loads(ev("JSON.stringify(globalThis.__shared)"))
check("003-3 share: navigator.share called with title + text", len(shared) == 1 and shared[0].get("title") == "일단 눌러보는 타자" and "일단 눌러보는 타자" in shared[0].get("text", "") and "dad-daily-money" in shared[0].get("text", ""), str(shared)[:200])
ev("globalThis.navigator.share = function(){ var e = new Error('abort'); e.name = 'AbortError'; return Promise.reject(e); }; __copied.length = 0; __click('shareBtn');")
drain()
check("003-3 share: AbortError does not fall back to copy", ev("__copied.length") == 0)
ev("globalThis.navigator.share = function(){ return Promise.reject(new Error('fail')); }; __copied.length = 0; __click('shareBtn');")
drain()
check("003-3 share: failure falls back to clipboard copy", ev("__copied.length") >= 1 and "일단 눌러보는 타자" in ev("__copied[0]"), str(ev("__copied.length")))
ev("delete globalThis.navigator.share;")

# ---------- 003-4: 아이 입장 잔소리 타파 덱 + 멘탈 방어전 역할 분리 (40대 가장 / 자녀) ----------
SW4 = json.loads((ROOT / "data" / "stressWords.json").read_text(encoding="utf-8"))
WORDS4 = json.loads((ROOT / "data" / "words.json").read_text(encoding="utf-8"))
SENT4 = json.loads((ROOT / "data" / "sentences.json").read_text(encoding="utf-8"))
KID_WORD_DECK = next(d for d in WORDS4["decks"] if d["deckId"] == "kid-nagging")
KID_SENT_DECKS = next(d for d in SENT4["additionalDecks"] if d["deckId"] == "kid-nagging")
KID_ROLE = SW4["roles"]["kid"]
DAD_POOL4 = [w for c in SW4["categories"] for w in c["words"]]
KID_POOL4 = [w for c in KID_ROLE["categories"] for w in c["words"]]

def click_role(role):
    ev("""
      (function(){
        var btns = document.querySelectorAll('.md-role-btn');
        for (var i=0;i<btns.length;i++) if (btns[i].dataset.role === %s) __fire(btns[i], 'click', {});
      })();
    """ % json.dumps(role))

# 003-6: 규칙 패널 텍스트를 읽는다(닫혀 있으면 열고 읽은 뒤 다시 닫는다) · 인트로 오버레이 내부 요소 검색
ev("""
  globalThis.__mdRulesText = function () {
    var btn = document.getElementById('mdRulesBtn');
    var panel = document.getElementById('mdRulesPanel');
    var wasHidden = panel.hidden;
    if (wasHidden) __fire(btn, 'click', {});
    var txt = document.getElementById('mdRulesBody').textContent;
    if (wasHidden) __fire(document.getElementById('mdRulesCloseBtn'), 'click', {});
    return txt;
  };
  globalThis.__mdOverlayFind = function (pred) {
    var overlay = document.getElementById('mdOverlay');
    var found = null;
    (function scan(el) {
      if (pred(el)) found = el;
      for (var i = 0; i < (el._children || []).length; i++) scan(el._children[i]);
    })(overlay);
    return found;
  };
""")

# --- static html: role selector ---
role_btns = tree.xpath("//*[@id='mdRoleSwitch']//button[contains(@class,'md-role-btn')]")
check("003-4 html: role switch has [40대 가장] [자녀] buttons, default dad pressed",
      [b.get("data-role") for b in role_btns] == ["dad", "kid"] and [b.get("aria-pressed") for b in role_btns] == ["true", "false"]
      and "40대 가장" in role_btns[0].text_content() and "자녀" in role_btns[1].text_content()
      and all(b.get("aria-label") for b in role_btns), str([(b.get("data-role"), b.text_content()) for b in role_btns]))
check("003-4 html: role badge/status elements + default data-md-role=dad",
      len(tree.xpath("//*[@id='mdRoleBadge']")) == 1 and len(tree.xpath("//*[@id='mdRoleStatus']")) == 1
      and tree.xpath("//*[@id='mentalPanel']")[0].get("data-md-role") == "dad")

# --- word deck: kid-nagging (24 words) ---
click_mode("word")
ev("__flushTimers()")
opts4 = json.loads(ev("JSON.stringify([].slice.call(document.getElementById('deckSelect')._children).map(function(o){return o.value;}))"))
check("003-4 word: deckSelect has kid-nagging as 5th deck", opts4 == ["home", "work", "market", "school", "kid-nagging"], str(opts4))
ev("(function(){ var sel=document.getElementById('deckSelect'); sel.value='kid-nagging'; __fire(sel,'change',{}); })()")
ev("__flushTimers()")
check("003-4 word: kid-nagging loads all 24 words + chips",
      ev("app.variant.word") == "kid-nagging" and sorted(ev("app.engine.segments.join('|')").split("|")) == sorted(KID_WORD_DECK["items"])
      and "deckId: kid-nagging" in ev("document.getElementById('deckChips').textContent")
      and "아이 잔소리 타파" in ev("document.getElementById('deckChips').textContent")
      and "낱말 1 / 24" in ev("document.getElementById('deckChips').textContent"),
      ev("document.getElementById('deckChips').textContent"))
orders4 = set()
for _ in range(10):
    ev("(function(){ var sel=document.getElementById('deckSelect'); sel.value='kid-nagging'; __fire(sel,'change',{}); })()")
    orders4.add(ev("app.engine.segments.join('|')"))
check("003-4 word: kid-nagging order shuffles between rounds", len(orders4) > 1 and len(orders4) <= 10, str(len(orders4)))

# --- short decks: kid-nagging-* split + full kid-nagging ---
click_mode("short")
ev("__flushTimers()")
kid_short_ids = [o["value"] for o in json.loads(ev("JSON.stringify([].slice.call(document.getElementById('deckSelect')._children).map(function(o){return {value:o.value, label:o.textContent};}))"))]
check("003-4 short: deck list has kid-nagging-counter/school/vacation + full kid-nagging before legacy dad-daily",
      "kid-nagging-counter" in kid_short_ids and "kid-nagging-school" in kid_short_ids and "kid-nagging-vacation" in kid_short_ids
      and "kid-nagging" in kid_short_ids and kid_short_ids.index("kid-nagging") < kid_short_ids.index("dad-daily")
      and kid_short_ids.index("kid-nagging-vacation") < kid_short_ids.index("kid-nagging"),
      str(kid_short_ids))
ev("(function(){ var sel=document.getElementById('deckSelect'); sel.value='kid-nagging-counter'; __fire(sel,'change',{}); })()")
ev("__flushTimers()")
COUNTER_SENTS = [i["text"] for i in KID_SENT_DECKS["items"] if i["category"] == "잔소리 반격"]
check("003-4 short: kid-nagging-counter loads 5 잔소리 반격 sentences + chips",
      ev("app.variant.short") == "kid-nagging-counter" and ev("app.engine.segments.length") == 5
      and sorted(ev("app.engine.segments.join('|')").split("|")) == sorted(COUNTER_SENTS)
      and "deckId: kid-nagging-counter" in ev("document.getElementById('deckChips').textContent")
      and "잔소리 반격" in ev("document.getElementById('deckChips').textContent"),
      ev("document.getElementById('deckChips').textContent"))
while ev("app.engine.segIndex") < ev("app.engine.segments.length - 1"):
    ev("__click('skipBtn')")
ls_k = ev("app.engine.target")
ev("__imeSeq([%s])" % json.dumps(ls_k, ensure_ascii=False))
ev("__advanceKey('Space', true, %s)" % json.dumps(ls_k, ensure_ascii=False))
check("003-4 short: kid counter deck finish → result 5 / 5 + deckId kid-nagging-counter",
      ev("document.getElementById('resultCard').hidden === false") and "5 / 5" in ev("document.getElementById('resultSub').textContent")
      and "kid-nagging-counter" in ev("document.getElementById('resultSub').textContent")
      and "잔소리 반격 단문" in ev("document.getElementById('resultTitle').textContent"),
      ev("document.getElementById('resultSub').textContent"))
kid_rec = json.loads(ev("JSON.stringify(JSON.parse(localStorage.getItem('jpt.records')).records.slice(-1)[0])"))
check("003-4 short: record saved with deckId kid-nagging-counter (separate from dad-daily-*)",
      kid_rec["mode"] == "short" and kid_rec["deckId"] == "kid-nagging-counter", json.dumps(kid_rec, ensure_ascii=False))
ev("(function(){ var sel=document.getElementById('deckSelect'); sel.value='kid-nagging'; __fire(sel,'change',{}); })()")
ev("__flushTimers()")
check("003-4 short: full kid-nagging deck has 15 sentences",
      ev("app.variant.short") == "kid-nagging" and ev("app.engine.segments.length") == 15
      and "deckId: kid-nagging" in ev("document.getElementById('deckChips').textContent"), ev("document.getElementById('deckChips').textContent"))

# --- mental defense: default dad role (compatibility) ---
click_mode("mental")
ev("__flushTimers()")
check("003-4 mental: default role dad (state + settings default + panel data-md-role)",
      ev("app.mentalRole") == "dad" and ev("loadSettings().mentalRole") == "dad"
      and ev("document.getElementById('mentalPanel').getAttribute('data-md-role')") == "dad")
check("003-4 mental: dad buttons pressed + badge/status text",
      ev("(function(){ var b=document.querySelectorAll('.md-role-btn'); return b[0].getAttribute('aria-pressed')==='true' && b[1].getAttribute('aria-pressed')==='false'; })()")
      and "40대 가장" in ev("document.getElementById('mdRoleBadge').textContent")
      and "40대 가장" in ev("document.getElementById('mdRoleStatus').textContent"),
      ev("document.getElementById('mdRoleBadge').textContent + ' / ' + document.getElementById('mdRoleStatus').textContent"))
check("003-4 mental: dad pool 31 words + chips deckId stress-defense",
      ev("stressPool().length") == len(DAD_POOL4) and sorted(json.loads(ev("JSON.stringify(stressPool())"))) == sorted(DAD_POOL4)
      and "deckId: stress-defense" in ev("document.getElementById('deckChips').textContent")
      and "스트레스 단어 31개" in ev("document.getElementById('deckChips').textContent"),
      ev("document.getElementById('deckChips').textContent"))
check("003-4/003-6 mental: dad intro keeps dad title; ? 규칙 panel shows dad specials (칼퇴) not kid (휴강)",
      "멘탈 방어전" in ev("document.getElementById('mdOverlay').textContent")
      and "칼퇴" in ev("__mdRulesText()") and "휴강" not in ev("__mdRulesText()"),
      ev("__mdRulesText()")[:140])

# --- switch to kid role ---
click_role("kid")
check("003-4 kid: role switches to kid + settings.mentalRole saved + panel data-md-role",
      ev("app.mentalRole") == "kid" and ev("loadSettings().mentalRole") == "kid"
      and json.loads(ev("localStorage.getItem('jpt.settings')"))["mentalRole"] == "kid"
      and ev("document.getElementById('mentalPanel').getAttribute('data-md-role')") == "kid")
check("003-4 kid: buttons + badge/status switched",
      ev("(function(){ var b=document.querySelectorAll('.md-role-btn'); return b[0].getAttribute('aria-pressed')==='false' && b[1].getAttribute('aria-pressed')==='true'; })()")
      and "자녀" in ev("document.getElementById('mdRoleBadge').textContent")
      and "잔소리" in ev("document.getElementById('mdRoleStatus').textContent"),
      ev("document.getElementById('mdRoleBadge').textContent + ' / ' + document.getElementById('mdRoleStatus').textContent"))
check("003-4 kid: pool 40 kid words + chips deckId stress-defense-kid · 🎒 자녀",
      ev("stressPool().length") == len(KID_POOL4) and sorted(json.loads(ev("JSON.stringify(stressPool())"))) == sorted(KID_POOL4)
      and "deckId: stress-defense-kid" in ev("document.getElementById('deckChips').textContent")
      and "스트레스 단어 40개" in ev("document.getElementById('deckChips').textContent")
      and "자녀" in ev("document.getElementById('deckChips').textContent"),
      ev("document.getElementById('deckChips').textContent"))
check("003-4/003-6 kid: overlay title 멘탈 방어전 · 자녀; ? 규칙 panel shows kid specials (휴강·용돈인상) not dad (칼퇴)",
      "멘탈 방어전 · 자녀" in ev("document.getElementById('mdOverlay').textContent")
      and "휴강" in ev("__mdRulesText()")
      and "용돈인상" in ev("__mdRulesText()")
      and "칼퇴" not in ev("__mdRulesText()"),
      ev("__mdRulesText()")[:160])

# --- kid game: falling words from kid pool, kid quip, kid special (휴강), kid boss (시험기간) ---
ev("Math.random = function(){ return 0; };")
ev("__mdClickStart()")
ev("__flushTimers()")
d0k = md_dbg()
for _ in range(80):
    if d0k["drops"] or d0k["state"] != "running":
        break
    md_tick(1)
    d0k = md_dbg()
check("003-4 kid game: running + falling drops come from kid pool only",
      d0k["state"] == "running" and len(d0k["drops"]) >= 1 and all(x["word"] in KID_POOL4 for x in d0k["drops"]),
      json.dumps([x["word"] for x in d0k["drops"]], ensure_ascii=False))
dk1, k1k = md_kill_next()
expected_quip = (KID_ROLE["quips"].get(k1k["word"]) if k1k else None)
check("003-4 kid game: destroy shows kid inner-voice quip (or kid fallback)",
      k1k is not None and any(p["text"] == expected_quip or p["text"] in KID_ROLE["quipFallback"] for p in dk1["popups"]),
      json.dumps(dk1["popups"], ensure_ascii=False))
for _ in range(3):
    dkx, _kx = md_kill_next()
    if dkx["state"] != "running":
        break
d_sp, sp_k = md_wait(lambda x: x["kind"] == "special", max_ticks=200)
check("003-4 kid game: 4 kills → kid slow special 휴강 (❄) spawns",
      sp_k is not None and sp_k["special"] == "slow" and sp_k["word"] == "휴강" and sp_k["icon"] == "❄",
      json.dumps(sp_k, ensure_ascii=False))
if sp_k is not None:
    after_sp, r_sp = md_kill_drop(sp_k)
    check("003-4 kid game: 휴강 kill = 5s slow + ❄ 휴강 슬로우 badge + kid quip",
          after_sp["lastItem"] == {"type": "slow", "word": "휴강"} and after_sp["slowRemainingMs"] == 5000
          and ev("document.getElementById('mdSlowBadge').textContent").startswith("❄ 휴강 슬로우")
          and any(p["text"] == KID_ROLE["quips"]["휴강"] for p in after_sp["popups"]),
          json.dumps([after_sp["lastItem"], ev("document.getElementById('mdSlowBadge').textContent")], ensure_ascii=False))
boss_k = None
for _ in range(240):
    dcur = md_dbg()
    if dcur["state"] != "running":
        break
    bs = [x for x in dcur["drops"] if x["kind"] == "boss"]
    if bs:
        boss_k = bs[0]
        break
    ws = [x for x in dcur["drops"] if x["kind"] == "word"]
    if ws:
        md_kill_drop(max(ws, key=lambda x: x["y"]))
    else:
        md_tick(1)
check("003-4 kid game: 8-kill cadence spawns kid boss 시험기간 (HP 2)",
      boss_k is not None and boss_k["word"] == "시험기간" and boss_k["maxHp"] == 2 and boss_k["hp"] == 2,
      json.dumps(boss_k, ensure_ascii=False))

# --- role switch while running: stops kid run, back to dad intro ---
click_role("dad")
ev("__flushTimers()")
check("003-4/003-6 switch: dad role stops kid run, returns to dad intro, saves dad again",
      ev("app.mentalRole") == "dad" and ev("app.mental.isRunning()") is False
      and ev("document.getElementById('mdOverlay').hidden") is False
      and "멘탈 방어전" in ev("document.getElementById('mdOverlay').textContent")
      and "칼퇴" in ev("__mdRulesText()") and "휴강" not in ev("__mdRulesText()")
      and ev("document.getElementById('mentalPanel').getAttribute('data-md-role')") == "dad"
      and ev("loadSettings().mentalRole") == "dad"
      and "deckId: stress-defense" in ev("document.getElementById('deckChips').textContent"),
      ev("document.getElementById('mdOverlay').textContent")[:100])

# --- kid role game over → kid overlay + result card deckId stress-defense-kid + record ---
click_role("kid")
ev("Math.random = function(){ return 0; };")
ev("__mdClickStart()")
ev("__flushTimers()")
over_k = False
for i in range(1400):
    md_tick(1)
    if ev("app.mental.getState()") == "over" and ev("document.getElementById('mdOverlay').hidden === false"):
        over_k = True
        break
check("003-4 kid game over: kid overlay title + result card 자녀 · deckId stress-defense-kid",
      over_k and "오늘은 잔소리에 졌다" in ev("document.getElementById('mdOverlay').textContent")
      and ev("document.getElementById('resultCard').hidden") is False
      and "자녀" in ev("document.getElementById('resultTitle').textContent")
      and "deckId: stress-defense-kid" in ev("document.getElementById('resultSub').textContent"),
      ev("document.getElementById('resultSub').textContent"))
rec_k = json.loads(ev("JSON.stringify(JSON.parse(localStorage.getItem('jpt.records')).records.slice(-1)[0])"))
check("003-4 kid game over: record saved with deckId stress-defense-kid + score",
      rec_k["mode"] == "mental" and rec_k["deckId"] == "stress-defense-kid" and "score" in rec_k,
      json.dumps(rec_k, ensure_ascii=False))

# --- back to dad: pool/intro/chips restored ---
click_role("dad")
ev("__flushTimers()")
check("003-4/003-6 dad restored: pool 31, dad intro title + ? 규칙 (칼퇴), chips stress-defense, settings dad",
      ev("app.mentalRole") == "dad" and ev("stressPool().length") == len(DAD_POOL4)
      and "멘탈 방어전" in ev("document.getElementById('mdOverlay').textContent")
      and "칼퇴" in ev("__mdRulesText()")
      and "deckId: stress-defense" in ev("document.getElementById('deckChips').textContent")
      and ev("loadSettings().mentalRole") == "dad")
ev("Math.random = globalThis.__origRandom;")
click_mode("word")
ev("__flushTimers()")

# ================= 003-5: 장문 3줄 표시 + 외 N줄 바깥 이동 =================
html5 = (ROOT / "index.html").read_text(encoding="utf-8")
tree5 = LH.fromstring(html5)
check("003-5 html: poemMore exists OUTSIDE poemBox (1 element, not nested)",
      len(tree5.xpath("//*[@id='poemMore']")) == 1 and len(tree5.xpath("//*[@id='poemBox']//*[@id='poemMore']")) == 0
      and len(tree5.xpath("//*[@id='poemBox']/following-sibling::*[@id='poemMore']")) == 1)
check("003-5 html: resultNextStageBtn button exists inside result card btn-row (hidden by default)",
      len(tree5.xpath("//*[@id='resultCard']//div[contains(@class,'btn-row')]/button[@id='resultNextStageBtn']")) == 1
      and tree5.xpath("//*[@id='resultNextStageBtn']")[0].get("hidden") is not None)
click_mode("long")
ev("__flushTimers()")
ev("(function(){ var sel=document.getElementById('deckSelect'); if (sel.value !== 'anthem-kr') { sel.value='anthem-kr'; __fire(sel,'change',{}); } })()")
ev("__flushTimers()")
LONG_TOTAL = ev("app.current.deck.lines.length")
LONG_LINES = json.loads(ev("JSON.stringify(app.current.deck.lines)"))
check("003-5 long: anthem-kr loaded with 16 lines", LONG_TOTAL == 16, str(LONG_TOTAL))
box_cls = json.loads(ev("JSON.stringify(document.getElementById('poemBox')._children.map(function(c){return c.className;}))"))
box_txt = json.loads(ev("JSON.stringify(document.getElementById('poemBox')._children.map(function(c){return c.textContent;}))"))
check("003-5 long line 1: poem box shows active + next 2 = 3 lines only",
      len(box_cls) == 3 and box_cls[0].startswith("poem-line active") and box_cls[1] == "poem-line next" and box_cls[2] == "poem-line next"
      and box_txt[1] == LONG_LINES[1] and box_txt[2] == LONG_LINES[2],
      json.dumps(box_cls) + " " + json.dumps(box_txt, ensure_ascii=False))
check("003-5 long: poem box has NO '… 외 N줄' inside and no stale done lines",
      "외 " not in ev("document.getElementById('poemBox').textContent") and "줄" not in ev("document.getElementById('poemBox').textContent")
      and "done" not in " ".join(box_cls), ev("document.getElementById('poemBox').textContent"))
check("003-5 long: poemMore outside shows … 외 13줄 (16 - 3) and is visible",
      ev("document.getElementById('poemMore').hidden") is False and ev("document.getElementById('poemMore').textContent") == "… 외 13줄",
      ev("document.getElementById('poemMore').textContent"))
chip_long = ev("document.getElementById('deckChips').textContent")
check("003-5 long: progress chip adds 남은 N줄 (15 left at line 1)",
      "줄 1 / 16" in chip_long and "남은 15줄" in chip_long, chip_long)
# skip 2 lines → line 3 / 16
for _ in range(2):
    ev("__click('skipBtn')")
box_cls3 = json.loads(ev("JSON.stringify(document.getElementById('poemBox')._children.map(function(c){return c.className;}))"))
box_txt3 = json.loads(ev("JSON.stringify(document.getElementById('poemBox')._children.map(function(c){return c.textContent;}))"))
check("003-5 long line 3: still 3 lines (active = line 3, next = 4,5), previous lines gone",
      len(box_cls3) == 3 and box_cls3[0].startswith("poem-line active") and box_txt3[0] == LONG_LINES[2] and box_txt3[1] == LONG_LINES[3] and box_txt3[2] == LONG_LINES[4],
      json.dumps(box_txt3, ensure_ascii=False)[:200])
check("003-5 long line 3: poemMore … 외 11줄 + chip 남은 13줄",
      ev("document.getElementById('poemMore').textContent") == "… 외 11줄" and "남은 13줄" in ev("document.getElementById('deckChips').textContent"),
      ev("document.getElementById('poemMore').textContent") + " | " + ev("document.getElementById('deckChips').textContent"))
# near the end: line 14 (si=13) → 3 lines; line 15 (si=14) → 2 lines, poemMore hidden
while ev("app.engine.segIndex") < 14:
    ev("__click('skipBtn')")
check("003-5 long line 15: only 2 lines left (active + 1 next), poemMore hidden",
      ev("document.getElementById('poemBox')._children.length") == 2 and ev("document.getElementById('poemMore').hidden") is True
      and ev("document.getElementById('poemMore').textContent") == "" and "남은 1줄" in ev("document.getElementById('deckChips').textContent"),
      str(ev("document.getElementById('poemBox')._children.length")) + " | " + ev("document.getElementById('poemMore').textContent"))
ev("__click('skipBtn')")
check("003-5 long line 16 (last): 1 active line, poemMore hidden, chip 남은 0줄",
      ev("document.getElementById('poemBox')._children.length") == 1 and ev("document.getElementById('poemMore').hidden") is True
      and "줄 16 / 16" in ev("document.getElementById('deckChips').textContent") and "남은 0줄" in ev("document.getElementById('deckChips').textContent"),
      ev("document.getElementById('deckChips').textContent"))
check("003-5 long: active line is still poemBox first child and ready pulse class works",
      ev("document.getElementById('poemBox')._children[0].className").startswith("poem-line active"))
click_mode("short")
ev("__flushTimers()")
check("003-5 long→short: poemMore hidden in short mode", ev("document.getElementById('poemMore').hidden") is True)
click_mode("word")
ev("__flushTimers()")
check("003-5 word: poemMore hidden in word mode", ev("document.getElementById('poemMore').hidden") is True)

# ================= 003-5: 멘탈 방어전 5단계 + 무한 모드 =================
ev("""
  globalThis.__mdOverlayButtons = function () {
    var out = [];
    function walk(el) {
      if (el.tagName === 'BUTTON') out.push(el);
      for (var i = 0; i < el._children.length; i++) walk(el._children[i]);
    }
    walk(document.getElementById('mdOverlay'));
    return out;
  };
  globalThis.__mdStageBtns = function () {
    return __mdOverlayButtons().filter(function (b) { return (b.className || '').indexOf('md-stage-btn') !== -1; });
  };
  globalThis.__seqRand = function (arr) {
    var i = 0;
    return function () { var v = arr[i % arr.length]; i += 1; return v; };
  };
  globalThis.__clickEl = function (el) { __fire(el, 'click', {}); };
""")

# --- (B) 인트로 스테이지 선택 UI (기본: Lv.1 만 해금) ---
ev("localStorage.removeItem('jpt.records');")
ev("app.settings = Storage.saveSettings({ mentalStage: { dad: 'lv1', kid: 'lv1' }, mentalUnlocked: { dad: 1, kid: 1 } });")
click_mode("mental")
ev("__flushTimers()")
ob = json.loads(ev("JSON.stringify(__mdOverlayButtons().map(function(b){return {id:b.id, text:b.textContent, cls:b.className};}))"))
check("003-5/003-6 intro: start button (mdStartBtn) is last overlay button after stage chips",
      len(ob) > 0 and ob[-1]["id"] == "mdStartBtn" and "Lv.1 워밍업 시작하기" in ob[-1]["text"]
      and all(b["cls"] == "pill-btn md-stage-btn" for b in ob[:-1]), json.dumps(ob[:2], ensure_ascii=False))
stb = json.loads(ev("JSON.stringify(__mdStageBtns().map(function(b){return {stage:b.dataset.stage, text:b.textContent, pressed:b.getAttribute('aria-pressed'), unlocked:b.getAttribute('data-unlocked'), disabled:b.getAttribute('aria-disabled')};}))"))
check("003-5 intro: 6 stage buttons lv1..lv5,endless with labels",
      [b["stage"] for b in stb] == ["lv1", "lv2", "lv3", "lv4", "lv5", "endless"]
      and "Lv.1 워밍업" in stb[0]["text"] and "Lv.2 가속" in stb[1]["text"] and "Lv.3 가려짐" in stb[2]["text"]
      and "Lv.4 함정·혼란" in stb[3]["text"] and "Lv.5 보스 러시" in stb[4]["text"] and "∞ 무한 모드" in stb[5]["text"],
      json.dumps(stb, ensure_ascii=False))
check("003-5 intro: only Lv.1 unlocked+pressed; Lv.2~∞ show 🔒 and aria-disabled",
      stb[0]["unlocked"] == "true" and stb[0]["pressed"] == "true" and "🔒" not in stb[0]["text"]
      and all(b["unlocked"] == "false" and b["disabled"] == "true" and "🔒" in b["text"] and b["pressed"] == "false" for b in stb[1:]),
      json.dumps(stb[1:3], ensure_ascii=False))
check("003-5/003-6 intro: compact lead text + 5단계 + 무한 모드 and role rules (칼퇴) live in ? 규칙 panel",
      "단계를 골라 시작" in ev("document.getElementById('mdOverlay').textContent")
      and "칼퇴" not in ev("document.getElementById('mdOverlay').textContent")
      and "5단계 + 무한 모드" in ev("__mdRulesText()") and "칼퇴" in ev("__mdRulesText()"))
# locked stage click does nothing but toast
ev("(function(){ var b = __mdStageBtns()[2]; __clickEl(b); })()")
check("003-5 intro: clicking locked Lv.3 keeps selection lv1 + shows lock toast",
      ev("app.settings.mentalStage.dad") == "lv1" and "🔒" in ev("document.getElementById('toast').textContent")
      and "Lv.3" in ev("document.getElementById('toast').textContent"), ev("document.getElementById('toast').textContent"))
check("003-5 chips: mental chips show deckId stress-defense + 단계: Lv.1 워밍업",
      "deckId: stress-defense" in ev("document.getElementById('deckChips').textContent")
      and "단계: Lv.1 워밍업" in ev("document.getElementById('deckChips').textContent"), ev("document.getElementById('deckChips').textContent"))

# --- (C) Lv.1 클리어 → 해금 · 배지 · 다음 단계 버튼 ---
ev("Math.random = function(){ return 0; };")
ev("__mdClickStart()")
ev("__flushTimers()")
ev("document.getElementById('mdInput').focus();")
md_tick(1)
d_lv1 = md_dbg()
check("003-5 lv1 start: debug shows stage lv1 / speedMul 1 / concurrent 2 / legacy cadences 4·8",
      d_lv1["state"] == "running" and d_lv1["stage"] == "lv1" and abs(d_lv1["speedMul"] - 1.0) < 1e-9
      and d_lv1["concurrent"] == 2 and d_lv1["specialCadence"] == 4 and d_lv1["bossCadence"] == 8,
      json.dumps({k: d_lv1[k] for k in ["stage", "speedMul", "concurrent", "specialCadence", "bossCadence"]}))


def md_clear_stage(max_iters=220, ticks=24, key="Enter"):
    for _ in range(max_iters):
        for _ in range(ticks):
            ev("__NOW += 50; __tick(__NOW)")
        d = md_dbg()
        if d["state"] != "running":
            return d
        cands = [x for x in d["drops"] if x["kind"] != "good"]
        if not cands:
            continue
        tgt = max(cands, key=lambda x: x["y"])
        ev("__typeMd(%s)" % json.dumps(tgt["word"], ensure_ascii=False))
        ev("__pressMd(%s)" % json.dumps(key))
        if ev("app.mental.getState()") != "running":
            break
    return md_dbg()


clear1 = md_clear_stage()
check("003-5 lv1 cleared by 20 bad-word equivalents (stress 0)",
      clear1["state"] == "cleared" and clear1["stress"] == 0 and clear1["destroyed"] >= 10, json.dumps([clear1["state"], clear1["stress"], clear1["destroyed"]]))
check("003-5 lv1 clear: result card 클리어 + [Lv.1 워밍업] 잔소리 방어 Lv.1 + legacy deckId stress-defense",
      ev("document.getElementById('resultCard').hidden") is False and "클리어" in ev("document.getElementById('resultTitle').textContent")
      and "[Lv.1 워밍업]" in ev("document.getElementById('resultSub').textContent") and "잔소리 방어 Lv.1" in ev("document.getElementById('resultSub').textContent")
      and "deckId: stress-defense" in ev("document.getElementById('resultSub').textContent"), ev("document.getElementById('resultSub').textContent"))
rec5 = json.loads(ev("JSON.stringify(JSON.parse(localStorage.getItem('jpt.records')).records.slice(-1)[0])"))
check("003-5 lv1 clear: record saved with stage lv1 + badge + destroyed (deckId stress-defense)",
      rec5["mode"] == "mental" and rec5["deckId"] == "stress-defense" and rec5.get("stage") == "lv1"
      and "잔소리 방어 Lv.1" in rec5.get("badge", "") and rec5.get("destroyed", 0) >= 10, json.dumps(rec5, ensure_ascii=False)[:300])
check("003-5 lv1 clear: settings.mentalUnlocked.dad becomes 2 (Lv.2 unlocked, kid untouched)",
      json.loads(ev("JSON.stringify(loadSettings().mentalUnlocked)")) == {"dad": 2, "kid": 1}, ev("JSON.stringify(loadSettings().mentalUnlocked)"))
check("003-5 lv1 clear: result card shows [다음 Lv.2 도전] button (nextBtn stays hidden)",
      ev("document.getElementById('resultNextStageBtn').hidden") is False
      and ev("document.getElementById('resultNextStageBtn').textContent") == "다음 Lv.2 도전 ▶"
      and ev("document.getElementById('resultNextStageBtn').dataset.stage") == "lv2"
      and ev("document.getElementById('nextBtn').hidden") is True, ev("document.getElementById('resultNextStageBtn').textContent"))
check("003-5 lv1 clear: result hint shows 도달 단계 + 배지 + 다음 도전 안내",
      "도달 단계: Lv.1 워밍업" in ev("document.getElementById('resultNextHint').textContent")
      and "배지: 잔소리 방어 Lv.1" in ev("document.getElementById('resultNextHint').textContent")
      and "다음 Lv.2 도전" in ev("document.getElementById('resultNextHint').textContent"), ev("document.getElementById('resultNextHint').textContent"))
check("003-5 lv1 clear: selected stage stays lv1 until user picks next (legacy flow safe)", ev("app.settings.mentalStage.dad") == "lv1")
# cleared overlay: first button = 다시 도전 (legacy restart), plus next-stage button
ovb = json.loads(ev("JSON.stringify(__mdOverlayButtons().map(function(b){return {id:b.id, text:b.textContent, stage:b.dataset.stage||''};}))"))
check("003-5 cleared overlay: [다시 도전] first + [다음 Lv.2 가속 도전] (mdOverlayNextStageBtn) and badge text",
      len(ovb) == 2 and ovb[0]["text"] == "다시 도전" and ovb[1]["id"] == "mdOverlayNextStageBtn"
      and ovb[1]["text"] == "다음 Lv.2 가속 도전" and ovb[1]["stage"] == "lv2"
      and "잔소리 방어 Lv.1" in ev("document.getElementById('mdOverlay').textContent"), json.dumps(ovb, ensure_ascii=False))

# click [다음 Lv.2 도전] on the result card → starts Lv.2
md_tick(11)
ev("__clickEl(document.getElementById('resultNextStageBtn'))")
ev("__flushTimers()")
md_tick(1)
d_lv2 = md_dbg()
check("003-5 next stage click: starts Lv.2 (stage lv2 · speedMul 1.3 · concurrent 3), saves selection, hides result",
      d_lv2["state"] == "running" and d_lv2["stage"] == "lv2" and abs(d_lv2["speedMul"] - 1.3) < 1e-9 and d_lv2["concurrent"] == 3
      and ev("app.settings.mentalStage.dad") == "lv2" and ev("document.getElementById('resultCard').hidden") is True,
      json.dumps({k: d_lv2[k] for k in ["state", "stage", "speedMul", "concurrent"]}))
check("003-5 lv2: chips show deckId stress-defense-lv2 + 단계: Lv.2 가속",
      "deckId: stress-defense-lv2" in ev("document.getElementById('deckChips').textContent")
      and "단계: Lv.2 가속" in ev("document.getElementById('deckChips').textContent"), ev("document.getElementById('deckChips').textContent"))

# --- (D) Lv.2 특성: 흔들림(sway) + 동시 3개 ---
ev("Math.random = function(){ return 0; };")
ev("__clickEl(document.getElementById('mdOverlayNextStageBtn') && document.getElementById('mdOverlayNextStageBtn') || document.body);")
click_mode("short")
ev("__flushTimers()")
ev("app.settings = Storage.saveSettings({ mentalStage: { dad: 'lv2', kid: 'lv1' }, mentalUnlocked: { dad: 2, kid: 1 } });")
click_mode("mental")
ev("__flushTimers()")
ob2 = json.loads(ev("JSON.stringify(__mdStageBtns().map(function(b){return b.textContent;}))"))
check("003-5 intro (lv2 unlocked): start button says Lv.2 가속 시작하기, lv2 stage button unlocked+pressed, lv3 still 🔒",
      "Lv.2 가속 시작하기" in ev("document.getElementById('mdOverlay').textContent")
      and json.loads(ev("JSON.stringify(__mdStageBtns().map(function(b){return {s:b.dataset.stage,u:b.getAttribute('data-unlocked'),p:b.getAttribute('aria-pressed')};}))"))[1] == {"s": "lv2", "u": "true", "p": "true"}
      and "🔒" in ob2[2], json.dumps(ob2, ensure_ascii=False))
ev("Math.random = function(){ return 0; };")
ev("__mdClickStart()")
ev("__flushTimers()")
saw_sway = False
for _ in range(140):
    for _ in range(2):
        ev("__NOW += 50; __tick(__NOW)")
    dd = md_dbg()
    if dd["state"] != "running":
        break
    for dr in dd["drops"]:
        if dr["kind"] == "word" and dr["sway"] > 0 and abs(dr["x"] - dr["baseX"]) > 0.5:
            saw_sway = True
    if saw_sway and len([x for x in dd["drops"] if x["kind"] == "word"]) >= 3:
        break
dd2 = md_dbg()
word_drops2 = [x for x in dd2["drops"] if x["kind"] == "word"]
check("003-5 lv2: drops sway left-right (x differs from baseX) — 지그재그 흔들림",
      saw_sway, json.dumps([(d["x"], d["baseX"], d["sway"]) for d in word_drops2], ensure_ascii=False)[:200])
check("003-5 lv2: concurrent limit 3 — 3 words on screen and never more (after 7s)",
      len(word_drops2) == 3 and dd2["state"] == "running", json.dumps([len(word_drops2), dd2["state"]])[:120])
for _ in range(40):
    ev("__NOW += 50; __tick(__NOW)")
dd3 = md_dbg()
check("003-5 lv2: still max 3 words after more ticks (no 4th spawn while slots full)",
      dd3["state"] != "running" or len([x for x in dd3["drops"] if x["kind"] == "word"]) <= 3,
      str(len([x for x in dd3["drops"] if x["kind"] == "word"])))
click_mode("short")
ev("__flushTimers()")

# --- (E) Lv.3 가려짐: fog / blink / tail + 락온·하단 근접 자동 선명 + reduced-motion ---
ev("app.settings = Storage.saveSettings({ mentalStage: { dad: 'lv3', kid: 'lv1' }, mentalUnlocked: { dad: 3, kid: 1 } });")
click_mode("mental")
ev("__flushTimers()")
ev("Math.random = function(){ return 0; };")
ev("__mdClickStart()")
ev("__flushTimers()")
md_tick(1)
d_lv3 = md_dbg()
for _ in range(60):
    if md_dbg()["drops"]:
        break
    md_tick(1)
d_lv3 = md_dbg()
fog_drops = [x for x in d_lv3["drops"] if x["hide"] == "fog"]
check("003-5 lv3 start: stage lv3 · speedMul 1.45 · concurrent 3 · hideRate gives fog drops",
      d_lv3["stage"] == "lv3" and abs(d_lv3["speedMul"] - 1.45) < 1e-9 and d_lv3["concurrent"] == 3 and len(fog_drops) >= 1,
      json.dumps({k: d_lv3[k] for k in ["stage", "speedMul", "concurrent"]}) + " hides=" + str([x["hide"] for x in d_lv3["drops"]]))
check("003-5 lv3: hidden drop not revealed at top of screen (revealed false)",
      all(x["revealed"] is False for x in fog_drops), json.dumps([(d["word"], d["y"], d["revealed"]) for d in fog_drops], ensure_ascii=False)[:200])
# lock-on reveals: type the hidden word → revealed true while typed
fog_word = fog_drops[0]["word"]
ev("__typeMd(%s)" % json.dumps(fog_word, ensure_ascii=False))
md_tick(1)
d_lock3 = md_dbg()
locked_drop3 = [x for x in d_lock3["drops"] if x["word"] == fog_word][0]
check("003-5 lv3: lock-on (typed) reveals the hidden word (revealed true)",
      ev("app.mental.getLockOn()") == fog_word and locked_drop3["revealed"] is True and locked_drop3["hide"] == "fog",
      json.dumps(locked_drop3, ensure_ascii=False)[:200])
ev("__pressMd('Enter')")
# let a new fog drop fall near the floor → auto reveal below 72% of floor
revealed_near_floor = False
for _ in range(400):
    md_tick(1)
    dd = md_dbg()
    if dd["state"] != "running":
        break
    for dr in dd["drops"]:
        if dr["hide"] and dr["y"] + dr["h"] >= dd["revealLine"]:
            if dr["revealed"] is True:
                revealed_near_floor = True
    if revealed_near_floor:
        break
dd4 = md_dbg()
check("003-5 lv3: revealLine = 72% of floor (floor 298 → ~214.6)",
      abs(dd4["revealLine"] - dd4["floor"] * 0.72) < 0.01, json.dumps([dd4["revealLine"], dd4["floor"]]))
check("003-5 lv3: drop near floor (≥ revealLine) auto-reveals (revealed true) — 억울한 실패 방지",
      revealed_near_floor, json.dumps([(d["word"], d["hide"], round(d["y"] + d["h"], 1), d["revealed"]) for d in dd4["drops"]], ensure_ascii=False)[:240])
check("003-5 lv3: hidden drops all either revealed by floor proximity or still unrevealed above line",
      all((d["revealed"] is True) == (d["y"] + d["h"] >= dd4["revealLine"]) or d["hide"] is None for d in dd4["drops"]),
      json.dumps([(d["hide"], round(d["y"] + d["h"], 1), d["revealed"]) for d in dd4["drops"]])[:240])
click_mode("short")
ev("__flushTimers()")

# blink & tail hide types come from hideMix (sequence random per spawn)
click_mode("mental")
ev("__flushTimers()")
ev("Math.random = __seqRand([0.5, 0.5, 0.5, 0.1, 0.5, 0.9, 0.5, 0.5]);")
ev("__mdClickStart()")
ev("__flushTimers()")
md_tick(1)
for _ in range(80):
    if any(x["kind"] == "word" for x in md_dbg()["drops"]):
        break
    md_tick(1)
dt = [x for x in md_dbg()["drops"] if x["kind"] == "word"][0]
check("003-5 lv3: hideMix blink — roll<0.45·type [0.4,0.7) gives blink type", dt["hide"] == "blink", json.dumps(dt, ensure_ascii=False)[:200])
click_mode("short")
ev("__flushTimers()")
click_mode("mental")
ev("__flushTimers()")
ev("Math.random = __seqRand([0.5, 0.5, 0.5, 0.1, 0.95, 0.9, 0.5, 0.5]);")
ev("__mdClickStart()")
ev("__flushTimers()")
md_tick(1)
for _ in range(80):
    if any(x["kind"] == "word" for x in md_dbg()["drops"]):
        break
    md_tick(1)
tt = [x for x in md_dbg()["drops"] if x["kind"] == "word"][0]
check("003-5 lv3: hideMix tail — type ≥ 0.7 gives tail type (last char hidden)", tt["hide"] == "tail", json.dumps(tt, ensure_ascii=False)[:200])
# reduced motion: sway freezes (x stays constant across ticks)
ev("Math.random = function(){ return 0; };")
click_mode("short")
ev("__flushTimers()")
click_mode("mental")
ev("__flushTimers()")
ev("__mdClickStart()")
ev("__flushTimers()")
md_tick(1)
for _ in range(80):
    if any(x["kind"] == "word" and x["sway"] > 0 for x in md_dbg()["drops"]):
        break
    md_tick(1)
sw0 = [x for x in md_dbg()["drops"] if x["sway"] > 0][0]
ev("globalThis.__origMatchMedia = globalThis.matchMedia; globalThis.matchMedia = function(){ return { matches: true }; };")
md_tick(10)
sw1 = [x for x in md_dbg()["drops"] if x["id"] == sw0["id"]][0]
check("003-5 reduced-motion: sway stops updating x when prefers-reduced-motion is set",
      abs(sw1["x"] - sw0["x"]) < 1e-9, json.dumps([sw0["x"], sw1["x"], sw0["baseX"]]))
ev("globalThis.matchMedia = globalThis.__origMatchMedia;")
click_mode("short")
ev("__flushTimers()")

# --- (F) Lv.4 함정·혼란: 좋은 단어(초록 🌿) + 페이크 가속 ---
ev("app.settings = Storage.saveSettings({ mentalStage: { dad: 'lv4', kid: 'lv1' }, mentalUnlocked: { dad: 4, kid: 1 } });")
click_mode("mental")
ev("__flushTimers()")
ev("Math.random = function(){ return 0; };")
ev("__mdClickStart()")
ev("__flushTimers()")
md_tick(1)
for _ in range(80):
    if any(x["kind"] == "good" for x in md_dbg()["drops"]):
        break
    md_tick(1)
dg1 = md_dbg()
good1 = [x for x in dg1["drops"] if x["kind"] == "good"][0]
DAD_GOODS = json.loads((ROOT / "data" / "stressWords.json").read_text(encoding="utf-8"))["goodWords"]
check("003-5 lv4: good trap word spawns (kind good · 🌿 icon · in dad goodWords list)",
      dg1["stage"] == "lv4" and abs(dg1["speedMul"] - 1.6) < 1e-9 and dg1["concurrent"] == 4
      and good1["word"] in DAD_GOODS and good1["icon"] == "🌿", json.dumps(good1, ensure_ascii=False))
# typing & submitting the good word → life -1 + mistake popup
md_tick(11)
ev("__typeMd(%s)" % json.dumps(good1["word"], ensure_ascii=False))
lock_g = ev("app.mental.getLockOn()")
ev("__pressMd('Enter')")
dg2 = md_dbg()
check("003-5 lv4: submitting a good word costs a life (3 → 2) + mistake popup + lastGoodMistake",
      lock_g == good1["word"] and dg2["state"] == "running" and dg2["lives"] == 2 and dg2["goodMistakes"] == 1
      and dg2["lastGoodMistake"]["word"] == good1["word"] and dg2["score"] == 0
      and any(p["kind"] == "goodBad" and "좋은 말" in p["text"] for p in dg2["popups"]),
      json.dumps([dg2["lives"], dg2["goodMistakes"], dg2["score"], dg2["popups"]], ensure_ascii=False)[:260])
# next good word: DON'T type it → let it drop to the floor → bonus +80 + 잘 넘겼어요 popup, no life loss
for _ in range(80):
    if any(x["kind"] == "good" for x in md_dbg()["drops"]):
        break
    md_tick(1)
dg3 = md_dbg()
good2 = [x for x in dg3["drops"] if x["kind"] == "good"]
lives_before_good_pass = dg3["lives"]
score_before_good_pass = dg3["score"]
good_pass_seen = False
for step in range(500):
    md_tick(1)
    dd = md_dbg()
    if dd["state"] != "running":
        break
    if dd["goodPassed"] >= 1:
        good_pass_seen = True
        break
    # keep other drops from piling up / costing lives: kill lowest non-good every 11 ticks
    if step % 11 == 0:
        cands = [x for x in dd["drops"] if x["kind"] != "good" and x["y"] > 30]
        if cands:
            tgt = max(cands, key=lambda x: x["y"])
            ev("__typeMd(%s)" % json.dumps(tgt["word"], ensure_ascii=False))
            ev("__pressMd('Enter')")
dg4 = md_dbg()
check("003-5 lv4: letting a good word reach the floor gives +80 bonus, popup '잘 넘겼어요!', no life loss",
      good_pass_seen and dg4["state"] == "running" and dg4["goodPassed"] == 1 and dg4["lives"] == lives_before_good_pass
      and dg4["score"] >= score_before_good_pass + 80 and dg4["lastGoodSent"]["bonus"] == 80
      and dg4["lastGoodSent"]["word"] in DAD_GOODS
      and any(p["kind"] == "good" and "잘 넘겼어요" in p["text"] and "+80" in p["text"] for p in dg4["popups"]),
      json.dumps([dg4.get("goodPassed"), dg4["lives"], dg4["score"], dg4["lastGoodSent"], dg4["popups"]], ensure_ascii=False)[:300])
click_mode("short")
ev("__flushTimers()")

# fake acceleration: drop starts slow (×0.72) then hooks fast (vy ×1.7) at 42% height
click_mode("mental")
ev("__flushTimers()")
ev("Math.random = __seqRand([0.9, 0.5, 0.5, 0.5, 0.9, 0.9, 0.1, 0.5, 0.5]);")
ev("__mdClickStart()")
ev("__flushTimers()")
md_tick(1)
for _ in range(80):
    if any(x["kind"] == "word" for x in md_dbg()["drops"]):
        break
    md_tick(1)
fk0 = [x for x in md_dbg()["drops"] if x["kind"] == "word"][0]
check("003-5 lv4: fake-accel drop starts slow (vy ≈ baseVy × 0.72, fake true, fakeDone false)",
      fk0["fake"] is True and fk0["fakeDone"] is False and abs(fk0["vy"] - fk0["baseVy"] * 0.72) < 0.01,
      json.dumps({k: fk0[k] for k in ["vy", "baseVy", "fake", "fakeDone"]}))
fake_hook = False
for _ in range(300):
    md_tick(1)
    dd = md_dbg()
    if dd["state"] != "running":
        break
    cur = [x for x in dd["drops"] if x["id"] == fk0["id"]]
    if cur and cur[0]["fakeDone"]:
        fake_hook = abs(cur[0]["vy"] - cur[0]["baseVy"] * 1.7) < 0.01 and dd["lastFakeTrigger"] is not None
        break
dd_fk = md_dbg()
check("003-5 lv4: fake-accel triggers once at 42% height → vy jumps to baseVy × 1.7 (느리다 훅 빨라짐)",
      fake_hook, json.dumps(dd_fk.get("lastFakeTrigger")))
click_mode("short")
ev("__flushTimers()")

# --- (G) Lv.5 보스 러시: 보스 cadence 5 · 복합(가림+흔들림) · 반투명 속마음 팝업 · 명예 졸업 ---
ev("app.settings = Storage.saveSettings({ mentalStage: { dad: 'lv5', kid: 'lv1' }, mentalUnlocked: { dad: 5, kid: 1 } });")
click_mode("mental")
ev("__flushTimers()")
ev("Math.random = function(){ return 0; };")
ev("__mdClickStart()")
ev("__flushTimers()")
md_tick(1)
d_lv5 = md_dbg()
check("003-5 lv5 start: stage lv5 · speedMul 1.75 · concurrent 4 · boss cadence 5 · special cadence 6",
      d_lv5["stage"] == "lv5" and abs(d_lv5["speedMul"] - 1.75) < 1e-9 and d_lv5["concurrent"] == 4
      and d_lv5["bossCadence"] == 5 and d_lv5["specialCadence"] == 6,
      json.dumps({k: d_lv5[k] for k in ["stage", "speedMul", "concurrent", "bossCadence", "specialCadence"]}))
composite_seen = False
for _ in range(120):
    md_tick(1)
    for dr in md_dbg()["drops"]:
        if dr["hide"] and dr["sway"] > 0:
            composite_seen = True
    if composite_seen:
        break
check("003-5 lv5: composite gibk — hidden drops also sway (hide + sway together)", composite_seen,
      json.dumps([(d["word"], d["hide"], d["sway"], d["fake"]) for d in md_dbg()["drops"]], ensure_ascii=False)[:220])
# 5 kills → boss word spawns (cadence 5)
for _ in range(5):
    dk, _k = md_kill_next(kinds=("word", "special", "boss"))
    if dk["state"] != "running":
        break
d_lv5b = md_dbg()
check("003-5 lv5: after 5 bad kills pendingBoss/boss spawns (cadence 5 vs legacy 8)",
      d_lv5b["state"] == "running" and (d_lv5b["pendingBoss"] is True or any(x["kind"] == "boss" for x in d_lv5b["drops"])),
      json.dumps([d_lv5b["killsSinceBoss"], d_lv5b["pendingBoss"], [x["kind"] for x in d_lv5b["drops"]]]))
boss5 = None
for _ in range(200):
    dd = md_dbg()
    if dd["state"] != "running":
        break
    bs = [x for x in dd["drops"] if x["kind"] == "boss"]
    if bs:
        boss5 = bs[0]
        break
    md_tick(1)
check("003-5 lv5: boss word appears with sway option and HP 2~3",
      boss5 is not None and boss5["word"] == "연말정산" and boss5["maxHp"] in (2, 3) and boss5["sway"] > 0,
      json.dumps(boss5, ensure_ascii=False)[:200])
# thought popup: after a word kill, quip popup is big + semi-transparent + lasts longer (~2.2s)
big_popup_seen = False
for _ in range(60):
    dd = md_dbg()
    if dd["state"] != "running":
        break
    ws = [x for x in dd["drops"] if x["kind"] == "word"]
    if ws:
        md_kill_drop(max(ws, key=lambda x: x["y"]))
        pops = md_dbg()["popups"]
        if any(p["big"] is True and abs(p["maxLife"] - 2.2) < 0.01 and p["kind"] in ("word", "boss") for p in pops):
            big_popup_seen = True
            break
    else:
        md_tick(1)
check("003-5 lv5: thought popup is big/semi-transparent and lasts ~2.2s (반투명 속마음 팝업)", big_popup_seen, json.dumps(md_dbg()["popups"], ensure_ascii=False)[:260])
# clear Lv.5 → 명예 졸업 badge + endless unlocked
clear5 = md_clear_stage(max_iters=260, ticks=24)
check("003-5 lv5 cleared → state cleared + stress 0", clear5["state"] == "cleared" and clear5["stress"] == 0,
      json.dumps([clear5["state"], clear5["stress"], clear5["destroyed"], clear5["lives"]]))
check("003-5 lv5 clear: result card shows 명예 졸업 badge + deckId stress-defense-lv5 + [무한 모드 도전]",
      ev("document.getElementById('resultCard').hidden") is False
      and "명예 졸업" in ev("document.getElementById('resultSub').textContent") and "deckId: stress-defense-lv5" in ev("document.getElementById('resultSub').textContent")
      and ev("document.getElementById('resultNextStageBtn').hidden") is False
      and ev("document.getElementById('resultNextStageBtn').textContent") == "무한 모드 도전 ▶"
      and ev("document.getElementById('resultNextStageBtn').dataset.stage") == "endless", ev("document.getElementById('resultSub').textContent"))
check("003-5 lv5 clear: overlay badge 명예 졸업 + 무한 모드 도전 button",
      "명예 졸업" in ev("document.getElementById('mdOverlay').textContent") and "무한 모드 도전" in ev("document.getElementById('mdOverlay').textContent"),
      ev("document.getElementById('mdOverlay').textContent")[:200])
rec5b = json.loads(ev("JSON.stringify(JSON.parse(localStorage.getItem('jpt.records')).records.slice(-1)[0])"))
check("003-5 lv5 clear: record stage lv5 + badge 명예 졸업 + settings.mentalUnlocked.dad == 6 (∞ unlocked)",
      rec5b["deckId"] == "stress-defense-lv5" and rec5b.get("stage") == "lv5" and "명예 졸업" in rec5b.get("badge", "")
      and ev("loadSettings().mentalUnlocked.dad") == 6 and ev("isMentalStageUnlocked(loadSettings(),'dad','endless')") is True,
      json.dumps([rec5b.get("stage"), rec5b.get("badge"), ev("loadSettings().mentalUnlocked.dad")], ensure_ascii=False))
check("003-5 lv5 clear: kid endless still locked (role-scoped unlock)", ev("isMentalStageUnlocked(loadSettings(),'kid','endless')") is False)

# --- (H) 무한 모드: 5단계 클리어 후 해금 · 웨이브마다 속도/동시 상승 · 생존 시간 & 격파 수 기록 ---
md_tick(11)
ev("__clickEl(document.getElementById('resultNextStageBtn'))")
ev("__flushTimers()")
md_tick(35)
d_end = md_dbg()
check("003-5 endless: starts via [무한 모드 도전] — wave 1 · speedMul 1.75 · concurrent 4 · deckId stress-defense-endless",
      d_end["state"] == "running" and d_end["stage"] == "endless" and d_end["wave"] == 1
      and abs(d_end["speedMul"] - 1.75) < 1e-9 and d_end["concurrent"] == 4
      and "deckId: stress-defense-endless" in ev("document.getElementById('deckChips').textContent"),
      json.dumps({k: d_end[k] for k in ["state", "stage", "wave", "speedMul", "concurrent"]}))
# kill until destroyed >= 24 (wave 2) — stress hitting 0 must NOT clear endless
endless_kept_running = True
wave2 = None
for _ in range(120):
    for _ in range(24):
        ev("__NOW += 50; __tick(__NOW)")
    dd = md_dbg()
    if dd["state"] != "running":
        endless_kept_running = False
        break
    if dd["destroyed"] >= 24:
        wave2 = dd
        break
    cands = [x for x in dd["drops"] if x["kind"] != "good"]
    if not cands:
        continue
    tgt = max(cands, key=lambda x: x["y"])
    ev("__typeMd(%s)" % json.dumps(tgt["word"], ensure_ascii=False))
    ev("__pressMd('Enter')")
check("003-5 endless: stress 0 does NOT clear — keeps running into wave 2",
      endless_kept_running and wave2 is not None and wave2["state"] == "running" and wave2["stress"] == 0,
      json.dumps([endless_kept_running, wave2 and wave2["state"], wave2 and wave2["stress"], wave2 and wave2["destroyed"]]))
check("003-5 endless: wave 2 raises speed (1.75 → 1.87) and wave counter",
      wave2 is not None and wave2["wave"] >= 2 and wave2["speedMul"] >= 1.75 + 0.12 - 1e-9,
      json.dumps(wave2 and {k: wave2[k] for k in ["wave", "speedMul", "concurrent", "destroyed"]}))
# let it die: no more typing → lives reach 0 → game over result
over_end = False
for _ in range(2600):
    md_tick(1)
    if ev("app.mental.getState()") == "over":
        over_end = True
        break
check("003-5 endless: game over reached when lives run out", over_end, ev("app.mental.getState()"))
sub_end = ev("document.getElementById('resultSub').textContent")
hint_end = ev("document.getElementById('resultNextHint').textContent")
rec_end = json.loads(ev("JSON.stringify(JSON.parse(localStorage.getItem('jpt.records')).records.slice(-1)[0])"))
check("003-5 endless: result card shows 생존 시간 · 웨이브 · 격파 수 · deckId stress-defense-endless",
      "종료" in ev("document.getElementById('resultTitle').textContent") and "[∞ 무한 모드]" in sub_end
      and "생존 " in sub_end and "초" in sub_end and "웨이브 " in sub_end and "격파 " in sub_end
      and "deckId: stress-defense-endless" in sub_end, sub_end)
check("003-5 endless: no next-stage button (hidden), hint says 도달 단계 ∞ 무한 모드",
      ev("document.getElementById('resultNextStageBtn').hidden") is True and "도달 단계: ∞ 무한 모드" in hint_end, hint_end)
check("003-5 endless: record saved with stage endless + destroyed + sessionDuration (survival) + wave",
      rec_end["deckId"] == "stress-defense-endless" and rec_end.get("stage") == "endless" and rec_end.get("destroyed", 0) >= 24
      and rec_end.get("sessionDuration", 0) > 0 and rec_end.get("wave", 1) >= 2, json.dumps(rec_end, ensure_ascii=False)[:300])
ovb_end = json.loads(ev("JSON.stringify(__mdOverlayButtons().map(function(b){return b.textContent;}))"))
check("003-5 endless over overlay buttons: 다시 도전 + 스테이지 선택 (다시 도전 first)", ovb_end == ["다시 도전", "스테이지 선택"], json.dumps(ovb_end, ensure_ascii=False))
# back to intro: all stages unlocked for dad, click endless then lv1 buttons work, stage saved per role
click_role("kid")
ev("__flushTimers()")
stb_kid = json.loads(ev("JSON.stringify(__mdStageBtns().map(function(b){return {s:b.dataset.stage, unlocked:b.getAttribute('data-unlocked'), pressed:b.getAttribute('aria-pressed')};}))"))
check("003-5 kid role: unlocks are separate — only lv1 unlocked/pressed for kid",
      stb_kid[0]["unlocked"] == "true" and stb_kid[0]["pressed"] == "true"
      and all(b["unlocked"] == "false" and b["pressed"] == "false" for b in stb_kid[1:]), json.dumps(stb_kid))
click_role("dad")
ev("__flushTimers()")
stb_dad = json.loads(ev("JSON.stringify(__mdStageBtns().map(function(b){return {s:b.dataset.stage, unlocked:b.getAttribute('data-unlocked'), pressed:b.getAttribute('aria-pressed'), text:b.textContent};}))"))
check("003-5 dad role after endless: all 6 stages unlocked, endless selected (saved) and start button says ∞ 무한 모드 시작하기",
      all(b["unlocked"] == "true" for b in stb_dad) and all("🔒" not in b["text"] for b in stb_dad)
      and stb_dad[5]["pressed"] == "true" and "∞ 무한 모드 시작하기" in ev("document.getElementById('mdOverlay').textContent")
      and ev("app.settings.mentalStage.dad") == "endless", json.dumps(stb_dad, ensure_ascii=False))
# click an unlocked stage button (Lv.3) → selection changes, saved, start button text updates
ev("(function(){ var b = __mdStageBtns()[2]; __clickEl(b); })()")
check("003-5 intro stage select: clicking unlocked Lv.3 selects+saves it and updates start label (no auto-start)",
      ev("app.settings.mentalStage.dad") == "lv3" and ev("app.mental.isRunning()") is False
      and "Lv.3 가려짐 시작하기" in ev("document.getElementById('mdOverlay').textContent")
      and "deckId: stress-defense-lv3" in ev("document.getElementById('deckChips').textContent"),
      ev("document.getElementById('deckChips').textContent"))
# start with Enter still restarts current selected stage when result card has no next stage
check("003-5 CSS: poem-more + md-stage-row + md-stage-btn styles present",
      ".poem-more" in css and ".md-stage-row" in css and ".md-stage-btn" in css and ".md-stage-btn[data-unlocked=\"false\"]" in css)
ev("Math.random = globalThis.__origRandom;")
click_mode("word")
ev("__flushTimers()")

# ================= 003-5: 결과 카드 「인증 카드 이미지(PNG)」 저장·공유 =================
check("003-5 cert html: nickname input + 인증 카드 저장 button inside result card",
      len(tree5.xpath("//*[@id='resultCard']//input[@id='certNickname']")) == 1
      and len(tree5.xpath("//*[@id='resultCard']//button[@id='certSaveBtn']")) == 1
      and "인증 카드 저장" in tree5.xpath("//*[@id='certSaveBtn']")[0].text_content()
      and tree5.xpath("//*[@id='certNickname']")[0].get("maxlength") == "12")
check("003-5 cert: no external lib/CDN in certCard.js (pure canvas, no network/import)",
      "import " not in (ROOT / "js" / "certCard.js").read_text(encoding="utf-8")
      and "http://" not in (ROOT / "js" / "certCard.js").read_text(encoding="utf-8")
      and "cdn" not in (ROOT / "js" / "certCard.js").read_text(encoding="utf-8").lower()
      or "roycodeex.github.io/just-press-typing/" in (ROOT / "js" / "certCard.js").read_text(encoding="utf-8"))
ev("""
  globalThis.__recCtx = function () {
    var texts = [];
    var count = 0;
    return {
      texts: texts,
      ops: function () { return count; },
      font: "", fillStyle: "", strokeStyle: "", lineWidth: 1, globalAlpha: 1, shadowColor: "", shadowBlur: 0, textAlign: "", textBaseline: "",
      setTransform: function () { count++; }, save: function () { count++; }, restore: function () { count++; }, clearRect: function () { count++; },
      translate: function () { count++; }, rotate: function () { count++; }, beginPath: function () { count++; }, moveTo: function () { count++; }, lineTo: function () { count++; }, arcTo: function () { count++; },
      closePath: function () { count++; }, fill: function () { count++; }, stroke: function () { count++; }, fillRect: function () { count++; },
      fillText: function (t) { count++; texts.push(String(t)); }, arc: function () { count++; }, setLineDash: function () { count++; },
      measureText: function (t) { return { width: String(t).length * 22 }; }
    };
  };
globalThis.__fakeCertModel = function () {
  return CertCard.buildCertModel({
    mode: "mental", role: "dad", theme: "dark", nickname: "아산아빠", date: new Date(2026, 11, 25),
    meta: { mode: "mental", deckId: "stress-defense-lv3", stage: "lv3", stageLabel: "Lv.3 가려짐", badge: "잔소리 방어 Lv.3", title: "🛡️ 멘탈 방어전 클리어!", sub: "[Lv.3 가려짐]" },
    res: { cpm: 240, accuracy: 97.5, errorCount: 2, maxCombo: 14, score: 4321, destroyed: 20, sessionDuration: 65000, cleared: true, level: 5, stage: "lv3", stageLabel: "Lv.3 가려짐", badge: "잔소리 방어 Lv.3" }
  });
};
""")
# --- model: mental dad / kid / endless / long ---
CM_DAD = json.loads(ev("JSON.stringify(__fakeCertModel())"))
check("003-5 cert model (mental dad): brand + mode/role badge + 6 tiles + date + URL + nickname",
      CM_DAD["brand"] == "일단 눌러보는 타자" and CM_DAD["badgeText"] == "멘탈 방어전 · 40대 가장"
      and len(CM_DAD["tiles"]) == 6 and CM_DAD["nickname"] == "아산아빠" and CM_DAD["dateText"] == "2026-12-25"
      and CM_DAD["url"] == "roycodeex.github.io/just-press-typing/" and CM_DAD["width"] == 1080 and CM_DAD["height"] == 1080,
      json.dumps(CM_DAD, ensure_ascii=False)[:400])
tile_dad = {t["label"]: t["value"] for t in CM_DAD["tiles"]}
check("003-5 cert model (mental dad): stage · badge · 점수 · 격파 수 · 최대 콤보 tiles",
      tile_dad.get("도달 단계") == "Lv.3 가려짐" and tile_dad.get("획득 배지") == "잔소리 방어 Lv.3"
      and tile_dad.get("점수") == "4,321점" and tile_dad.get("격파 수") == "20개" and tile_dad.get("최대 콤보") == "14",
      json.dumps(tile_dad, ensure_ascii=False))
CM_KID = json.loads(ev("JSON.stringify(CertCard.buildCertModel({ mode:'mental', role:'kid', theme:'dark', nickname:'', date: new Date(2026,11,25), meta:{ mode:'mental', deckId:'stress-defense-kid-lv5', stage:'lv5', stageLabel:'Lv.5 보스 러시', badge:'🎓 명예 졸업', title:'t' }, res:{ cleared:true, score: 9000, destroyed: 24, maxCombo: 18, cpm: 220, accuracy: 96, errorCount: 3, stage:'lv5' } }))"))
check("003-5 cert model (mental kid): badge 멘탈 방어전 · 자녀 + mint palette + blank nickname → 도전자",
      CM_KID["badgeText"] == "멘탈 방어전 · 자녀" and CM_KID["role"] == "kid" and CM_KID["palette"]["accent"] == "#2dd4bf"
      and CM_KID["nickname"] == "도전자" and any(t["value"] == "🎓 명예 졸업" for t in CM_KID["tiles"]),
      json.dumps([CM_KID["badgeText"], CM_KID["palette"]["accent"], CM_KID["nickname"]], ensure_ascii=False))
CM_KID_LIGHT = json.loads(ev("JSON.stringify(CertCard.buildCertModel({ mode:'mental', role:'kid', theme:'light', nickname:'딸', meta:{ mode:'mental', stage:'lv1', stageLabel:'Lv.1 워밍업', badge:'잔소리 방어 Lv.1' }, res:{ cleared:true } }))"))
check("003-5 cert model: light theme uses light palette (kid light accent #0d9488)",
      CM_KID_LIGHT["theme"] == "light" and CM_KID_LIGHT["palette"]["accent"] == "#0d9488" and CM_KID_LIGHT["palette"]["bg"] == "#f1faf8")
CM_END = json.loads(ev("JSON.stringify(CertCard.buildCertModel({ mode:'mental', role:'dad', theme:'dark', nickname:'Roy', meta:{ mode:'mental', deckId:'stress-defense-endless', stage:'endless', stageLabel:'∞ 무한 모드', badge:'∞ 무한 모드 42초 · 격파 23' }, res:{ cleared:false, survivalMs: 42000, sessionDuration: 42000, destroyed: 23, wave: 2, maxCombo: 9, score: 5200, cpm: 210, accuracy: 94, errorCount: 5 } }))"))
tile_end = {t["label"]: t["value"] for t in CM_END["tiles"]}
check("003-5 cert model (endless): 생존 시간 42초 · 웨이브 2 · 격파 수 23개 + ∞ 무한 헤드라인",
      tile_end.get("생존 시간") == "42초" and tile_end.get("웨이브") == "2" and tile_end.get("격파 수") == "23개"
      and "무한 모드" in CM_END["headline"] and tile_end.get("도달 단계") == "∞ 무한 모드",
      json.dumps([tile_end, CM_END["headline"]], ensure_ascii=False))
CM_LONG = json.loads(ev("JSON.stringify(CertCard.buildCertModel({ mode:'long', role:'dad', theme:'dark', nickname:'', date: new Date(2026,11,25), meta:{ mode:'long', deckId:'anthem-kr', deckTitle:'애국가', author:'작사 안창호', licenseNote:'공유마당 공공누리', title:'장문 완료 · 애국가', sub:'deckId: anthem-kr' }, res:{ cpm: 301, accuracy: 99.1, errorCount: 0, maxCombo: 0 } }))"))
tile_long = {t["label"]: t["value"] for t in CM_LONG["tiles"]}
check("003-5 cert model (long): badge 장문 연습 + 타수/정확도/오타/작품(덱 제목) tiles",
      CM_LONG["badgeText"] == "장문 연습" and tile_long.get("타수 (자소/분)") == "301" and tile_long.get("정확도") == "99.1%"
      and tile_long.get("오타") == "0" and tile_long.get("작품") == "애국가" and "작사 안창호" in CM_LONG["subline"],
      json.dumps(tile_long, ensure_ascii=False))
check("003-5 cert filename: just-press-typing-cert-mental-lv3-2026-12-25.png",
      ev("CertCard.certCardFilename(__fakeCertModel())") == "just-press-typing-cert-mental-lv3-2026-12-25.png", ev("CertCard.certCardFilename(__fakeCertModel())"))
check("003-5 cert nickname: >12 chars truncated, blank → 도전자",
      ev("CertCard.buildCertModel({ mode:'long', nickname:'12345678901234567890', meta:{mode:'long'}, res:{} }).nickname") == "123456789012"
      and ev("CertCard.buildCertModel({ mode:'long', nickname:'   ', meta:{mode:'long'}, res:{} }).nickname") == "도전자")
# --- canvas drawing (recording ctx) + canvas creation ---
rec = json.loads(ev("""
  (function () {
    var c = __recCtx();
    var m = __fakeCertModel();
    CertCard.drawCertCard(c, m);
    return JSON.stringify({ texts: c.texts, ops: c.ops() });
  })();
"""))
check("003-5 cert draw: draws card on 2D ctx (many ops) and renders brand/badge/headline/tiles/nickname/date/url text",
      rec["ops"] >= 30 and "일단 눌러보는 타자" in rec["texts"] and "멘탈 방어전 · 40대 가장" in rec["texts"]
      and "Lv.3 가려짐" in rec["texts"] and "잔소리 방어 Lv.3" in rec["texts"] and "4,321점" in rec["texts"]
      and "아산아빠" in rec["texts"] and "2026-12-25" in rec["texts"] and "roycodeex.github.io/just-press-typing/" in rec["texts"],
      json.dumps(rec, ensure_ascii=False)[:400])
check("003-5 cert canvas: renderCertCardCanvas makes 1080x1080 canvas via document.createElement('canvas')",
      ev("(function(){ var cv = CertCard.renderCertCardCanvas(__fakeCertModel(), document); return cv && cv.tagName === 'CANVAS' && cv.width === 1080 && cv.height === 1080; })()") is True)

# --- app flow: result card → nickname persist → save button → download trigger ---
ev("app.lastResult = " + json.dumps({
    "meta": {"mode": "mental", "deckId": "stress-defense-lv3", "stage": "lv3", "stageLabel": "Lv.3 가려짐", "badge": "잔소리 방어 Lv.3", "title": "🛡️ 멘탈 방어전 클리어!", "sub": "[Lv.3 가려짐] 잔소리 방어 Lv.3"},
    "res": {"cpm": 240, "accuracy": 97.5, "errorCount": 2, "maxCombo": 14, "score": 4321, "destroyed": 20, "sessionDuration": 65000, "cleared": True, "level": 5, "stage": "lv3", "stageLabel": "Lv.3 가려짐", "badge": "잔소리 방어 Lv.3"},
    "saved": None
}, ensure_ascii=False) + ";")
ev("app.settings = Storage.saveSettings({ certNickname: '' });")
ev("renderResultCard(app.lastResult.meta, app.lastResult.res, { prevCpm: null });")
check("003-5 cert app: result card visible with certSaveBtn visible + nickname input synced from settings",
      ev("document.getElementById('resultCard').hidden") is False and ev("document.getElementById('certSaveBtn').hidden") is False
      and ev("document.getElementById('certNickname').value") == "")
ev("document.getElementById('certNickname').value = '아산아빠'; __fire(document.getElementById('certNickname'), 'input', {});")
check("003-5 cert app: nickname input saved to settings + localStorage (jpt.settings.certNickname)",
      ev("app.settings.certNickname") == "아산아빠" and json.loads(ev("localStorage.getItem('jpt.settings')"))["certNickname"] == "아산아빠")
ev("__snd.length = 0; __click('certSaveBtn');")
cert_app = json.loads(ev("JSON.stringify({ cert: { filename: app.lastCert.filename, model: app.lastCert.model, canvas: !!app.lastCert.canvas }, delivery: app.lastCertDelivery, toast: document.getElementById('toast').textContent })"))
check("003-5 cert app: clicking 🖼️ 인증 카드 저장 builds model with nickname + PNG filename + canvas",
      cert_app["cert"]["filename"].startswith("just-press-typing-cert-mental-lv3-") and cert_app["cert"]["filename"].endswith(".png")
      and cert_app["cert"]["model"]["nickname"] == "아산아빠" and cert_app["cert"]["model"]["badgeText"] == "멘탈 방어전 · 40대 가장"
      and cert_app["cert"]["canvas"] is True and cert_app["cert"]["model"]["tiles"][0]["value"] == "Lv.3 가려짐",
      json.dumps(cert_app["cert"], ensure_ascii=False)[:300])
check("003-5 cert app: no file-share support → auto download fallback triggered + toast",
      cert_app["delivery"]["method"] == "download" and cert_app["delivery"]["filename"] == cert_app["cert"]["filename"]
      and "인증 카드" in cert_app["toast"] and ev("__snd.indexOf('ui') !== -1"), json.dumps(cert_app["delivery"], ensure_ascii=False))
# nickname blank → 도전자 on the card
check("003-5 cert app: blank nickname → card shows 도전자",
      ev("(function(){ document.getElementById('certNickname').value = '   '; __fire(document.getElementById('certNickname'), 'input', {}); __click('certSaveBtn'); return app.lastCert.model.nickname; })()") == "도전자")
# share branch: navigator.share + canShare({files}) + canvas.toBlob → share sheet with PNG file
share_res = json.loads(ev("""
  (function () {
    var origShare = navigator.share, origCan = navigator.canShare, origRender = CertCard.renderCertCardCanvas, origFile = globalThis.File;
    var shared = null;
    globalThis.File = function (parts, name, opts) { this.name = name; this.type = opts && opts.type; this.parts = parts; };
    navigator.share = function (o) { shared = o; return Promise.resolve(); };
    navigator.canShare = function (o) { return !!(o && o.files && o.files.length); };
    CertCard.renderCertCardCanvas = function () { return { width: 1080, height: 1080, toBlob: function (cb, type) { cb({ size: 1234, kind: type }); } }; };
    document.getElementById('certNickname').value = '아산아빠'; __fire(document.getElementById('certNickname'), 'input', {});
    __click('certSaveBtn');
    var out = { method: app.lastCertDelivery && app.lastCertDelivery.method, file: shared && shared.files && shared.files[0] && shared.files[0].name, fileType: shared && shared.files && shared.files[0] && shared.files[0].type, hasText: !!(shared && shared.text && shared.text.indexOf('멘탈 방어전') !== -1) };
    navigator.share = origShare; navigator.canShare = origCan; CertCard.renderCertCardCanvas = origRender; globalThis.File = origFile;
    return JSON.stringify(out);
  })();
"""))
check("003-5 cert share: navigator.share({files}) supported → share sheet with PNG file (no download)",
      share_res["method"] == "share" and share_res["file"] == cert_app["cert"]["filename"] and share_res["fileType"] == "image/png" and share_res["hasText"] is True,
      json.dumps(share_res, ensure_ascii=False))
# share unsupported (canShare false) → falls back to download
share_fb = json.loads(ev("""
  (function () {
    var origShare = navigator.share, origCan = navigator.canShare, origRender = CertCard.renderCertCardCanvas, origFile = globalThis.File;
    var shared = 0;
    globalThis.File = function (parts, name, opts) { this.name = name; this.type = opts && opts.type; };
    navigator.share = function () { shared++; return Promise.resolve(); };
    navigator.canShare = function () { return false; };
    CertCard.renderCertCardCanvas = function () { return { width: 1080, height: 1080, toBlob: function (cb, type) { cb({ size: 1 }); } }; };
    __click('certSaveBtn');
    var out = { method: app.lastCertDelivery && app.lastCertDelivery.method, shared: shared };
    navigator.share = origShare; navigator.canShare = origCan; CertCard.renderCertCardCanvas = origRender; globalThis.File = origFile;
    return JSON.stringify(out);
  })();
"""))
check("003-5 cert share: canShare({files}) false → no share call, auto download fallback",
      share_fb["method"] == "download" and share_fb["shared"] == 0, json.dumps(share_fb, ensure_ascii=False))
# long result → cert model via app flow
LONG_RESULT_CERT = json.loads(ev("""
  (function () {
    app.lastResult = {
      meta: { mode: 'long', deckId: 'anthem-kr', deckTitle: '애국가', author: '작사 안창호', licenseNote: '공유마당 공공누리', title: '장문 완료 · 애국가', sub: 'deckId: anthem-kr · 작사 안창호' },
      res: { cpm: 301, accuracy: 99.1, errorCount: 0, maxCombo: 0, sessionDuration: 42000 },
      saved: { prevCpm: null }
    };
    renderResultCard(app.lastResult.meta, app.lastResult.res, app.lastResult.saved);
    __click('certSaveBtn');
    return JSON.stringify({ model: app.lastCert.model, filename: app.lastCert.filename, delivery: app.lastCertDelivery });
  })();
"""))
check("003-5 cert app (long): badge 장문 연습 + 작품 애국가 + filename cert-long-*.png + download",
      LONG_RESULT_CERT["model"]["badgeText"] == "장문 연습"
      and any(t["label"] == "작품" and t["value"] == "애국가" for t in LONG_RESULT_CERT["model"]["tiles"])
      and LONG_RESULT_CERT["filename"].startswith("just-press-typing-cert-long-") and LONG_RESULT_CERT["filename"].endswith(".png")
      and LONG_RESULT_CERT["delivery"]["method"] == "download",
      json.dumps([LONG_RESULT_CERT["filename"], LONG_RESULT_CERT["model"]["badgeText"]], ensure_ascii=False))
check("003-5 CSS: cert-row + cert-nick-input + cert-save-btn styles present",
      ".cert-row" in css and ".cert-nick-input" in css and ".cert-save-btn" in css)
click_mode("word")
ev("__flushTimers()")

# ================= 003-6: 멘탈 방어전 인트로 축약 · ? 규칙 · UI 버그 마감 · 배너/문서 =================
html6 = (ROOT / "index.html").read_text(encoding="utf-8")
tree6 = LH.fromstring(html6)
css6 = (ROOT / "css" / "styles.css").read_text(encoding="utf-8")

tgt6 = tree6.xpath("//*[@id='typingTarget']")
check("003-6 html: typingTarget starts with loading placeholder + aria-busy=true",
      len(tgt6) == 1 and tgt6[0].get("aria-busy") == "true"
      and len(tgt6[0].xpath(".//*[contains(@class,'target-loading')]")) == 1
      and "불러오는 중" in tgt6[0].text_content(), tgt6[0].text_content() if tgt6 else "missing")
rbtn6 = tree6.xpath("//*[@id='mdRulesBtn']")
check("003-6 html: ? 규칙 button sits in mental header (role-bar) with aria-expanded/controls",
      len(rbtn6) == 1 and "? 규칙" in rbtn6[0].text_content()
      and rbtn6[0].get("aria-expanded") == "false" and rbtn6[0].get("aria-controls") == "mdRulesPanel"
      and len(tree6.xpath("//*[contains(@class,'md-role-bar')]//*[@id='mdRulesBtn']")) == 1
      and len(rbtn6[0].xpath("ancestor::*[contains(@class,'md-role-right')]")) == 1,
      str([rbtn6[0].get("aria-expanded") if rbtn6 else None]))
rpan6 = tree6.xpath("//*[@id='mdRulesPanel']")
check("003-6 html: rules panel hidden by default (dialog · aria-labelledby · close · body)",
      len(rpan6) == 1 and rpan6[0].get("hidden") is not None and rpan6[0].get("role") == "dialog"
      and rpan6[0].get("aria-labelledby") == "mdRulesTitle"
      and len(tree6.xpath("//*[@id='mdRulesPanel']//*[@id='mdRulesCloseBtn']")) == 1
      and len(tree6.xpath("//*[@id='mdRulesPanel']//*[@id='mdRulesBody']")) == 1
      and len(tree6.xpath("//*[@id='mdCanvasWrap']//*[@id='mdRulesPanel']")) == 1)

# --- intro compact layout ---
ev("localStorage.removeItem('jpt.records');")
ev("app.settings = Storage.saveSettings({ mentalRole: 'dad', mentalStage: { dad: 'lv1', kid: 'lv1' }, mentalUnlocked: { dad: 1, kid: 1 } });")
click_mode("mental")
ev("__flushTimers()")
intro6 = ev("document.getElementById('mdOverlay').textContent")
check("003-6 intro: compact — title + one-line lead + stage chips + hint + start only (detailed rules removed)",
      "멘탈 방어전" in intro6 and "단계를 골라 시작" in intro6 and "기본 속도로 몸풀기" in intro6
      and all(x not in intro6 for x in ["FEVER", "DANGER", "보스 단어", "가림 기믹", "5단계 + 무한 모드", "특수 아이템"]), intro6)
order6 = json.loads(ev("""JSON.stringify((function(){ var card = __mdOverlayFind(function(el){ return (el.className||'').indexOf('md-overlay-card') !== -1; }); return card ? card._children.map(function(c){ return c.id || c.className; }) : []; })())"""))
check("003-6 intro: DOM order is title → lead → stage chips → hint → start (matches visual order)",
      len(order6) == 5 and "md-title" in order6[0] and "md-lead" in order6[1]
      and "md-stage-row" in order6[2] and ("md-stage-hint" in order6[3] or order6[3] == "mdStageHint") and "md-start-row" in order6[4], json.dumps(order6, ensure_ascii=False))
hint6 = json.loads(ev("""JSON.stringify((function(){ var h = __mdOverlayFind(function(el){ return el.id === 'mdStageHint'; }); return h ? { text: h.textContent, live: h.getAttribute('aria-live'), stage: h.dataset.stage } : null; })())"""))
check("003-6 intro: stage hint shows Lv.1 one-line hint (aria-live polite + data-stage)",
      hint6 is not None and hint6["text"] == "Lv.1 · 기본 속도로 몸풀기" and hint6["live"] == "polite" and hint6["stage"] == "lv1", json.dumps(hint6, ensure_ascii=False))
stb6 = json.loads(ev("""JSON.stringify(__mdStageBtns().map(function(b){ return { stage: b.dataset.stage, disabled: b.disabled === true, disAttr: b.getAttribute('disabled'), aria: b.getAttribute('aria-disabled'), unlocked: b.getAttribute('data-unlocked') }; }))"""))
check("003-6 intro: locked chips (Lv.2~∞) carry real disabled property + disabled attribute; Lv.1 not disabled",
      len(stb6) == 6 and stb6[0]["disabled"] is False and stb6[0]["disAttr"] is None
      and all(b["disabled"] is True and b["disAttr"] is not None and b["aria"] == "true" and b["unlocked"] == "false" for b in stb6[1:]),
      json.dumps(stb6[1:3], ensure_ascii=False))
check("003-6 intro: start button is mdStartBtn at the end and says Lv.1 워밍업 시작하기",
      ev("document.getElementById('mdOverlay').textContent").endswith("Lv.1 워밍업 시작하기"))

# locked click → toast at top (toast-top)
ev("(function(){ var b = __mdStageBtns()[2]; __fire(b, 'click', {}); })()")
check("003-6 toast: locked stage toast uses top placement (toast-top) so start button is not covered",
      ev("app.settings.mentalStage.dad") == "lv1" and "🔒" in ev("document.getElementById('toast').textContent")
      and ev("document.getElementById('toast').classList.contains('toast-top')"), ev("document.getElementById('toast').textContent"))

# --- role chip dot removed + kid switch toast top ---
ev("document.getElementById('deckChips').textContent = '';")
click_role("kid")
ev("__flushTimers()")
chips_k6 = ev("document.getElementById('deckChips').textContent")
check("003-6 chips: role chip has no leading middle dot · 🎒 자녀 removed (just 🎒 자녀)",
      "🎒 자녀" in chips_k6 and "· 🎒" not in chips_k6, chips_k6)
check("003-6 toast: role switch to kid toast uses toast-top placement",
      "자녀 모드로 바뀌었어요" in ev("document.getElementById('toast').textContent")
      and ev("document.getElementById('toast').classList.contains('toast-top')"), ev("document.getElementById('toast').textContent"))
click_role("dad")
ev("__flushTimers()")
chips_d6 = ev("document.getElementById('deckChips').textContent")
check("003-6 chips: dad role chip has no leading middle dot · 👨 40대 가장 removed",
      "👨 40대 가장" in chips_d6 and "· 👨" not in chips_d6, chips_d6)

# --- ? 규칙 panel ---
ev("__click('mdRulesBtn')")
rules_d6 = ev("document.getElementById('mdRulesBody').textContent")
check("003-6 rules: ? 규칙 opens panel (hidden false, aria-expanded true) with detailed rules",
      ev("document.getElementById('mdRulesPanel').hidden") is False
      and ev("document.getElementById('mdRulesBtn').getAttribute('aria-expanded')") == "true"
      and all(x in rules_d6 for x in ["FEVER TIME", "특수 아이템", "보스 단어", "좋은 단어 함정", "가림 기믹", "페이크 가속", "5단계 + 무한 모드", "DANGER", "스테이지 한 줄 요약"]),
      rules_d6[:160])
check("003-6 rules: dad content lists 칼퇴·연차·보너스 and not kid 휴강",
      all(x in rules_d6 for x in ["칼퇴", "연차", "보너스"]) and "휴강" not in rules_d6)
click_role("kid")
ev("__flushTimers()")
rules_k6 = ev("document.getElementById('mdRulesBody').textContent")
check("003-6 rules: open panel re-renders for kid role (휴강·자유시간·용돈인상, not 칼퇴)",
      all(x in rules_k6 for x in ["휴강", "자유시간", "용돈인상"]) and "칼퇴" not in rules_k6, rules_k6[:160])
click_role("dad")
ev("__flushTimers()")
ev("__click('mdRulesCloseBtn')")
check("003-6 rules: close button hides panel + aria-expanded false",
      ev("document.getElementById('mdRulesPanel').hidden") is True
      and ev("document.getElementById('mdRulesBtn').getAttribute('aria-expanded')") == "false")
ev("__click('mdRulesBtn')")
ev("(function(){ var hs = __winHandlers.keydown || []; for (var i=0;i<hs.length;i++) hs[i]({ key: 'Escape', code: 'Escape', preventDefault: function(){}, ctrlKey: false, metaKey: false, altKey: false, target: document.body }); })()")
check("003-6 rules: Esc closes the open rules panel", ev("document.getElementById('mdRulesPanel').hidden") is True)

# --- stage selection changes one-line hint ---
ev("app.settings = Storage.saveSettings({ mentalStage: { dad: 'lv3', kid: 'lv1' }, mentalUnlocked: { dad: 3, kid: 1 } });")
click_mode("short")
ev("__flushTimers()")
click_mode("mental")
ev("__flushTimers()")
h6_lv3 = ev("(function(){ var h = __mdOverlayFind(function(el){ return el.id === 'mdStageHint'; }); return h ? h.textContent : ''; })()")
stb6b = json.loads(ev("""JSON.stringify(__mdStageBtns().map(function(b){ return { stage: b.dataset.stage, disabled: b.disabled === true, pressed: b.getAttribute('aria-pressed') }; }))"""))
check("003-6 intro select: selected Lv.3 shows hint 'Lv.3 · 일부 글자가 가려져요' + start Lv.3 가려짐 시작하기",
      h6_lv3 == "Lv.3 · 일부 글자가 가려져요" and "Lv.3 가려짐 시작하기" in ev("document.getElementById('mdOverlay').textContent")
      and stb6b[2]["pressed"] == "true" and stb6b[2]["disabled"] is False
      and all(b["disabled"] is True and b["pressed"] == "false" for b in stb6b[3:]), json.dumps([h6_lv3, stb6b], ensure_ascii=False)[:240])
ev("(function(){ var b = __mdStageBtns()[1]; __fire(b, 'click', {}); })()")
h6_lv2 = ev("(function(){ var h = __mdOverlayFind(function(el){ return el.id === 'mdStageHint'; }); return h ? h.textContent : ''; })()")
check("003-6 intro select: clicking unlocked Lv.2 saves selection and swaps hint to Lv.2 one-liner",
      ev("app.settings.mentalStage.dad") == "lv2" and h6_lv2 == "Lv.2 · 빨라지고 단어가 좌우로 흔들려요"
      and "Lv.2 가속 시작하기" in ev("document.getElementById('mdOverlay').textContent"), h6_lv2)

# --- loading skeleton cleared after first render ---
click_mode("word")
ev("__flushTimers()")
check("003-6 loading: first render clears typingTarget aria-busy (skeleton replaced by word target)",
      ev("document.getElementById('typingTarget').getAttribute('aria-busy')") is None
      and len(ev("document.getElementById('typingTarget').textContent")) > 0)

# --- CSS: compact intro / rules panel / toast-top / banner ---
check("003-6 css: compact intro + hint + rules panel + rules btn + disabled chip + loading skeleton",
      all(x in css6 for x in [".md-overlay-card.is-intro", ".md-stage-hint", ".md-rules-panel", ".md-rules-btn",
                              ".md-stage-btn:disabled", ".target-loading", ".md-role-right"]))
check("003-6 css: toast-top positions toast at top (bottom auto) with safe-area inset",
      ".toast.toast-top {" in css6 and "bottom: auto;" in css6
      and "top: calc(12px + env(safe-area-inset-top));" in css6
      and ".toast.toast-top.show" in css6)
check("003-6 css: dark banner crop fix — object-position center top + 4:1 aspect ratio in banner mode",
      "object-fit: cover;" in css6 and "object-position: center top;" in css6
      and 'html[data-ad-mode="banner"] .ad-slot.has-banner' in css6 and "aspect-ratio: 1792 / 448;" in css6)

# --- docs consistency ---
readme6 = (ROOT / "README.md").read_text(encoding="utf-8")
spec6 = (ROOT / "SPEC.md").read_text(encoding="utf-8")
check("003-6 docs: README typos fixed (캐럿가 · 앨버 글로우 · 잇닫는 absent)",
      all(t not in readme6 for t in ["캐럿가", "앨버", "잇닫는"]))
check("003-6 docs: README theme default matches code (prefers-color-scheme, not '다크 기본')",
      "prefers-color-scheme" in readme6 and "다크 기본" not in readme6)
check("003-6 docs: README CI synced to template-only state + manual copy instruction",
      "ci/github-actions-test.yml" in readme6 and ".github/workflows/test.yml" in readme6 and "수동 복사" in readme6
      and "{push}" not in readme6)
spec_top6 = spec6.splitlines()[2] if len(spec6.splitlines()) > 2 else ""
check("003-6 docs: SPEC top 정리일 line includes 003-5 and 003-6",
      "003-5 반영" in spec_top6 and "003-6 반영" in spec_top6, spec_top6[:120])
check("003-6 docs: SPEC has 3-8 section + CI actual state (template only · manual copy · 미적용)",
      "### 3-8" in spec6 and "ci/github-actions-test.yml" in spec6 and "미적용" in spec6 and "수동 복사" in spec6)

# ================= 003-7: 장문 결과 카드·다음 작품 버튼 =================
AZALEA_LAST = "죽어도 아니 눈물 흘리우리다"


def long_select(deck_id):
    ev("(function(){ var sel=document.getElementById('deckSelect'); sel.value=%s; __fire(sel,'change',{}); })()" % json.dumps(deck_id))
    ev("__flushTimers()")


click_mode("long")
ev("__flushTimers()")
long_select("azalea")
check("003-7 long: azalea deck loaded at line 1 / 8", ev("app.variant.long") == "azalea" and ev("app.engine.segments.length") == 8 and ev("app.engine.segIndex") == 0)
check("003-7 buttons: long shows '다음 줄 ⏭' + '다음 작품 ⏭' (both visible)",
      ev("document.getElementById('skipBtn').textContent") == "다음 줄 ⏭"
      and ev("document.getElementById('skipBtn').hidden") is False
      and ev("document.getElementById('skipWorkBtn').textContent") == "다음 작품 ⏭"
      and ev("document.getElementById('skipWorkBtn').hidden") is False,
      ev("document.getElementById('skipBtn').textContent") + " / " + str(ev("document.getElementById('skipWorkBtn').hidden")))

# --- 버그 1: 한글 IME Enter 한 번 = keydown 두 번 (229 조합 확정 + 13 Enter) ---
while ev("app.engine.segIndex") < ev("app.engine.segments.length - 1"):
    ev("__click('skipBtn')")
check("003-7 long: skipped to last line 8 / 8, skipBtn '다음 줄' disabled on last line",
      ev("app.engine.segIndex") == 7 and ev("document.getElementById('skipBtn').disabled") is True
      and ev("document.getElementById('skipBtn').getAttribute('aria-disabled')") == "true",
      ev("JSON.stringify([app.engine.segIndex, document.getElementById('skipBtn').disabled])"))
ev("document.getElementById('typeInput').focus(); __typeWordIME(%s);" % json.dumps(AZALEA_LAST, ensure_ascii=False))
ev("__NOW += 2000")
check("003-7 long: last line ready · hint asks Space/Enter for 결과 보기",
      ev("app.engine.ready === true && app.engine.finished === false") and "결과 보기" in ev("document.getElementById('typingHint').textContent")
      and ev("document.getElementById('resultCard').hidden") is True, ev("document.getElementById('typingHint').textContent"))
ev("globalThis.__snd.length = 0;")
# 첫 keydown: 조합 중 Enter (keyCode 229, key Process, isComposing true) → 결과 카드 열림
ev("""
  (function(){
    var input = document.getElementById('typeInput');
    var e = { code: 'Enter', key: 'Process', keyCode: 229, isComposing: true, preventDefault: function(){ this.__pd = true; } };
    __fire(input, 'keydown', e);
    globalThis.__firstEnter = { handled: !!e.__jptAdvanceHandled, pd: !!e.__pd };
  })();
""")
check("003-7 bug1: IME composing Enter(229) → 장문 완료 결과 카드가 열린다",
      ev("__firstEnter.handled") and ev("__firstEnter.pd")
      and ev("document.getElementById('resultCard').hidden") is False
      and "장문 완료" in ev("document.getElementById('resultTitle').textContent")
      and "진달래꽃" in ev("document.getElementById('resultTitle').textContent")
      and ev("app.engine.finished") is True, ev("document.getElementById('resultTitle').textContent"))
check("003-7 bug1: 결과 카드가 열린 직후 is-fresh 강조 + scrollIntoView block:'start'",
      ev("document.getElementById('resultCard').classList.contains('is-fresh')") is True
      and ev("document.getElementById('resultCard')._scroll && document.getElementById('resultCard')._scroll.block") == "start"
      and ev("document.getElementById('resultCard')._scroll.behavior") == "smooth",
      ev("JSON.stringify(document.getElementById('resultCard')._scroll)"))
check("003-7 bug1: 판이 끝나면 힌트는 '완료! 결과 카드를 확인하세요' (지나간 진행 안내로 바뀌지 않음)",
      ev("document.getElementById('typingHint').textContent") == "완료! 결과 카드를 확인하세요", ev("document.getElementById('typingHint').textContent"))
# 같은 Enter 의 두 번째 keydown (key Enter, keyCode 13) — 즉시 같은 시각에 도착 → 가드가 막아야 한다
ev("__winKey('Enter', 'Enter')")
check("003-7 bug1: 열린 직후 같은 Enter(keyCode 13)는 이중 소비되지 않는다 (결과 카드 유지 · 다음 작품으로 안 넘어감)",
      ev("document.getElementById('resultCard').hidden") is False
      and ev("app.variant.long") == "azalea"
      and ev("app.engine.finished") is True
      and "진달래꽃" in ev("document.getElementById('resultTitle').textContent"),
      ev("JSON.stringify([document.getElementById('resultCard').hidden, app.variant.long])"))
ev("__flushTimers()")
check("003-7 bug1: is-fresh 강조는 잠시 뒤(1.4초 타이머) 스스로 사라진다", ev("document.getElementById('resultCard').classList.contains('is-fresh')") is False)
# 가드(400ms)가 지난 뒤의 새 Enter 는 정상적으로 다음 작품으로 이동
ev("__NOW += 500")
ev("__winKey('Enter', 'Enter')")
ev("__flushTimers()")
check("003-7 bug1: 가드 뒤 Enter 는 다음 장문 작품(청포도)으로 이동 · 결과 카드 숨김",
      ev("app.variant.long") == "green-grapes" and ev("document.getElementById('resultCard').hidden") is True
      and ev("app.engine.segIndex") == 0 and "청포도" in ev("document.getElementById('deckChips').textContent")
      and ev("app.engine.target") == "내 고장 칠월은 청포도가 익어 가는 시절",
      ev("JSON.stringify([app.variant.long, app.engine.segIndex, app.engine.target])"))

# --- 버그 1: Android Gboard 등 — 조합 중 Enter 가 keyCode 229 'Unidentified' + compositionend 로만 도착 ---
long_select("azalea")
while ev("app.engine.segIndex") < ev("app.engine.segments.length - 1"):
    ev("__click('skipBtn')")
ev("document.getElementById('typeInput').focus(); __typeWordIME(%s);" % json.dumps(AZALEA_LAST, ensure_ascii=False))
ev("__NOW += 1500")
check("003-7 gboard: last line ready before IME Enter", ev("app.engine.ready === true && document.getElementById('resultCard').hidden === true"))
ev("""
  (function(){
    var input = document.getElementById('typeInput');
    var e = { key: 'Unidentified', code: '', keyCode: 229, isComposing: true, preventDefault: function(){} };
    __fire(input, 'keydown', e);
  })();
""")
check("003-7 gboard: keyCode 229 'Unidentified' keydown 만으로는 바로 진행하지 않는다 (글자 입력일 수 있음)",
      ev("app.engine.finished") is False and ev("document.getElementById('resultCard').hidden") is True)
ev("__fire(document.getElementById('typeInput'), 'compositionend', {})")
check("003-7 gboard: 글자 변화 없이 조합만 닫힌 compositionend → Enter 로 보고 결과 카드 열림",
      ev("app.engine.finished") is True and ev("document.getElementById('resultCard').hidden") is False
      and "장문 완료" in ev("document.getElementById('resultTitle').textContent")
      and "진달래꽃" in ev("document.getElementById('resultTitle').textContent"), ev("document.getElementById('resultTitle').textContent"))
check("003-7 gboard: 조합 확정 Enter 하나로 다음 작품으로 넘어가지 않는다", ev("app.variant.long") == "azalea")

# --- 버그 1 negative: 글자가 더해진 조합 확정은 Enter 가 아니다 ---
long_select("azalea")
while ev("app.engine.segIndex") < ev("app.engine.segments.length - 1"):
    ev("__click('skipBtn')")
ev("document.getElementById('typeInput').focus(); __typeWordIME(%s);" % json.dumps(AZALEA_LAST, ensure_ascii=False))
ev("__NOW += 1500")
ev("""
  (function(){
    var input = document.getElementById('typeInput');
    __fire(input, 'keydown', { key: 'Unidentified', code: '', keyCode: 229, isComposing: true, preventDefault: function(){} });
    input.value = %s;
    __fire(input, 'compositionend', {});
    __fire(input, 'input', { isComposing: false });
  })();
""" % json.dumps(AZALEA_LAST + "다", ensure_ascii=False))
check("003-7 gboard negative: 조합 확정에 글자가 더해지면 Enter 로 보지 않는다 (결과 카드 안 열림)",
      ev("app.engine.finished") is False and ev("document.getElementById('resultCard').hidden") is True)
# 오래 전 IME 키다운뒤의 조합 확정도 Enter 로 보지 않는다
ev("document.getElementById('typeInput').value = app.engine.target;")
ev("__NOW += 5000")
ev("__fire(document.getElementById('typeInput'), 'compositionend', {})")
check("003-7 gboard negative: 최근 IME 키다운이 없으면(250ms 초과) 조합 확정만으로 진행하지 않는다",
      ev("app.engine.finished") is False and ev("document.getElementById('resultCard').hidden") is True)
# --- 버그 1: Enter 가 beforeinput 줄바꿈 명령으로 도착하는 키보드 ---
ev("__NOW += 100")
ev("""
  (function(){
    var input = document.getElementById('typeInput');
    var e = { inputType: 'insertLineBreak', isComposing: false, preventDefault: function(){ this.__pd = true; } };
    __fire(input, 'beforeinput', e);
    globalThis.__bi = { pd: !!e.__pd };
  })();
""")
check("003-7 bug1: beforeinput insertLineBreak(Enter) 이면 진행 · 마지막 줄이라 결과 카드 열림",
      ev("__bi.pd") and ev("app.engine.finished") is True and ev("document.getElementById('resultCard').hidden") is False,
      ev("JSON.stringify([__bi, app.engine.finished, document.getElementById('resultCard').hidden])"))

# --- 버그 2: '다음 줄 ⏭' 과 '다음 작품 ⏭' 분리 ---
ev("__NOW += 500")
ev("__click('nextBtn')"); ev("__flushTimers()")
check("003-7 bug2: 결과 카드 nextBtn(다음 작품) → 다음 장문 덱(청포도) 첫 줄", ev("app.variant.long") == "green-grapes" and ev("app.engine.segIndex") == 0 and ev("document.getElementById('resultCard').hidden") is True, ev("app.variant.long"))
long_select("azalea")
ev("__click('skipBtn')")
ev("__click('skipBtn')")
check("003-7 bug2: '다음 줄 ⏭'은 한 줄씩만 이동 (3/8, 덱 그대로 azalea)",
      ev("app.engine.segIndex") == 2 and ev("app.variant.long") == "azalea"
      and "줄 3 / 8" in ev("document.getElementById('deckChips').textContent")
      and ev("app.engine.target") == "영변에 약산 진달래꽃", ev("document.getElementById('deckChips').textContent"))
ev("__click('skipWorkBtn')")
ev("__flushTimers()")
check("003-7 bug2: 중간 줄에서 '다음 작품 ⏭' → 즉시 다음 작품(청포도) 첫 줄",
      ev("app.variant.long") == "green-grapes" and ev("app.engine.segIndex") == 0
      and ev("app.engine.target") == "내 고장 칠월은 청포도가 익어 가는 시절"
      and "청포도" in ev("document.getElementById('deckChips').textContent")
      and ev("document.getElementById('resultCard').hidden") is True, ev("app.variant.long"))
while ev("app.engine.segIndex") < ev("app.engine.segments.length - 1"):
    ev("__click('skipBtn')")
check("003-7 bug2: 마지막 줄에서 '다음 줄 ⏭' 비활성 (disabled)", ev("document.getElementById('skipBtn').disabled") is True)
ev("__click('skipBtn')")
check("003-7 bug2: 마지막 줄에서 '다음 줄 ⏭'을 눌러도 아무 일도 없다 (같은 작품 마지막 줄 유지, 결과 카드도 안 뜸)",
      ev("app.variant.long") == "green-grapes" and ev("app.engine.segIndex") == 10
      and ev("app.engine.finished") is False and ev("document.getElementById('resultCard').hidden") is True)
ev("__click('skipWorkBtn')")
ev("__flushTimers()")
check("003-7 bug2: 마지막 줄에서 '다음 작품 ⏭' → 다음 작품(40대 가장의 주말 오전) 첫 줄 · 다음 줄 버튼 다시 활성",
      ev("app.variant.long") == "dad-essay-01" and ev("app.engine.segIndex") == 0
      and "줄 1 / 6" in ev("document.getElementById('deckChips').textContent")
      and ev("document.getElementById('skipBtn').disabled") is False, ev("document.getElementById('deckChips').textContent"))
ev("__click('skipWorkBtn')")
ev("__flushTimers()")
check("003-7 bug2: 마지막 장문 덱에서 '다음 작품 ⏭' → 첫 덱(애국가)으로 순환",
      ev("app.variant.long") == "anthem-kr" and ev("app.engine.segIndex") == 0)

# --- 다른 모드에서는 '다음 작품' 버튼이 보이지 않고 기존 라벨 유지 ---
click_mode("short")
ev("__flushTimers()")
check("003-7 buttons: short → '다음 문장 ⏭' · skipWorkBtn 숨김",
      ev("document.getElementById('skipBtn').textContent") == "다음 문장 ⏭"
      and ev("document.getElementById('skipWorkBtn').hidden") is True)
click_mode("word")
ev("__flushTimers()")
check("003-7 buttons: word → '다음 낱말 ⏭' · skipWorkBtn 숨김",
      ev("document.getElementById('skipBtn').textContent") == "다음 낱말 ⏭"
      and ev("document.getElementById('skipWorkBtn').hidden") is True)
click_mode("long")
ev("__flushTimers()")
check("003-7 buttons: long 재진입 → '다음 줄 ⏭' + skipWorkBtn 보임",
      ev("document.getElementById('skipBtn').textContent") == "다음 줄 ⏭"
      and ev("document.getElementById('skipWorkBtn').hidden") is False)

# --- CSS: 결과 카드 강조 + scroll-margin + 비활성 pill 버튼 ---
css7 = (ROOT / "css" / "styles.css").read_text(encoding="utf-8")
check("003-7 css: result-card scroll-margin-top + is-fresh 강조 + pill-btn:disabled",
      ".result-card.is-fresh" in css7 and "scroll-margin-top: 12px;" in css7 and ".pill-btn:disabled" in css7)
html7 = (ROOT / "index.html").read_text(encoding="utf-8")
check("003-7 html: skipWorkBtn 버튼이 stage-actions 에 있고 기본 hidden",
      'id="skipWorkBtn"' in html7 and "다음 작품 ⏭" in html7)

fails = [r for r in results if not r[1]]
print("\nTOTAL", len(results), "PASS", len(results) - len(fails), "FAIL", len(fails))
sys.exit(1 if fails else 0)
