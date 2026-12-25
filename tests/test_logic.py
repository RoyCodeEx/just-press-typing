import re, json, sys, pathlib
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

def build_ctx():
    ctx = quickjs.Context()
    ctx.eval("""
    var __NOW = 0;
    Date.now = function () { return __NOW; };
    var __store = {};
    globalThis.localStorage = {
      getItem: function (k) { return Object.prototype.hasOwnProperty.call(__store, k) ? __store[k] : null; },
      setItem: function (k, v) { __store[k] = String(v); },
      removeItem: function (k) { delete __store[k]; },
      clear: function () { __store = {}; }
    };
    """)
    for name in ["storage.js", "filter.js", "engine.js", "keyboard.js", "hud.js", "sound.js"]:
        ctx.eval(module_to_script(ROOT / "js" / name))
    return ctx

results = []
def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    if not cond:
        print("FAIL:", name, detail)

ctx = build_ctx()

# ---------- filter tests ----------
def fval(text, **kw):
    return json.loads(ctx.eval("JSON.stringify(validateCustomText(%s, %s))" % (json.dumps(text), json.dumps(kw))))

ok = lambda t, **kw: fval(t, **kw).get("ok")
r = ok("오늘도 무사히 퇴근했다.")
check("filter accepts normal sentence", r, str(fval("오늘도 무사히 퇴근했다.")))
check("filter accepts 시발점 (allowlist)", ok("시발점에서 출발한다"), str(fval("시발점에서 출발한다")))
check("filter accepts 수박 (allowlist)", ok("수박"), str(fval("수박")))
check("filter accepts 새끼손가락", ok("새끼손가락"))
check("filter accepts ㅋㅋㅋ (3)", ok("ㅋㅋㅋ"), str(fval("ㅋㅋㅋ")))
check("filter rejects ㅋㅋㅋㅋ (4)", not ok("ㅋㅋㅋㅋ"), str(fval("ㅋㅋㅋㅋ")))
check("filter rejects 씨발", not ok("씨발 진짜"), str(fval("씨발 진짜")))
check("filter rejects 시발", not ok("시발"), str(fval("시발")))
check("filter rejects 새끼", not ok("새끼"), str(fval("새끼")))
check("filter rejects consonant mash", not ok("ㅁㄴㅇㄹ"), str(fval("ㅁㄴㅇㄹ")))
check("filter rejects punctuation only", not ok("!!! ..."), str(fval("!!! ...")))
check("filter rejects 1 char sentence", not ok("가"), str(fval("가")))
check("filter rejects too long sentence", not ok("가" * 81))
check("filter accepts normal word 2-12", ok("분리수거", kind="word"))
check("filter rejects word too long (13)", not ok("가나다라마바사아자차카타파", kind="word"), str(fval("가나다라마바사아자차카타파", kind="word")))
check("filter accepts 배터리1% (stress)", ok("배터리1%", kind="stress"), str(fval("배터리1%", kind="stress")))
check("filter rejects cross-word false positive (다시 발을)", ok("다시 발을"), str(fval("다시 발을")))
check("filter normalizes whitespace", fval("  오늘도   무사히  ").get("value") == "오늘도 무사히")
check("filter rejects disallowed symbol", not ok("오늘@집"), str(fval("오늘@집")))
check("filter code profile allows symbols", ok("int main() { return 0; }", deckType="code", kind="sentence"))

lines = json.loads(ctx.eval("JSON.stringify(validateLines(%s, {kind:'word'}))" % json.dumps("설거지\n씨발\n분리수거\nㅋㅋㅋ")))
check("validateLines splits accepted/rejected", lines["accepted"] == ["설거지", "분리수거", "ㅋㅋㅋ"] and len(lines["rejected"]) == 1 and lines["keptText"] == "씨발", json.dumps(lines, ensure_ascii=False))

# ---------- countJamo ----------
check("countJamo 한글 3 jamo", ctx.eval("countJamo('한')") == 3, str(ctx.eval("countJamo('한')")))
check("countJamo 까 2 jamo", ctx.eval("countJamo('까')") == 2, str(ctx.eval("countJamo('까')")))
check("countJamo space/ascii 1 each", ctx.eval("countJamo(' a1')") == 3)

# ---------- engine tests ----------
ctx.eval("""
var __events = [];
var __input = { value: "" };
var __results = [];
var __engine = new TypingEngine({
  input: __input,
  segments: ["시험 전날에는 아이보다 아빠가 더 막막하다.", "짧은 둘째 줄"],
  onUpdate: function (s) { __events.push(s); },
  onComplete: function (r) { __results.push(r); }
});
function compose(v) { __engine.compositionStart(); __input.value = v; __engine.updateComposition(v); }
function commit(v) { __input.value = v; __engine.handleInput(v, false); }
""")
check("engine initial snapshot", ctx.eval("__engine.snapshot().target.length") == 24, str(ctx.eval("__engine.snapshot().target.length")))

# Simulate typing first word "시험" composing then space commit at T=0 -> 10s for 24+ chars
ctx.eval("__NOW = 0;")
ctx.eval("""
compose("ㅅ"); compose("시"); compose("시ㅎ"); compose("시허"); compose("시험");
""")
check("engine composing only, no commit", ctx.eval("__engine.committed === '' && __engine.composing === '시험'"), ctx.eval("JSON.stringify([__engine.committed, __engine.composing])"))
check("engine composing no errors", ctx.eval("__engine.stats.errors === 0"))

# space commits "시험 "
ctx.eval("""__engine.compositionStart(); __engine.updateComposition("시험"); commit("시험 ");""")
check("engine commit first word + space", ctx.eval("__engine.committed === '시험 ' && __engine.status.slice(0,3).join(',') === 'ok,ok,ok'"), ctx.eval("JSON.stringify([__engine.committed, __engine.status.slice(0,4)])"))
check("engine jamo count after 시험 (space)", ctx.eval("__engine.stats.jamo") == 2+3+1, str(ctx.eval("__engine.stats.jamo")))

# wrong char behavior: next expected 전날에는... type wrong syllable "저" via commit
ctx.eval("""commit("시험 저");""")
check("engine wrong char graded at that index + needsFix", ctx.eval("__engine.committed === '시험 저' && __engine.status[3] === 'wrong' && __engine.snapshot().needsFix === true"), ctx.eval("JSON.stringify([__engine.committed, __engine.status.slice(0,6), __engine.snapshot().needsFix])"))
check("engine error counted once", ctx.eval("__engine.stats.errors") == 1)
check("engine combo reset on wrong", ctx.eval("__engine.stats.combo") == 0)
check("engine maxCombo kept", ctx.eval("__engine.stats.maxCombo") == 3, str(ctx.eval("__engine.stats.maxCombo")))
# input trimmed to committed
check("engine trims input after wrong", ctx.eval("__input.value === '시험 저'"), ctx.eval("__input.value"))

# backspace removes wrong -> pending
ctx.eval("""__input.value = "시험 "; __engine.handleInput("시험 ", false);""")
check("engine backspace recovers wrong", ctx.eval("__engine.committed === '시험 ' && __engine.status[3] === 'pending'"), ctx.eval("JSON.stringify([__engine.committed, __engine.status.slice(0,5)])"))
check("engine errors not decreased by backspace", ctx.eval("__engine.stats.errors") == 1)

# retype wrong again at same index -> not recounted
ctx.eval("""commit("시험 저");""")
check("engine repeated wrong at same index counted once", ctx.eval("__engine.stats.errors") == 1, str(ctx.eval("__engine.stats.errors")))
ctx.eval("""__input.value = "시험 "; __engine.handleInput("시험 ", false);""")

