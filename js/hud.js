// hud.js — 지표 HUD 2종 (사용자 선택형)
//  · 심플: 4칸 숫자 카드 (타수 · 정확도 · 오타 · 콤보)
//  · 🏎️ 게이지: 자동차 속도계(반원 SVG 아날로그 바늘 + 그라디언트 호, 0–700 CPM)
//      구간: 워밍업(0–179) → 안정 크루즈(180–379) → 고속 주행(380–519, 앰버 글로우) → 🔥 레드존(520+, 붉은 펄스)
//      보조 바: 정확도 · 콤보 부스터(50) · 오타 경고

export const GAUGE_MAX = 700;
const ARC_LENGTH = 289; // 반원 호 길이 (r=92 → π·92 ≈ 289)

export function zoneFor(cpm) {
  if (cpm >= 520) return { id: "red", label: "CPM · 🔥 레드존 풀악셀!" };
  if (cpm >= 380) return { id: "mid", label: "CPM · ⚡ 고속 주행 중" };
  if (cpm >= 180) return { id: "cruise", label: "CPM · 안정 크루즈" };
  return { id: "warm", label: "CPM · 워밍업" };
}

function clamp(v, min, max) {
  return Math.max(min, Math.min(max, v));
}

export function createHud(doc) {
  const d = doc || globalThis.document;
  const $ = function (id) { return d.getElementById(id); };

  const hudSimple = $("hudSimple");
  const hudGauge = $("hudGauge");
  const els = {
    sCpm: $("sCpm"),
    sAcc: $("sAcc"),
    sErr: $("sErr"),
    sCombo: $("sCombo"),
    speedNeedle: $("speedNeedle"),
    speedArc: $("speedArc"),
    gCpm: $("gCpm"),
    gZone: $("gZone"),
    gAccText: $("gAccText"),
    gAccBar: $("gAccBar"),
    gComboText: $("gComboText"),
    gComboBar: $("gComboBar"),
    gErrText: $("gErrText"),
    gErrBar: $("gErrBar")
  };

  function setStyle(style) {
    const isSimple = style === "simple";
    if (hudSimple) hudSimple.hidden = !isSimple;
    if (hudGauge) hudGauge.hidden = isSimple;
  }

  function update(state) {
    const st = state || {};
    const cpm = Math.max(0, Math.round(Number(st.cpm) || 0));
    const accuracy = clamp(Number(st.accuracy) || 0, 0, 100);
    const errors = Math.max(0, Math.round(Number(st.errors) || 0));
    const combo = Math.max(0, Math.round(Number(st.combo) || 0));

    if (els.sCpm) els.sCpm.textContent = String(cpm);
    if (els.sAcc) els.sAcc.textContent = accuracy.toFixed(1) + "%";
    if (els.sErr) els.sErr.textContent = String(errors);
    if (els.sCombo) els.sCombo.textContent = String(combo);

    const ratio = clamp(cpm / GAUGE_MAX, 0, 1);
    if (els.speedNeedle) {
      const angle = -90 + ratio * 180;
      els.speedNeedle.style.transform = "rotate(" + angle.toFixed(1) + "deg)";
    }
    if (els.speedArc) {
      els.speedArc.setAttribute("stroke-dashoffset", (ARC_LENGTH * (1 - ratio)).toFixed(1));
    }
    if (els.gCpm) {
      els.gCpm.textContent = String(cpm);
      if (cpm >= 520) els.gCpm.style.color = "#ef4444";
      else if (cpm >= 380) els.gCpm.style.color = "var(--accent)";
      else if (cpm >= 180) els.gCpm.style.color = "var(--fg)";
      else els.gCpm.style.color = "var(--muted)";
    }
    const zone = zoneFor(cpm);
    if (els.gZone) els.gZone.textContent = zone.label;
    if (hudGauge) {
      hudGauge.classList.toggle("heat-mid", zone.id === "mid");
      hudGauge.classList.toggle("heat-red", zone.id === "red");
    }

    if (els.gAccText) els.gAccText.textContent = accuracy.toFixed(1) + "%";
    if (els.gAccBar) els.gAccBar.style.width = accuracy.toFixed(1) + "%";
    if (els.gComboText) els.gComboText.textContent = combo + " / 50";
    if (els.gComboBar) els.gComboBar.style.width = Math.min(100, combo * 2) + "%";
    if (els.gErrText) els.gErrText.textContent = errors + "회";
    if (els.gErrBar) els.gErrBar.style.width = Math.min(100, errors * 10) + "%";
  }

  function reset() {
    update({ cpm: 0, accuracy: 100, errors: 0, combo: 0 });
  }

  return { setStyle: setStyle, update: update, reset: reset };
}