# type rest of line correctly via composition at once (no trailing space) -> READY state (no auto advance)
ctx.eval("__NOW = 60000;")
rest1 = "전날에는 아이보다 아빠가 더 막막하다."
ctx.eval("""compose("시험 %s");""" % rest1)
check("engine reaches ready when composing covers rest (no auto advance)", ctx.eval("__engine.segIndex === 0 && __engine.ready === true && __engine.finished === false"), str(ctx.eval("JSON.stringify([__engine.segIndex, __engine.ready, __engine.finished])")))
check("engine target unchanged while ready", ctx.eval("__engine.target") == "시험 전날에는 아이보다 아빠가 더 막막하다.", ctx.eval("__engine.target"))
check("engine committed full target while ready", ctx.eval("__engine.committed") == "시험 전날에는 아이보다 아빠가 더 막막하다.")
check("engine all ok status while ready", ctx.eval("__engine.status.every(function(s){return s === 'ok';})") is True)
check("engine no error from absorb", ctx.eval("__engine.stats.errors") == 1)
check("engine completion callback not fired while ready", ctx.eval("__results.length === 0"))
# input.value must not be wiped while ready (IME composition still open)
check("engine keeps input value while ready", ctx.eval("__input.value") == "시험 전날에는 아이보다 아빠가 더 막막하다.", ctx.eval("__input.value"))
# CPM timer frozen while waiting for Space/Enter
cpm_ready = ctx.eval("__engine.getCpm()")
ctx.eval("__NOW = 180000;")
check("engine CPM frozen while ready", ctx.eval("__engine.getCpm()") == cpm_ready, "%s vs %s" % (cpm_ready, ctx.eval("__engine.getCpm()")))
# advance moves to segment 2 and resumes timer
ctx.eval("__engine.advance();")
check("engine advance moves to seg 1", ctx.eval("__engine.segIndex") == 1, str(ctx.eval("__engine.segIndex")))
check("engine seg1 target", ctx.eval("__engine.target") == "짧은 둘째 줄", ctx.eval("__engine.target"))
check("engine ready reset after advance", ctx.eval("__engine.ready") == False and ctx.eval("__engine.finished") == False)
check("engine input cleared after advance", ctx.eval("__input.value") == "", ctx.eval("__input.value"))
# second line: compose full covers -> ready, then advance finishes
ctx.eval("__NOW = 183000;")
ctx.eval("""compose("짧은 둘째 줄");""")
check("engine seg1 ready (not finished yet)", ctx.eval("__engine.ready") == True and ctx.eval("__engine.finished") == False, str(ctx.eval("JSON.stringify([__engine.ready, __engine.finished])")))
check("engine no completion callback before final advance", ctx.eval("__results.length === 0"))
check("engine advance() on last segment finishes", ctx.eval("__engine.advance()") is True and ctx.eval("__engine.finished") is True)
check("engine completion callback once", ctx.eval("__results.length === 1"))
check("engine result accuracy", ctx.eval("__results[0].accuracy") == 95.5 or ctx.eval("__results[0].accuracy") > 90, str(ctx.eval("JSON.stringify(__results[0])")))
res0 = json.loads(ctx.eval("JSON.stringify(__results[0])"))
print("engine result sample:", res0)
check("engine sessionDuration excludes ready wait", res0["sessionDuration"] <= 140000, str(res0["sessionDuration"]))

# ---------- 알림장 IME sequence: no duplicates, no auto advance ----------
ctx.eval("""
var __kinput = { value: "" };
var __kres = [];
var __kengine = new TypingEngine({ input: __kinput, segments: ["알림장", "준비물"], ignoreLeadingSpace: true, onComplete: function(r){ __kres.push(r); } });
function kcomp(v) { __kengine.compositionStart(); __kinput.value = v; __kengine.updateComposition(v); }
""")
ctx.eval("__kengine.reset(['알림장','준비물']);")
for v in ["ㅇ", "아", "알", "알ㄹ", "알리", "알림", "알림ㅈ", "알림자", "알림장"]:
    ctx.eval("kcomp(%s)" % json.dumps(v))
check("알림장 ready without duplicate", ctx.eval("__kengine.committed") == "알림장", ctx.eval("JSON.stringify([__kengine.committed, __kengine.composing, __kengine.snapshot().target])"))
check("알림장 ready target still 알림장", ctx.eval("__kengine.snapshot().target") == "알림장")
check("알림장 composing empty when ready", ctx.eval("__kengine.composing") == "")
check("알림장 still seg 0 and finished false", ctx.eval("__kengine.segIndex") == 0 and ctx.eval("__kengine.finished") is False)
check("알림장 input value kept", ctx.eval("__kinput.value") == "알림장")
# advance while composing (keepInput) must not touch input value
ctx.eval("__kengine.advance({keepInput:true});")
check("알림장 advance keepInput keeps value and resets committed", ctx.eval("__kinput.value") == "알림장" and ctx.eval("__kengine.committed") == "" and ctx.eval("__kengine.segIndex") == 1, ctx.eval("JSON.stringify([__kinput.value, __kengine.committed, __kengine.segIndex])"))
# stale compositionend value must not be graded when app suppresses it: simulate by feeding nothing
check("알림장 next segment target 준비물 no duplicate", ctx.eval("__kengine.target") == "준비물", ctx.eval("__kengine.target"))
ctx.eval("__kinput.value = '';")
for v in ["준", "준ㅂ", "준비", "준비ㅁ", "준비무", "준비물"]:
    ctx.eval("kcomp(%s)" % json.dumps(v))
check("next word completes cleanly", ctx.eval("__kengine.committed") == "준비물" and ctx.eval("__kengine.ready") is True and ctx.eval("__kengine.stats.errors") == 0, ctx.eval("JSON.stringify([__kengine.committed, __kengine.ready, __kengine.stats.errors])"))
ctx.eval("__kengine.advance();")
check("next word advance finishes", ctx.eval("__kengine.finished") is True and ctx.eval("__kres.length") == 1)

# ---------- virtual composer ----------
ctx.eval("""
var __comp = createVirtualComposer();
function vk(code) { __comp.pressCode(code); }
""")
seq = ["KeyQ","KeyS","KeyF","KeyT","KeyN","KeyR","KeyF"]  # ㅂㅏㄹㄹㅜㄱㅣ -> 발루기? check
ctx.eval("""
var __txt = "";
""")
for code in ["KeyQ","KeyK","KeyS","KeyF","KeyT","KeyN","KeyK"]:  # ㅂㅏㄴㄹㅡㅅㅏ ... let's do "반갑다"
    ctx.eval("vk('%s')" % code)
state = json.loads(ctx.eval("JSON.stringify(__comp.getState())"))
print("composer state:", state)
# reset and type 분리수거: ㅂㅜㄴㄹㅣㅅㅜㄱㅓ
ctx.eval("__comp.reset('');")
for code in ["KeyQ","KeyN","KeyS","KeyF","KeyL","KeyT","KeyN","KeyR","KeyJ"]:
    ctx.eval("vk('%s')" % code)
state = json.loads(ctx.eval("JSON.stringify(__comp.getState())"))
check("composer builds 분리수거", state["text"] == "분리수거", str(state))
check("composer composingStart at last syllable (3)", state["composingStart"] == 3, str(state))
ctx.eval("vk('Space');")
state = json.loads(ctx.eval("JSON.stringify(__comp.getState())"))
check("composer space commits", state["text"] == "분리수거 " and state["composingStart"] == 5, str(state))
ctx.eval("vk('Backspace');")
state = json.loads(ctx.eval("JSON.stringify(__comp.getState())"))
check("composer backspace removes space", state["text"] == "분리수거", str(state))
ctx.eval("vk('Backspace');")
state = json.loads(ctx.eval("JSON.stringify(__comp.getState())"))
check("composer backspace removes syl", state["text"] == "분리수", str(state))

# virtual input through engine: complete word segment with setVirtualValue
ctx.eval("""
var __vinput = { value: "" };
var __vres = [];
var __vengine = new TypingEngine({ input: __vinput, segments: ["분리수거", "설거지"], ignoreLeadingSpace: true, onComplete: function(r){ __vres.push(r); } });
""")
ctx.eval("__comp.reset('');")
for code in ["KeyQ","KeyN","KeyS","KeyF","KeyL","KeyT","KeyN","KeyR","KeyJ"]:
    ctx.eval("vk('%s'); var __st = __comp.getState(); __vengine.setVirtualValue(__st.text, __st.composingStart);" % code)
check("virtual engine reaches ready on first word", ctx.eval("__vengine.segIndex === 0 && __vengine.ready === true && __vengine.committed === '분리수거'"), str(ctx.eval("JSON.stringify([__vengine.segIndex, __vengine.ready, __vengine.committed])")))
check("virtual engine waits for Space/Enter", ctx.eval("__vengine.advance()") is True and ctx.eval("__vengine.segIndex === 1 && __vengine.target === '설거지'"), str(ctx.eval("JSON.stringify([__vengine.segIndex, __vengine.target, __vengine.committed])")))

# ---------- hud zone ----------
z = json.loads(ctx.eval("JSON.stringify([zoneFor(0).id, zoneFor(180).id, zoneFor(379).id, zoneFor(380).id, zoneFor(520).id])"))
check("hud zones", z == ["warm","cruise","cruise","mid","red"], str(z))

# ---------- storage ----------
ctx.eval("__store = {};")
s1 = json.loads(ctx.eval("JSON.stringify(addRecord({mode:'short', deckId:'dad-daily', cpm:300, accuracy:98.2, errorCount:1, streak:12, sessionDuration:5000}))"))
check("storage first record", s1["record"]["cpm"] == 300 and s1["prevCpm"] is None and s1["isBest"] is True, json.dumps(s1))
s2 = json.loads(ctx.eval("JSON.stringify(addRecord({mode:'short', deckId:'dad-daily', cpm:350, accuracy:99, errorCount:0, streak:20}))"))
check("storage second record best", s2["prevCpm"] == 300 and s2["isBest"] is True and s2["prevBestCpm"] == 300 and s2["bestCpm"] == 350, json.dumps(s2))
s3 = json.loads(ctx.eval("JSON.stringify(addRecord({mode:'short', deckId:'dad-daily', cpm:320, accuracy:97, errorCount:2}))"))
check("storage third not best", s3["isBest"] is False and s3["bestCpm"] == 350 and s3["prevCpm"] == 350, json.dumps(s3))
check("storage timestamp number", isinstance(s3["record"]["timestamp"], (int, float)))
check("storage schemaVersion 1", ctx.eval("JSON.parse(localStorage.getItem('jpt.records')).schemaVersion") == 1)
ctx.eval("localStorage.setItem('jpt.records', '{broken json');")
check("storage corrupted fallback", ctx.eval("loadRecords().length") == 0)
ctx.eval("""(function(){ var recs = { schemaVersion: 1, records: [] }; for (var i=0;i<520;i++){ recs.records.push({mode:'short',deckId:'d',cpm:100+i,accuracy:90,errorCount:0,timestamp:i}); } localStorage.setItem('jpt.records', JSON.stringify(recs)); })()""")
ctx.eval("addRecord({mode:'short', deckId:'d', cpm:999, accuracy:95, errorCount:0})")
check("storage rolling max 500", ctx.eval("loadRecords().length") == 500, str(ctx.eval("loadRecords().length")))
check("storage keeps newest", ctx.eval("loadRecords()[499].cpm") == 999)

# settings
st = json.loads(ctx.eval("JSON.stringify(saveSettings({theme:'light', sound:'clicky'}))"))
check("settings save/load", ctx.eval("loadSettings().theme") == "light" and ctx.eval("loadSettings().hud") == "gauge" and ctx.eval("loadSettings().sound") == "clicky")

# custom decks
ctx.eval("localStorage.setItem('jpt.customDecks', JSON.stringify({schemaVersion:1, sentences:[], words:[], stressWords:[]}));")
a = json.loads(ctx.eval("JSON.stringify(addCustomItem('words', '분리수거'))"))
check("custom add ok", a["ok"] is True and ctx.eval("loadCustomDecks().words.length") == 1)
b = json.loads(ctx.eval("JSON.stringify(addCustomItem('words', '분리수거'))"))
check("custom dup rejected", b["ok"] is False and "이미" in b["error"], json.dumps(b, ensure_ascii=False))
ctx.eval("addCustomItem('sentences', '오늘도 무사히 퇴근했다.')")
exp = json.loads(ctx.eval("exportCustomDecksJSON()"))
check("custom export json", exp["words"] == ["분리수거"] and exp["sentences"] == ["오늘도 무사히 퇴근했다."], json.dumps(exp, ensure_ascii=False))
cid = ctx.eval("loadCustomDecks().words[0].id")
ctx.eval("removeCustomItem('words', '%s')" % cid)
check("custom remove", ctx.eval("loadCustomDecks().words.length") == 0)

# ---------- sound: advance / complete chime functions exist and no-op safely without AudioContext ----------
ctx.eval("setSoundMode('thock');")
check("sound playAdvance safe no-op without AudioContext", ctx.eval("(function(){ try { playAdvance(); return true; } catch (e) { return false; } })()") is True)
check("sound playComplete safe no-op without AudioContext", ctx.eval("(function(){ try { playComplete(); return true; } catch (e) { return false; } })()") is True)
ctx.eval("setSoundMode('off');")
check("sound off mode respected", ctx.eval("getSoundMode()") == "off" and ctx.eval("(function(){ try { playAdvance(); playComplete(); return true; } catch (e) { return false; } })()") is True)
ctx.eval("setSoundMode('thock');")

# ---------- engine: leading whitespace stripped on fresh segment (all modes) + no loop after finish ----------
ctx.eval("""
var __longInput = { value: "" };
var __longRes = [];
var __longEngine = new TypingEngine({
  input: __longInput,
  segments: ["동해 물과 백두산이", "하느님이 보우하사"],
  ignoreLeadingSpace: true,
  onComplete: function (r) { __longRes.push(r); }
});
""")
ctx.eval("__longEngine.compositionStart(); __longInput.value = '동해 물과 백두산이'; __longEngine.updateComposition('동해 물과 백두산이');")
check("long: line ready before advance", ctx.eval("__longEngine.ready === true && __longEngine.segIndex === 0 && __longEngine.isLastSegment() === false"))
ctx.eval("__longEngine.advance({keepInput:true});")
check("long: advance keepInput keeps input value but resets committed", ctx.eval("__longInput.value === '동해 물과 백두산이' && __longEngine.committed === '' && __longEngine.segIndex === 1 && __longEngine.isLastSegment() === true"))
# stray leading space after Space advance must NOT grade as wrong
ctx.eval("__longInput.value = ' '; __longEngine.handleInput(' ', false);")
check("long: stray leading space ignored (no error, no committed char, input cleared)", ctx.eval("__longEngine.committed === '' && __longEngine.stats.errors === 0 && __longInput.value === ''"), ctx.eval("JSON.stringify([__longEngine.committed, __longEngine.stats.errors, __longInput.value])"))
# composing path also strips stray leading whitespace
ctx.eval("__longEngine.compositionStart(); __longEngine.updateComposition(' ');")
check("long: stray leading space during composition not shown as composing", ctx.eval("__longEngine.composing === '' && __longEngine.committed === '' && __longEngine.stats.errors === 0"), ctx.eval("JSON.stringify([__longEngine.composing, __longEngine.committed, __longEngine.stats.errors])"))
# virtual path strips leading whitespace too
ctx.eval("__longEngine.setVirtualValue(' 하느님이 보우하사', 1);")
check("long: virtual leading space stripped, line completes", ctx.eval("__longEngine.ready === true && __longEngine.committed === '하느님이 보우하사' && __longEngine.stats.errors === 0"), ctx.eval("JSON.stringify([__longEngine.ready, __longEngine.committed, __longEngine.stats.errors])"))
check("long: no completion before final advance", ctx.eval("__longRes.length === 0"))
ctx.eval("__longEngine.advance();")
check("long: advance on last line finishes once", ctx.eval("__longEngine.finished === true && __longRes.length === 1"))
check("long: further advance() returns false (no infinite loop)", ctx.eval("__longEngine.advance() === false && __longRes.length === 1"))

# 10-word deck: every advance progresses and the final one finishes exactly once
ctx.eval("""
var __deckInput = { value: "" };
var __deckRes = [];
var __deckCount = 0;
var __deckEngine = new TypingEngine({
  input: __deckInput,
  segments: ['분리수거','설거지','빨래','청소기','장보기','이불털기','화분물주기','냉장고정리','배수구','베란다'],
  ignoreLeadingSpace: true,
  onComplete: function (r) { __deckRes.push(r); }
});
function playDeckWord() {
  var w = __deckEngine.target;
  __deckEngine.compositionStart();
  __deckInput.value = w;
  __deckEngine.updateComposition(w);
  if (!__deckEngine.ready) return false;
  return __deckEngine.advance();
}
""")
for i in range(10):
    ctx.eval("__deckCount += playDeckWord() ? 1 : 0;")
check("word deck: all 10 words advanced", ctx.eval("__deckCount") == 10, str(ctx.eval("__deckCount")))
check("word deck: finished once after all words", ctx.eval("__deckEngine.finished === true && __deckRes.length === 1 && __deckEngine.segIndex === 9"))
check("word deck: advance after finish no-op", ctx.eval("__deckEngine.advance() === false && __deckRes.length === 1"))

# ---------- engine: no freeze on wrong char / partial advance counts wrong + missing ----------
ctx.eval("""
var __e4input = { value: "" };
var __e4res = [];
var __e4 = new TypingEngine({ input: __e4input, segments: ["가나다라", "가나 다라"], ignoreLeadingSpace: true, onComplete: function (r) { __e4res.push(r); } });
""")
check("e4: advance() with 0 chars returns false", ctx.eval("__e4.advance()") is False and ctx.eval("__e4.segIndex") == 0)
# wrong char graded but does NOT freeze typing
ctx.eval("__e4input.value='가X'; __e4.handleInput('가X', false);")
check("e4: wrong char doesn't block typing (committed 가X, ok,wrong, canAdvance)", ctx.eval("__e4.committed === '가X' && __e4.status[0] === 'ok' && __e4.status[1] === 'wrong' && __e4.canAdvance() === true && __e4.ready === false"), ctx.eval("JSON.stringify([__e4.committed, __e4.status.slice(0,4), __e4.ready])"))
# keep typing past wrong char: next expected char graded ok
ctx.eval("__e4input.value='가X다'; __e4.handleInput('가X다', false);")
check("e4: typing past wrong char grades next char ok", ctx.eval("__e4.committed === '가X다' && __e4.status[2] === 'ok' && __e4.stats.errors === 1 && __e4.stats.correct === 2"), ctx.eval("JSON.stringify([__e4.committed, __e4.status.slice(0,4), __e4.stats.errors, __e4.stats.correct])"))
# full word with one wrong char: not ready, but Space-advanceable (no spaces in target)
ctx.eval("__e4input.value='가X다라'; __e4.handleInput('가X다라', false);")
check("e4: full word with wrong char atEnd + canAdvanceWithSpace, accuracy 75", ctx.eval("__e4.committed === '가X다라' && __e4.ready === false && __e4.snapshot().atEnd === true && __e4.canAdvanceWithSpace() === true && __e4.getAccuracy() === 75"), ctx.eval("JSON.stringify([__e4.committed, __e4.ready, __e4.snapshot().atEnd, __e4.canAdvanceWithSpace(), __e4.getAccuracy()])"))
ctx.eval("__e4.advance();")
check("e4: advance from wrong full word moves to seg 1 without adding missing errors", ctx.eval("__e4.segIndex === 1 && __e4.target === '가나 다라' && __e4.stats.errors === 1 && __e4.stats.correct === 3"), ctx.eval("JSON.stringify([__e4.segIndex, __e4.target, __e4.stats.errors, __e4.stats.correct])"))
# sentence with spaces: mid-sentence Space is NOT an advance, partial typing still advanceable by Enter
ctx.eval("__e4.compositionStart(); __e4input.value='가'; __e4.updateComposition('가');")
check("e4: sentence partial composing → canAdvance true (Enter) but canAdvanceWithSpace false (mid-sentence)", ctx.eval("__e4.canAdvance() === true && __e4.canAdvanceWithSpace() === false"), ctx.eval("JSON.stringify([__e4.canAdvance(), __e4.canAdvanceWithSpace()])"))
ctx.eval("__e4.advance({keepInput:true});")
check("e4: partial advance grades composing (1 ok) + missing 4 errors → accuracy 44.4, finished once", ctx.eval("__e4res.length === 1 && __e4.finished === true && __e4res[0].errorCount === 5 && __e4res[0].accuracy === 44.4"), ctx.eval("JSON.stringify(__e4res[0])"))
# sentence finished with wrong last char: Space-advanceable at end
ctx.eval("""
var __e5input = { value: "" };
var __e5 = new TypingEngine({ input: __e5input, segments: ["가나 다라"], ignoreLeadingSpace: true });
__e5input.value = '가나 '; __e5.handleInput('가나 ', false);
__e5.compositionStart(); __e5input.value = '가나 다'; __e5.updateComposition('가나 다');
""")
check("e5: sentence mid composing (not at end) → canAdvanceWithSpace false", ctx.eval("__e5.canAdvance() === true && __e5.canAdvanceWithSpace() === false"), ctx.eval("JSON.stringify([__e5.canAdvance(), __e5.canAdvanceWithSpace(), __e5.committed, __e5.composing])"))
ctx.eval("__e5input.value = '가나 다X'; __e5.updateComposition('가나 다X');")
check("e5: sentence full with wrong char (not ready) → atEnd + canAdvanceWithSpace true", ctx.eval("__e5.ready === false && __e5.snapshot().atEnd === true && __e5.canAdvanceWithSpace() === true"), ctx.eval("JSON.stringify([__e5.ready, __e5.snapshot().atEnd, __e5.canAdvanceWithSpace()])"))
ctx.eval("__e5.advance({keepInput:true});")
check("e5: advance grades composing wrong char + finishes with errorCount 1, accuracy 80", ctx.eval("__e5.finished === true && __e5.stats.errors === 1 && __e5.stats.correct === 4 && __e5.getAccuracy() === 80"), ctx.eval("JSON.stringify([__e5.finished, __e5.stats.errors, __e5.stats.correct, __e5.getAccuracy()])"))
# missing chars when skipping with Space in word mode: composing partial graded then rest counted as errors
ctx.eval("""
var __e6input = { value: "" };
var __e6res = [];
var __e6 = new TypingEngine({ input: __e6input, segments: ["분리수거", "설거지"], ignoreLeadingSpace: true, onComplete: function (r) { __e6res.push(r); } });
__e6.compositionStart(); __e6input.value = '분리'; __e6.updateComposition('분리');
""")
check("e6: word partial composing → canAdvanceWithSpace true", ctx.eval("__e6.canAdvance() === true && __e6.canAdvanceWithSpace() === true"))
ctx.eval("__e6.advance({keepInput:true});")
check("e6: partial word advance → composing '분리' 2 correct + 2 missing errors (accuracy 50)", ctx.eval("__e6.segIndex === 1 && __e6.stats.correct === 2 && __e6.stats.errors === 2 && __e6.getAccuracy() === 50"), ctx.eval("JSON.stringify([__e6.segIndex, __e6.stats.correct, __e6.stats.errors, __e6.getAccuracy()])"))
ctx.eval("__e6.compositionStart(); __e6input.value = '설거지'; __e6.updateComposition('설거지');")
check("e6: second word ready normally", ctx.eval("__e6.ready === true && __e6.stats.errors === 2"))
ctx.eval("__e6.advance();")
check("e6: final result errorCount 2, accuracy 71.4 (< 100)", ctx.eval("__e6res.length === 1 && __e6res[0].errorCount === 2 && __e6res[0].accuracy === 71.4 && __e6res[0].accuracy < 100"), ctx.eval("JSON.stringify(__e6res[0])"))

# ---------- keyboard: KR/EN detection helpers + labels ----------
check("kb: KEY_ROWS has ko/en labels for KeyQ", ctx.eval("KEY_ROWS[0][0].code === 'KeyQ' && KEY_ROWS[0][0].ko === 'ㅂ' && KEY_ROWS[0][0].en === 'Q'"))
check("kb: KEY_ROWS has LangToggle key", ctx.eval("KEY_ROWS[3].some(function(k){ return k.code === 'LangToggle' && k.toggle === true; })") is True)
check("kb: LANG_BADGE ko/en", ctx.eval("LANG_BADGE.ko + '|' + LANG_BADGE.en") == "[한글]|[ENG]")
check("kb: isHangulText detects hangul jamo/syllable", ctx.eval("isHangulText('한') && isHangulText('ㅎ') && !isHangulText('abc123')") is True)
check("kb: isAsciiLetter", ctx.eval("isAsciiLetter('a') && isAsciiLetter('Z') && !isAsciiLetter('1') && !isAsciiLetter('ㅁ')") is True)
check("kb: detectInputLang en on ASCII letter", ctx.eval("detectInputLang({key:'a', code:'KeyA'})") == "en")
check("kb: detectInputLang ignores ctrl/meta/alt letters", ctx.eval("detectInputLang({key:'c', code:'KeyC', ctrlKey:true}) === null && detectInputLang({key:'c', code:'KeyC', metaKey:true}) === null && detectInputLang({key:'c', code:'KeyC', altKey:true}) === null") is True)
check("kb: detectInputLang ko on hangul key", ctx.eval("detectInputLang({key:'ㅎ', code:'KeyG'})") == "ko")
check("kb: detectInputLang toggle on Lang1/HangulMode/AltRight", ctx.eval("detectInputLang({key:'Process', code:'Lang1'}) === 'toggle' && detectInputLang({key:'Process', code:'HangulMode'}) === 'toggle' && detectInputLang({key:'AltGraph', code:'AltRight', altKey:true}) === 'toggle'") is True)
check("kb: detectLangFromText ko/en/null", ctx.eval("detectLangFromText('한글') + '|' + detectLangFromText('abc') + '|' + detectLangFromText('123 ')") == "ko|en|null")
check("kb: englishCharForCode", ctx.eval("englishCharForCode('KeyQ') === 'q' && englishCharForCode('Enter') === '' && englishCharForCode('KeyM') === 'm'") is True)

# virtual composer: pressChar for English mode
ctx.eval("var __comp2 = createVirtualComposer(); __comp2.pressChar('a'); __comp2.pressChar('b');")
check("composer pressChar appends english letters", ctx.eval("__comp2.getState().text") == "ab", ctx.eval("__comp2.getState().text"))
ctx.eval("__comp2.backspace();")
check("composer backspace after pressChar", ctx.eval("__comp2.getState().text") == "a", ctx.eval("__comp2.getState().text"))

# ---------- keyboard: instant 한/영 toggle events (keydown immediate, keyup fallback, double-toggle guard) ----------
check("kb: isLangToggleEvent codes Lang1/HangulMode/AltRight/KanaMode",
      ctx.eval("isLangToggleEvent({code:'Lang1'}) && isLangToggleEvent({code:'HangulMode'}) && isLangToggleEvent({code:'AltRight'}) && isLangToggleEvent({code:'KanaMode'})") is True)
check("kb: isLangToggleEvent keys HangulMode/KanjiMode",
      ctx.eval("isLangToggleEvent({key:'HangulMode'}) && isLangToggleEvent({key:'KanjiMode'})") is True)
check("kb: isLangToggleEvent Process + keyCode 21 / which 21",
      ctx.eval("isLangToggleEvent({key:'Process', keyCode:21}) && isLangToggleEvent({key:'Process', which:21})") is True)
check("kb: isLangToggleEvent keyCode 229 + code AltRight",
      ctx.eval("isLangToggleEvent({code:'AltRight', keyCode:229})") is True)
check("kb: isLangToggleEvent rejects ordinary keys / Process without 21",
      ctx.eval("!isLangToggleEvent({code:'KeyA', key:'a'}) && !isLangToggleEvent({key:'Process', keyCode:13}) && !isLangToggleEvent({key:'Enter', code:'Enter'}) && !isLangToggleEvent(null)") is True)
check("kb: detectInputLang toggle on all variants",
      ctx.eval("detectInputLang({code:'KanaMode'}) === 'toggle' && detectInputLang({key:'HangulMode'}) === 'toggle' && detectInputLang({key:'KanjiMode'}) === 'toggle' && detectInputLang({key:'Process', keyCode:21}) === 'toggle' && detectInputLang({code:'AltRight', keyCode:229}) === 'toggle'") is True)

ctx.eval("""
globalThis.setTimeout = function () { return 0; };
globalThis.clearTimeout = function () {};
globalThis.__mkEl = function (tag) {
  var el = {
    tagName: String(tag || 'div').toUpperCase(), children: [], dataset: {}, _attrs: {}, _cls: {}, _h: {},
    textContent: "", innerHTML: "", offsetWidth: 100,
    classList: {
      add: function (c) { el._cls[c] = true; },
      remove: function (c) { delete el._cls[c]; },
      contains: function (c) { return !!el._cls[c]; },
      toggle: function (c, f) { if (f === undefined) f = !el._cls[c]; if (f) el._cls[c] = true; else delete el._cls[c]; return !!f; }
    },
    addEventListener: function (t, fn) { (el._h[t] = el._h[t] || []).push(fn); },
    appendChild: function (c) { el.children.push(c); return c; },
    setAttribute: function (k, v) { el._attrs[k] = String(v); },
    getAttribute: function (k) { return Object.prototype.hasOwnProperty.call(el._attrs, k) ? el._attrs[k] : null; }
  };
  return el;
};
globalThis.document = { createElement: function (tag) { return __mkEl(tag); } };
var __kbRows = __mkEl('div');
var __kbWrap = __mkEl('div');
var __kbBtn = __mkEl('button');
var __kbBadge = __mkEl('span');
var __kb = createKeyboard({ rowsEl: __kbRows, wrapEl: __kbWrap, toggleBtn: __kbBtn, badgeEl: __kbBadge });
""")
ctx.eval("__NOW = 100000;")
ctx.eval("__kb.handleKeyEvent({code:'Lang1', key:'Process', keyCode:21}, 'down');")
check("kb ui: Lang1 keydown toggles immediately to en ([ENG], data-input-lang, Q keycap)",
      ctx.eval("__kb.getLang() === 'en' && __kbBadge.textContent === '[ENG]' && __kbWrap.getAttribute('data-input-lang') === 'en' && __kbRows.children[0].children[0].textContent === 'Q'") is True,
      str(ctx.eval("__kb.getLang() + '|' + __kbBadge.textContent + '|' + __kbWrap.getAttribute('data-input-lang')")))
ctx.eval("__NOW = 100060; __kb.handleKeyEvent({code:'Lang1', key:'Process', keyCode:21}, 'up');")
check("kb ui: matching keyup after keydown does not double-toggle (stays en)", ctx.eval("__kb.getLang()") == "en", str(ctx.eval("__kb.getLang()")))
ctx.eval("__NOW = 105000; __kb.handleKeyEvent({code:'HangulMode', key:'Process', keyCode:21}, 'up');")
check("kb ui: keyup-only fallback toggles en→ko when keydown suppressed", ctx.eval("__kb.getLang() === 'ko' && __kbBadge.textContent === '[한글]' && __kbRows.children[0].children[0].textContent === 'ㅂ'") is True, str(ctx.eval("__kb.getLang()")))
ctx.eval("__NOW = 105030; __kb.handleKeyEvent({code:'HangulMode', key:'Process', keyCode:21}, 'up');")
check("kb ui: duplicate keyup within guard ignored (stays ko)", ctx.eval("__kb.getLang()") == "ko", str(ctx.eval("__kb.getLang()")))
ctx.eval("__NOW = 110000; __kb.handleKeyEvent({code:'AltRight', key:'AltGraph', altKey:true}, 'down'); __kb.handleKeyEvent({code:'AltRight', key:'AltGraph', altKey:true}, 'up');")
check("kb ui: AltRight keydown+keyup toggles exactly once (ko→en)", ctx.eval("__kb.getLang()") == "en", str(ctx.eval("__kb.getLang()")))
ctx.eval("__NOW = 115000; __kb.handleKeyEvent({code:'KanaMode'}, 'up');")
check("kb ui: keyup-only KanaMode toggles en→ko", ctx.eval("__kb.getLang()") == "ko", str(ctx.eval("__kb.getLang()")))
ctx.eval("__NOW = 120000; __kb.handleKeyEvent({code:'Lang1', key:'Process', repeat:true}, 'down');")
check("kb ui: repeat keydown ignored", ctx.eval("__kb.getLang()") == "ko", str(ctx.eval("__kb.getLang()")))

# ---------- Round 5: stressWords.json extended schema (specials · bosses · quips · fever) ----------
SW = json.loads((ROOT / "data" / "stressWords.json").read_text(encoding="utf-8"))
check("sw: deckId stress-defense + 4 categories", SW.get("deckId") == "stress-defense" and len(SW.get("categories", [])) == 4)
spec_by_type = {s.get("type"): s for s in SW.get("specials", [])}
check("sw: 3 special items 칼퇴(slow) · 연차(nuke) · 보너스(heal) with icons",
      set(spec_by_type.keys()) == {"slow", "nuke", "heal"} and spec_by_type["slow"]["word"] == "칼퇴" and spec_by_type["nuke"]["word"] == "연차" and spec_by_type["heal"]["word"] == "보너스"
      and all(s.get("icon") for s in spec_by_type.values()),
      str(list(spec_by_type.keys())))
check("sw: 칼퇴 slow = 35% speed for 5s", spec_by_type["slow"].get("speedFactor") == 0.35 and spec_by_type["slow"].get("durationMs") == 5000)
check("sw: 보너스 heal = +1 life, -15%p stress", spec_by_type["heal"].get("heal") == 1 and spec_by_type["heal"].get("stressDrop") == 15)
check("sw: 연차 nuke = stress per word 5", spec_by_type["nuke"].get("stressPerWord") == 5)
check("sw: 5 boss words incl. 연말정산/전사장애/총체적난국/감사실사/긴급패치",
      SW.get("bosses") == ["연말정산", "전사장애", "총체적난국", "감사실사", "긴급패치"], str(SW.get("bosses")))
quire = {"야근": "야근? 오늘 안 해!", "카드값": "카드값 일단 봉인!", "층간소음": "층간소음? 내가 졌다…", "허리통증": "허리는 소중하니까", "대출이자": "이자야 그만 좀…", "회식": "오늘은 집밥!", "수정요청": "최종_진짜최종_v9!", "시험기간": "아빠도 몰라…"}
check("sw: quips contain the 8 requested inner-voice lines", all(SW.get("quips", {}).get(k) == v for k, v in quire.items()), str({k: SW.get("quips", {}).get(k) for k in quire}))
check("sw: quipFallback pool has the 4 generic lines", SW.get("quipFallback") == ["휴, 하나 날렸다!", "속이 다 시원하네!", "오늘도 버틴다!", "멘탈 방어 성공!"], str(SW.get("quipFallback")))
fc = SW.get("fever", {})
check("sw: fever config threshold 5, 6s, x3", fc.get("threshold") == 5 and fc.get("durationMs") == 6000 and fc.get("multiplier") == 3 and fc.get("maxMs", 0) >= fc.get("durationMs", 0), str(fc))

# ---------- Round 5: sound.js procedural SFX for items / boss / fever (no AudioContext → silent, no throw) ----------
check("sound: new SFX exports are functions",
      ctx.eval("typeof playSpecial === 'function' && typeof playBossHit === 'function' && typeof playBossDown === 'function' && typeof playFever === 'function'") is True)
ctx.eval("setSoundMode('off'); playSpecial('slow'); playSpecial('nuke'); playSpecial('heal'); playBossHit(); playBossDown(); playFever(); playBurst(2, true);")
check("sound: SFX in off mode return silently", True)
ctx.eval("setSoundMode('thock'); playSpecial('slow'); playSpecial('nuke'); playSpecial('heal'); playSpecial('unknown'); playBossHit(); playBossDown(); playFever(); playBurst(0, false); playBurst(2, true);")
check("sound: SFX with no AudioContext are safe no-ops", True)

# ---------- 003-3: sentences.json category split metadata ----------
SENT = json.loads((ROOT / "data" / "sentences.json").read_text(encoding="utf-8"))
cats = SENT.get("categories", [])
check("sentences: splitRule deckIdPattern dad-daily-<slug>", SENT.get("splitRule", {}).get("deckIdPattern") == "dad-daily-<slug>", str(SENT.get("splitRule")))
check("sentences: 6 categories from item categories", [c.get("category") for c in cats] == ["육아", "회사", "가계", "집안일", "건강", "일상"] and len(cats) == 6, str([c.get("category") for c in cats]))
check("sentences: category slugs unique + build dad-daily-<slug>", len(set(c.get("slug") for c in cats)) == 6 and all(c.get("slug") and c.get("title") for c in cats) and ["dad-daily-" + c["slug"] for c in cats] == ["dad-daily-parenting", "dad-daily-work", "dad-daily-money", "dad-daily-chores", "dad-daily-health", "dad-daily-daily"])
counts = {c["category"]: sum(1 for it in SENT["items"] if it.get("category") == c["category"]) for c in cats}
check("sentences: every category has 2~5 items and totals 15", sum(counts.values()) == 15 and len(SENT["items"]) == 15 and all(2 <= n <= 5 for n in counts.values()), str(counts))
check("sentences: legacy deckId dad-daily kept + items categories all covered", SENT.get("deckId") == "dad-daily" and set(it.get("category") for it in SENT["items"]) == set(c["category"] for c in cats))

# ---------- 003-4: 아이 입장 잔소리 타파 덱 + 멘탈 방어전 역할 분리 데이터 ----------
KID_REQ_WORDS = "방치워라 숙제했니 게임그만 손씻어라 일찍자라 밥먹어라 양치해라 휴대폰놔 공부해야지 제때가라 알겠다고요 이따가요 딱한판만 오분만더 진짜끝남 벌써치움".split()
KID_REQ_SENTS = ["엄마, 방금 치우려고 일어났어요.", "게임 한 판만 딱 더 하고 끌게요!", "숙제 하려고 연필 딱 잡았거든요?",
                 "오 분만 더 있다가 씻으면 안 돼요?", "알겠어요, 알겠다고요, 진짜 알겠어요!",
                 "제 방은 제 방식대로 정리가 된 거예요.", "학원 가기 전에 숨 좀 돌리고 싶어요.", "방학인데 왜 평일보다 더 바쁜 거죠?"]
WORDS4 = json.loads((ROOT / "data" / "words.json").read_text(encoding="utf-8"))
kid_word_deck = next((d for d in WORDS4.get("decks", []) if d.get("deckId") == "kid-nagging"), None)
check("003-4 words: classic 4 decks unchanged (home/work/market/school)",
      [d.get("deckId") for d in WORDS4["decks"][:4]] == ["home", "work", "market", "school"], str([d.get("deckId") for d in WORDS4["decks"]]))
check("003-4 words: kid-nagging deck exists with 20~24 unique words",
      kid_word_deck is not None and 20 <= len(kid_word_deck["items"]) <= 24 and len(set(kid_word_deck["items"])) == len(kid_word_deck["items"]),
      str(kid_word_deck and len(kid_word_deck["items"])))
check("003-4 words: kid-nagging includes all 16 requested words",
      kid_word_deck is not None and all(w in kid_word_deck["items"] for w in KID_REQ_WORDS),
      str([w for w in KID_REQ_WORDS if not kid_word_deck or w not in kid_word_deck["items"]]))
check("003-4 words: kid-nagging deckId unique + emoji/title present",
      len([d for d in WORDS4["decks"] if d.get("deckId") == "kid-nagging"]) == 1 and kid_word_deck.get("title") and kid_word_deck.get("emoji"))

SENT4 = json.loads((ROOT / "data" / "sentences.json").read_text(encoding="utf-8"))
kid_sent_deck = next((d for d in SENT4.get("additionalDecks", []) if d.get("deckId") == "kid-nagging"), None)
check("003-4 sentences: base dad-daily untouched + additionalDecks has kid-nagging",
      SENT4.get("deckId") == "dad-daily" and len(SENT4.get("items", [])) == 15 and kid_sent_deck is not None,
      str([d.get("deckId") for d in SENT4.get("additionalDecks", [])]))
kcat = kid_sent_deck.get("categories", []) if kid_sent_deck else []
check("003-4 sentences: kid splitRule kid-nagging-<slug> + 3 categories",
      kid_sent_deck is not None and kid_sent_deck.get("splitRule", {}).get("deckIdPattern") == "kid-nagging-<slug>"
      and [c.get("slug") for c in kcat] == ["counter", "school", "vacation"],
      str(kid_sent_deck and kid_sent_deck.get("splitRule")))
kitems = kid_sent_deck["items"] if kid_sent_deck else []
check("003-4 sentences: kid-nagging has 12~15 unique sentences incl. all 8 requested",
      12 <= len(kitems) <= 15 and len(set(i["text"] for i in kitems)) == len(kitems) and all(t in [i["text"] for i in kitems] for t in KID_REQ_SENTS),
      str(len(kitems)))
kcounts = {c["category"]: sum(1 for it in kitems if it.get("category") == c["category"]) for c in kcat}
check("003-4 sentences: every kid category has 5 sentences, all covered",
      all(n == 5 for n in kcounts.values()) and set(it.get("category") for it in kitems) == set(c["category"] for c in kcat), str(kcounts))
check("003-4 sentences: kid item ids kid-01.. + deckId doesn't collide with dad-daily*",
      all(it["id"].startswith("kid-") for it in kitems) and kid_sent_deck.get("deckId") == "kid-nagging" and not kid_sent_deck.get("deckId", "").startswith("dad-daily"))

SW4 = json.loads((ROOT / "data" / "stressWords.json").read_text(encoding="utf-8"))
roles = SW4.get("roles", {})
kid_role = roles.get("kid", {})
kid_pool = [w for c in kid_role.get("categories", []) for w in c.get("words", [])]
dad_pool = [w for c in SW4.get("categories", []) for w in c.get("words", [])]
check("003-4 stress: dad default top-level pool (31 words) untouched and role dad metadata present",
      len(dad_pool) == 31 and roles.get("dad", {}).get("deckId") == "stress-defense", str([len(dad_pool), roles.get("dad")]))
check("003-4 stress: kid role deckId stress-defense-kid + 4 categories, 30~40 words, no overlap with dad pool",
      kid_role.get("deckId") == "stress-defense-kid" and len(kid_role.get("categories", [])) == 4 and 30 <= len(kid_pool) <= 40
      and len(set(kid_pool)) == len(kid_pool) and not (set(kid_pool) & set(dad_pool)), str(len(kid_pool)))
check("003-4 stress: kid pool includes all 16 requested words", all(w in kid_pool for w in KID_REQ_WORDS), str([w for w in KID_REQ_WORDS if w not in kid_pool]))
krole_spec = {s.get("type"): s for s in kid_role.get("specials", [])}
check("003-4 stress: kid specials 3 types (휴강 slow / 자유시간 nuke / 용돈인상 heal) with same effects",
      set(krole_spec.keys()) == {"slow", "nuke", "heal"} and krole_spec["slow"].get("word") == "휴강" and krole_spec["slow"].get("icon") == "❄"
      and krole_spec["slow"].get("durationMs") == 5000 and krole_spec["slow"].get("speedFactor") == 0.35
      and krole_spec["nuke"].get("word") == "자유시간" and krole_spec["nuke"].get("stressPerWord") == 5
      and krole_spec["heal"].get("word") == "용돈인상" and krole_spec["heal"].get("heal") == 1 and krole_spec["heal"].get("stressDrop") == 15,
      str(krole_spec))
check("003-4 stress: kid bosses 4~5 (시험기간/성적표발표/방학숙제폭탄/학부모상담/휴대폰압수)",
      kid_role.get("bosses") == ["시험기간", "성적표발표", "방학숙제폭탄", "학부모상담", "휴대폰압수"], str(kid_role.get("bosses")))
check("003-4 stress: kid quips 12+ entries incl. requested examples + fallback pool",
      isinstance(kid_role.get("quips"), dict) and len(kid_role.get("quips", {})) >= 12
      and kid_role["quips"].get("방치워라") == "방금 잡았는데…" and kid_role["quips"].get("딱한판만") == "딱 한 판만요 진짜…"
      and "나도 사정이 있다고요!" in kid_role.get("quipFallback", []), str(len(kid_role.get("quips", {}))))
check("003-4 stress: kid UI texts (title/badge/status/clear/over) present and distinct from dad",
      all(kid_role.get(k) for k in ["badge", "statusText", "introTitle", "introDesc", "clearedTitle", "overTitle"])
      and "자녀" in kid_role.get("introTitle", "") and "휴강" in kid_role.get("introDesc", "")
      and kid_role.get("clearedTitle") != roles.get("dad", {}).get("clearedTitle") and kid_role.get("overTitle") != roles.get("dad", {}).get("overTitle"))
check("003-4 stress: shared fever config stays at top-level", (SW4.get("fever") or {}).get("threshold") == 5 and (SW4.get("fever") or {}).get("multiplier") == 3)

# ---------- 003-4: settings.mentalRole (default dad / kid persist / invalid fallback) ----------
ctx.eval("localStorage.clear();")
check("storage: default mentalRole is dad", ctx.eval("loadSettings().mentalRole") == "dad", str(ctx.eval("loadSettings().mentalRole")))
ctx.eval("saveSettings({mentalRole: 'kid'});")
check("storage: mentalRole kid saved + reloaded", ctx.eval("loadSettings().mentalRole") == "kid" and json.loads(ctx.eval("localStorage.getItem('jpt.settings')"))["mentalRole"] == "kid")
ctx.eval("localStorage.setItem('jpt.settings', JSON.stringify({mentalRole: 'alien'}));")
check("storage: unknown mentalRole falls back to dad", ctx.eval("loadSettings().mentalRole") == "dad", str(ctx.eval("loadSettings().mentalRole")))
ctx.eval("localStorage.clear();")

# ---------- 003-3: new key sounds (bogeul/ppyong/tongtong/ttalkkak) ----------
NEW_SOUNDS = ["bogeul", "ppyong", "tongtong", "ttalkkak"]
check("sound: SOUND_MODES has 8 modes incl. 4 new", json.loads(ctx.eval("JSON.stringify(SOUND_MODES)")) == ["off", "thock", "clicky", "typewriter"] + NEW_SOUNDS)
check("storage: VALID_SOUNDS matches SOUND_MODES", ctx.eval("JSON.stringify(VALID_SOUNDS)") == ctx.eval("JSON.stringify(SOUND_MODES)"))
for nm in NEW_SOUNDS:
    check("sound: setSoundMode accepts " + nm, ctx.eval("setSoundMode(%s)" % json.dumps(nm)) == nm)
check("sound: unknown mode rejected (keeps previous)", ctx.eval("setSoundMode('nope')") == "ttalkkak")
for nm in NEW_SOUNDS:
    ctx.eval("localStorage.clear(); localStorage.setItem('jpt.settings', JSON.stringify({sound: %s}));" % json.dumps(nm))
    check("storage: loadSettings keeps sound " + nm, ctx.eval("loadSettings().sound") == nm)
ctx.eval("localStorage.clear(); localStorage.setItem('jpt.settings', JSON.stringify({sound: 'bogus'}));")
check("storage: unknown saved sound falls back to thock", ctx.eval("loadSettings().sound") == "thock")

# fake AudioContext to inspect synthesized frequencies
def install_fake_audio():
    ctx.eval(r"""
    globalThis.__osc = [];
    globalThis.__noise = 0;
    function __chain(node) { node.connect = function () { return node; }; return node; }
    globalThis.__FakeCtx = function () {
      this.currentTime = 0; this.sampleRate = 44100; this.state = 'running'; this.destination = __chain({});
      var self = this;
      this.createOscillator = function () {
        var o = { type: '', f0: 0, f1: 0, started: 0 };
        o.frequency = { setValueAtTime: function (v) { o.f0 = v; }, exponentialRampToValueAtTime: function (v) { o.f1 = v; } };
        o.gain = null;
        o.connect = function () { return __chain({ connect: function () { return self.destination; } }); };
        o.start = function () { o.started++; };
        o.stop = function () {};
        __osc.push(o);
        return o;
      };
      this.createGain = function () {
        return __chain({ gain: { setValueAtTime: function () {}, exponentialRampToValueAtTime: function () {} } });
      };
      this.createBuffer = function (ch, len) {
        var arr = []; for (var i = 0; i < len; i++) arr.push(0);
        return { getChannelData: function () { return arr; } };
      };
      this.createBufferSource = function () {
        return __chain({ buffer: null, start: function () { __noise++; } });
      };
      this.createBiquadFilter = function () {
        return __chain({ type: '', frequency: { value: 0 }, Q: { value: 0 } });
      };
    };
    globalThis.AudioContext = __FakeCtx;
    """)

install_fake_audio()
ctx.eval("Math.random = function(){ return 0.5; };")  # jitter = 1.0 exactly
ctx.eval("setSoundMode('bogeul'); __osc = []; __noise = 0; playKey('KeyA');")
oscs = json.loads(ctx.eval("JSON.stringify(__osc)"))
check("sound bogeul: 2 rising bubble tones (320→720, 420→900)", len(oscs) == 2 and all(o["type"] == "sine" for o in oscs) and abs(oscs[0]["f0"] - 320) < 1e-6 and abs(oscs[0]["f1"] - 720) < 1e-6 and abs(oscs[1]["f0"] - 420) < 1e-6 and abs(oscs[1]["f1"] - 900) < 1e-6, str(oscs))
ctx.eval("setSoundMode('ppyong'); __osc = []; __noise = 0; playKey('KeyA');")
oscs = json.loads(ctx.eval("JSON.stringify(__osc)"))
check("sound ppyong: 2 triangle pop chirps (700→1500, 900→1800)", len(oscs) == 2 and all(o["type"] == "triangle" for o in oscs) and abs(oscs[0]["f0"] - 700) < 1e-6 and abs(oscs[0]["f1"] - 1500) < 1e-6 and abs(oscs[1]["f0"] - 900) < 1e-6 and abs(oscs[1]["f1"] - 1800) < 1e-6, str(oscs))
ctx.eval("setSoundMode('tongtong'); __osc = []; __noise = 0; playKey('KeyA');")
oscs = json.loads(ctx.eval("JSON.stringify(__osc)"))
check("sound tongtong: low ~240Hz decay + noise (lowpass)", len(oscs) == 2 and abs(oscs[0]["f0"] - 240) < 1e-6 and oscs[0]["f1"] < oscs[0]["f0"] and ctx.eval("__noise") == 1, str(oscs))
ctx.eval("setSoundMode('ttalkkak'); __osc = []; __noise = 0; playKey('KeyA');")
oscs = json.loads(ctx.eval("JSON.stringify(__osc)"))
check("sound ttalkkak: noise bursts + high tick", ctx.eval("__noise") == 2 and len(oscs) == 1 and oscs[0]["f0"] > 1500, str(oscs) + " noise=" + str(ctx.eval("__noise")))
# jitter ±3% per key: with random sweep 0..1, base 240 stays within 232.8..247.2 and varies
ctx.eval("setSoundMode('tongtong'); Math.random = (function(){ var i = 0; return function(){ i = (i * 7 + 13) % 29; return i / 29; }; })();")
vals = []
for _ in range(12):
    ctx.eval("__osc = []; playKey('KeyA');")
    vals.append(json.loads(ctx.eval("JSON.stringify(__osc)"))[0]["f0"])
check("sound: per-key pitch jitter stays within ±3% and varies", all(240 * 0.97 - 1e-6 <= v <= 240 * 1.03 + 1e-6 for v in vals) and len(set(round(v, 4) for v in vals)) > 1, str(vals[:6]))
ctx.eval("setSoundMode('off'); __osc = []; playKey('KeyA');")
check("sound: off mode still silent (no oscillators)", len(json.loads(ctx.eval("JSON.stringify(__osc)"))) == 0)
ctx.eval("setSoundMode('thock');")

# ---------- 003-5: 멘탈 방어전 스테이지 데이터 · 설정 · 기록 ----------
SW5L = json.loads((ROOT / "data" / "stressWords.json").read_text(encoding="utf-8"))
dad_good = SW5L.get("goodWords", [])
kkid_good = SW5L.get("roles", {}).get("kid", {}).get("goodWords", [])
dad_spec = [s.get("word") for s in SW5L.get("specials", [])]
kkid_spec = [s.get("word") for s in SW5L.get("roles", {}).get("kid", {}).get("specials", [])]
check("003-5 goodWords: dad 4~6 good trap words incl. examples",
      4 <= len(dad_good) <= 6 and all(isinstance(w, str) and len(w) >= 2 for w in dad_good)
      and all(w in dad_good for w in ["월급날", "칭찬", "조기퇴근"]),
      str(dad_good))
check("003-5 goodWords: kid 4~6 good trap words incl. examples",
      4 <= len(kkid_good) <= 6 and all(isinstance(w, str) and len(w) >= 2 for w in kkid_good)
      and all(w in kkid_good for w in ["칭찬받음", "만점", "치킨당첨"]),
      str(kkid_good))
check("003-5 goodWords: never collide with specials / boss / pool words (dad and kid)",
      not (set(dad_good) & set(dad_spec)) and not (set(kkid_good) & set(kkid_spec))
      and not (set(dad_good) & set(dad_pool)) and not (set(kkid_good) & set(kid_pool))
      and not (set(dad_good) & set(kkid_good)),
      str([set(dad_good) & set(dad_spec), set(kkid_good) & set(kkid_spec)]))
check("003-5 goodWords: kid good words not in dad good words and vice versa",
      not (set(dad_good) & set(kkid_good)))

ctx.eval("localStorage.clear();")
ST_DEF = json.loads(ctx.eval("JSON.stringify(loadSettings())"))
check("003-5 stage settings default: lv1 selected, unlocked 1 for both roles",
      ST_DEF["mentalStage"] == {"dad": "lv1", "kid": "lv1"} and ST_DEF["mentalUnlocked"] == {"dad": 1, "kid": 1},
      str([ST_DEF.get("mentalStage"), ST_DEF.get("mentalUnlocked")]))
check("003-5 MENTAL_STAGE_IDS order lv1..lv5,endless + levels map",
      json.loads(ctx.eval("JSON.stringify(MENTAL_STAGE_IDS)")) == ["lv1", "lv2", "lv3", "lv4", "lv5", "endless"]
      and ctx.eval("stageUnlockLevel('endless')") == 6 and ctx.eval("stageUnlockLevel('lv5')") == 5 and ctx.eval("stageUnlockLevel('bogus')") == 1)
check("003-5 normalizeMentalStage falls back to lv1",
      ctx.eval("normalizeMentalStage('lv3')") == "lv3" and ctx.eval("normalizeMentalStage('nope')") == "lv1")
check("003-5 mentalDeckId: Lv.1 legacy ids · lv2~lv5,endless separated (dad/kid)",
      ctx.eval("mentalDeckId('dad','lv1')") == "stress-defense" and ctx.eval("mentalDeckId('kid','lv1')") == "stress-defense-kid"
      and ctx.eval("mentalDeckId('dad','lv2')") == "stress-defense-lv2" and ctx.eval("mentalDeckId('dad','lv5')") == "stress-defense-lv5"
      and ctx.eval("mentalDeckId('dad','endless')") == "stress-defense-endless"
      and ctx.eval("mentalDeckId('kid','lv3')") == "stress-defense-kid-lv3" and ctx.eval("mentalDeckId('kid','endless')") == "stress-defense-kid-endless")
check("003-5 nextMentalStage: lv1→lv2 … lv4→lv5, lv5→endless, endless→null",
      ctx.eval("nextMentalStage('lv1')") == "lv2" and ctx.eval("nextMentalStage('lv4')") == "lv5"
      and ctx.eval("nextMentalStage('lv5')") == "endless" and ctx.eval("nextMentalStage('endless')") is None)
check("003-5 unlock: Lv.1 only at start, lv2 locked for dad and kid",
      ctx.eval("isMentalStageUnlocked(loadSettings(),'dad','lv1')") is True and ctx.eval("isMentalStageUnlocked(loadSettings(),'dad','lv2')") is False
      and ctx.eval("isMentalStageUnlocked(loadSettings(),'kid','endless')") is False)
ctx.eval("recordMentalStageClear('dad','lv1');")
check("003-5 unlock: clear lv1 → dad unlocked 2, kid still 1",
      ctx.eval("loadSettings().mentalUnlocked.dad") == 2 and ctx.eval("loadSettings().mentalUnlocked.kid") == 1)
ctx.eval("recordMentalStageClear('dad','lv2'); recordMentalStageClear('dad','lv3'); recordMentalStageClear('dad','lv4'); recordMentalStageClear('dad','lv5');")
check("003-5 unlock: clear lv2..lv5 → dad unlocked 6 (endless opens)",
      ctx.eval("loadSettings().mentalUnlocked.dad") == 6 and ctx.eval("isMentalStageUnlocked(loadSettings(),'dad','endless')") is True)
ctx.eval("recordMentalStageClear('dad','endless');")
check("003-5 unlock: endless clear does not exceed max 6", ctx.eval("loadSettings().mentalUnlocked.dad") == 6)
ctx.eval("localStorage.setItem('jpt.settings', JSON.stringify({mentalUnlocked:{dad:1,kid:1}, mentalStage:{dad:'lv4', kid:'endless'}}));")
check("003-5 settings sanitize: locked selected stage falls back to lv1",
      ctx.eval("loadSettings().mentalStage.dad") == "lv1" and ctx.eval("loadSettings().mentalStage.kid") == "lv1")
ctx.eval("localStorage.setItem('jpt.settings', JSON.stringify({mentalUnlocked:{dad:99,kid:-3}, mentalStage:{dad:'endless', kid:'wat'}}));")
SAN = json.loads(ctx.eval("JSON.stringify(loadSettings())"))
check("003-5 settings sanitize: unlocked clamped to 1..6, bad stage → lv1",
      SAN["mentalUnlocked"] == {"dad": 6, "kid": 1} and SAN["mentalStage"]["kid"] == "lv1" and SAN["mentalStage"]["dad"] == "endless",
      str([SAN["mentalUnlocked"], SAN["mentalStage"]]))
ctx.eval("localStorage.clear();")
ctx.eval("""
  addRecord({ mode: 'mental', deckId: 'stress-defense-lv3', stage: 'lv3', cpm: 100, accuracy: 90, errorCount: 1,
    destroyed: 18, badge: '잔소리 방어 Lv.3', wave: 1, score: 1200, timestamp: 1700000100000 });
  addRecord({ mode: 'mental', deckId: 'stress-defense-endless', stage: 'endless', cpm: 120, accuracy: 95, errorCount: 0,
    destroyed: 44, wave: 3, score: 3300, timestamp: 1700000200000 });
""")
RECS5 = json.loads(ctx.eval("JSON.stringify(loadRecords())"))
check("003-5 addRecord: stage/destroyed/badge/wave fields persisted",
      RECS5[0].get("stage") == "lv3" and RECS5[0].get("destroyed") == 18 and RECS5[0].get("badge") == "잔소리 방어 Lv.3"
      and RECS5[1].get("stage") == "endless" and RECS5[1].get("wave") == 3 and RECS5[1].get("destroyed") == 44,
      str(RECS5)[:300])
check("003-5 addRecord: non-mental record has no stage field",
      ctx.eval("addRecord({mode:'word', deckId:'home', cpm:10, accuracy:100, errorCount:0, timestamp:1700000300000}); loadRecords().slice(-1)[0].stage === undefined") is True)
ctx.eval("localStorage.clear();")

# ---------- 003-5: 인증 카드 닉네임 설정 ----------
check("003-5 cert: default settings.certNickname is empty string", json.loads(ctx.eval("JSON.stringify(loadSettings())")).get("certNickname") == "")
ctx.eval("localStorage.setItem('jpt.settings', JSON.stringify({certNickname: '  아빠   아들  '}));")
check("003-5 cert: certNickname whitespace collapsed/trimmed on load", ctx.eval("loadSettings().certNickname") == "아빠 아들", str(ctx.eval("loadSettings().certNickname")))
ctx.eval("localStorage.setItem('jpt.settings', JSON.stringify({certNickname: '12345678901234567890'}));")
check("003-5 cert: certNickname truncated to 12 chars on load", ctx.eval("loadSettings().certNickname") == "123456789012", str(ctx.eval("loadSettings().certNickname")))
ctx.eval("localStorage.setItem('jpt.settings', JSON.stringify({certNickname: 12345}));")
check("003-5 cert: non-string certNickname ignored (falls back to empty)", ctx.eval("loadSettings().certNickname") == "")
ctx.eval("localStorage.clear();")
ctx.eval("saveSettings({ certNickname: '아산아빠' });")
check("003-5 cert: saveSettings persists certNickname", ctx.eval("loadSettings().certNickname") == "아산아빠" and json.loads(ctx.eval("localStorage.getItem('jpt.settings')")).get("certNickname") == "아산아빠")
ctx.eval("localStorage.clear();")

# ---------- 003-6: 인트로 한 줄 안내 · 스테이지 한 줄 힌트 ----------
SW6L = json.loads((ROOT / "data" / "stressWords.json").read_text(encoding="utf-8"))
for r6 in ["dad", "kid"]:
    lead6 = SW6L.get("roles", {}).get(r6, {}).get("introLead", "")
    check("003-6 role introLead (%s): non-empty one-liner (<= 70 chars, no newline)" % r6,
          isinstance(lead6, str) and 10 <= len(lead6) <= 70 and "\n" not in lead6 and "단계를 골라" in lead6, lead6)
check("003-6 role introLead: dad mentions 스트레스 · kid mentions 잔소리 (role-specific)",
      "스트레스" in SW6L["roles"]["dad"]["introLead"] and "잔소리" in SW6L["roles"]["kid"]["introLead"])
check("003-6 role introDesc kept for ? 규칙 panel (long detail not deleted)",
      len(SW6L["roles"]["dad"].get("introDesc", "")) > 80 and len(SW6L["roles"]["kid"].get("introDesc", "")) > 80)
ctx_md = quickjs.Context()
ctx_md.eval(module_to_script(ROOT / "js" / "mentalDefense.js"))
ST6 = json.loads(ctx_md.eval("JSON.stringify(getMentalStages().map(function(s){return {id:s.id,label:s.label,hint:s.hint||''};}))"))
check("003-6 stage hints: 6 stages all carry a one-line hint",
      [s["id"] for s in ST6] == ["lv1", "lv2", "lv3", "lv4", "lv5", "endless"]
      and all(isinstance(s["hint"], str) and len(s["hint"]) >= 8 and "\n" not in s["hint"] for s in ST6),
      str([s["hint"] for s in ST6]))
check("003-6 stage hints: Lv.1 기본 속도로 몸풀기 · Lv.3 일부 글자가 가려져요",
      ST6[0]["hint"] == "Lv.1 · 기본 속도로 몸풀기" and ST6[2]["hint"] == "Lv.3 · 일부 글자가 가려져요")
check("003-6 getMentalStageHint: returns stage hint and falls back to Lv.1 for unknown id",
      ctx_md.eval("getMentalStageHint('lv3')") == "Lv.3 · 일부 글자가 가려져요"
      and ctx_md.eval("getMentalStageHint('bogus')") == "Lv.1 · 기본 속도로 몸풀기")

# summary
fails = [r for r in results if not r[1]]
print("\nTOTAL", len(results), "PASS", len(results) - len(fails), "FAIL", len(fails))
sys.exit(1 if fails else 0)
