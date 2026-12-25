// certCard.js — 🖼️ 결과 인증 카드 이미지(PNG) 로컬 생성 (003-5)
//  - 외부 라이브러리·CDN·DB 없이 순수 HTML5 <canvas> 로 브라우저 안에서 100% 로컬 생성
//  - 1080×1080 정사각형(블로그 댓글·모바일에서 보기 좋은 비율)
//  - 포함: 브랜드 타이틀 · 모드/역할 배지 · 핵심 기록 · 선택형 닉네임(비우면 "도전자") · 날짜 · 라이브 URL
//  - 테마/역할별 팔레트: 다크/라이트 + 자녀 민트 톤
//  - buildCertModel() 은 순수 함수(캔버스 없이 테스트 가능), drawCertCard(ctx, model) 은 캔버스 드로잉만 담당

export const CERT_WIDTH = 1080;
export const CERT_HEIGHT = 1080;
export const CERT_URL = "roycodeex.github.io/just-press-typing/";
export const CERT_DEFAULT_NICKNAME = "도전자";
export const CERT_NICKNAME_MAX = 12;

const PALETTES = {
  dad: {
    dark: { bg: "#141821", panel: "#1e2430", panel2: "#262e3e", fg: "#f4efe6", muted: "#9aa3b2", accent: "#f59e0b", accentSoft: "rgba(245,158,11,0.16)", border: "rgba(244,239,230,0.14)", onAccent: "#141821" },
    light: { bg: "#faf6f0", panel: "#ffffff", panel2: "#f3ede3", fg: "#231f1a", muted: "#6f6a62", accent: "#b45309", accentSoft: "rgba(180,83,9,0.12)", border: "rgba(35,31,26,0.14)", onAccent: "#ffffff" }
  },
  kid: {
    dark: { bg: "#10201f", panel: "#16302e", panel2: "#1d3b38", fg: "#eefaf7", muted: "#93b9b3", accent: "#2dd4bf", accentSoft: "rgba(45,212,191,0.16)", border: "rgba(238,250,247,0.14)", onAccent: "#06201d" },
    light: { bg: "#f1faf8", panel: "#ffffff", panel2: "#e3f4f0", fg: "#14332f", muted: "#5f7f79", accent: "#0d9488", accentSoft: "rgba(13,148,136,0.12)", border: "rgba(20,51,47,0.14)", onAccent: "#ffffff" }
  }
};

function pad2(n) {
  return n < 10 ? "0" + n : String(n);
}

/** 로컬 날짜 YYYY-MM-DD */
export function certDateText(date) {
  const d = date instanceof Date ? date : (date ? new Date(date) : new Date());
  return d.getFullYear() + "-" + pad2(d.getMonth() + 1) + "-" + pad2(d.getDate());
}

function comma(n) {
  const s = String(Math.round(Number(n) || 0));
  return s.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
}

function cleanNickname(v) {
  const s = String(v == null ? "" : v).replace(/\s+/g, " ").trim();
  if (!s) return CERT_DEFAULT_NICKNAME;
  return s.length > CERT_NICKNAME_MAX ? s.slice(0, CERT_NICKNAME_MAX) : s;
}

function roleOf(input) {
  if (input.mode === "mental") return input.role === "kid" ? "kid" : "dad";
  return "dad";
}

/** 모드·역할 배지 문구 */
export function certModeBadge(input) {
  const mode = input.mode;
  if (mode === "mental") return "멘탈 방어전 · " + (roleOf(input) === "kid" ? "자녀" : "40대 가장");
  if (mode === "long") return "장문 연습";
  if (mode === "word") return "낱말 연습";
  if (mode === "short") return "단문 연습";
  return "타자 연습";
}

/** 인증 카드용 모델(순수 데이터). meta/res 는 결과 카드의 값 그대로. */
export function buildCertModel(input) {
  const inp = input || {};
  const meta = inp.meta || {};
  const res = inp.res || {};
  const mode = meta.mode || inp.mode || "short";
  const role = roleOf({ mode: mode, role: inp.role });
  const theme = inp.theme === "light" ? "light" : "dark";
  const pal = (PALETTES[role] || PALETTES.dad)[theme];
  const dateText = certDateText(inp.date);
  const nickname = cleanNickname(inp.nickname);

  const badgeText = certModeBadge({ mode: mode, role: role });
  let headline = meta.title || "연습 완료";
  let subline = meta.sub || "";
  const tiles = [];

  function tile(label, value) {
    tiles.push({ label: label, value: String(value) });
  }

  if (mode === "long") {
    tile("타수 (자소/분)", comma(res.cpm));
    tile("정확도", (Math.round((Number(res.accuracy) || 0) * 10) / 10).toFixed(1) + "%");
    tile("오타", comma(res.errorCount));
    tile("작품", meta.deckTitle || meta.deckId || "");
    subline = [meta.deckTitle || "", meta.author || "", meta.licenseNote || ""].filter(Boolean).join(" · ");
  } else if (mode === "mental") {
    const stageLabel = meta.stageLabel || (res.stageLabel || "");
    const endless = meta.stage === "endless" || res.stage === "endless";
    const cleared = !!res.cleared;
    tile("도달 단계", stageLabel || "-");
    tile("획득 배지", meta.badge || res.badge || "-");
    if (endless) {
      const secs = Math.round(Number(res.survivalMs != null ? res.survivalMs : res.sessionDuration) / 1000);
      tile("생존 시간", secs + "초");
      tile("격파 수", comma(res.destroyed) + "개");
      tile("웨이브", comma(res.wave || 1));
      tile("최대 콤보", comma(res.maxCombo));
    } else {
      tile("점수", comma(res.score) + "점");
      tile("격파 수", comma(res.destroyed) + "개");
      tile("최대 콤보", comma(res.maxCombo));
      tile("타수 (자소/분)", comma(res.cpm));
    }
    if (endless) {
      headline = "∞ 무한 모드 " + (cleared ? "클리어" : "생존");
      subline = (stageLabel || "∞ 무한 모드") + (meta.badge ? " · " + meta.badge : "");
    } else if (cleared) {
      headline = (role === "kid" ? "오늘의 잔소리, 전부 격파!" : "오늘 하루, 잘 버텼다!");
      subline = "[" + (stageLabel || "Lv.1 워밍업") + "] " + (meta.badge || "");
    } else {
      headline = role === "kid" ? "오늘은 잔소리에 졌다…" : "오늘은 여기까지…";
      subline = "[" + (stageLabel || "Lv.1 워밍업") + "] 도전 기록";
    }
  } else {
    tile("타수 (자소/분)", comma(res.cpm));
    tile("정확도", (Math.round((Number(res.accuracy) || 0) * 10) / 10).toFixed(1) + "%");
    tile("오타", comma(res.errorCount));
    tile("최고 콤보", comma(res.maxCombo));
  }
  if (tiles.length > 6) tiles.length = 6;

  return {
    width: CERT_WIDTH,
    height: CERT_HEIGHT,
    mode: mode,
    role: role,
    theme: theme,
    palette: pal,
    brand: "일단 눌러보는 타자",
    badgeText: badgeText,
    nickname: nickname,
    nicknameLabel: "도전자",
    headline: String(headline),
    subline: String(subline),
    tiles: tiles,
    dateText: dateText,
    url: CERT_URL,
    deckId: meta.deckId || "",
    stageId: meta.stage || res.stage || ""
  };
}

/** PNG 파일명: just-press-typing-cert-<mode>[-<stage>]-<YYYY-MM-DD>.png */
export function certCardFilename(model) {
  const m = model || {};
  const parts = ["just-press-typing", "cert", String(m.mode || "card")];
  if (m.mode === "mental" && m.stageId) parts.push(String(m.stageId));
  parts.push(String(m.dateText || certDateText(new Date())));
  return parts.join("-").replace(/[^a-zA-Z0-9._-]/g, "") + ".png";
}

function rr(ctx, x, y, w, h, r) {
  const rad = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + rad, y);
  ctx.arcTo(x + w, y, x + w, y + h, rad);
  ctx.arcTo(x + w, y + h, x, y + h, rad);
  ctx.arcTo(x, y + h, x, y, rad);
  ctx.arcTo(x, y, x + w, y, rad);
  ctx.closePath();
}

function fitFont(ctx, text, maxWidth, startPx, minPx, weight) {
  let size = startPx;
  while (size > minPx) {
    ctx.font = (weight || 800) + " " + size + "px " + FONT;
    const w = (ctx.measureText(String(text)).width) || 0;
    if (w <= maxWidth) break;
    size -= 4;
  }
  return size;
}

const FONT = 'Pretendard, "Noto Sans KR", "Apple SD Gothic Neo", system-ui, sans-serif';

/** 캔버스 2D 컨텍스트에 인증 카드를 그린다 (1080×1080, 순수 로컬 드로잉) */
export function drawCertCard(ctx, model) {
  const m = model || {};
  const W = m.width || CERT_WIDTH;
  const H = m.height || CERT_HEIGHT;
  const pal = m.palette || PALETTES.dad.dark;
  ctx.save();
  ctx.clearRect(0, 0, W, H);

  // 배경
  ctx.fillStyle = pal.bg;
  ctx.fillRect(0, 0, W, H);

  // 상단 포인트 바 + 하단 포인트 바
  ctx.fillStyle = pal.accent;
  ctx.fillRect(0, 0, W, 16);
  ctx.fillRect(0, H - 10, W, 10);

  // 옅은 장식 원 (포인트 컬러)
  ctx.save();
  ctx.globalAlpha = 0.10;
  ctx.fillStyle = pal.accent;
  ctx.beginPath();
  ctx.arc(W - 90, 120, 210, 0, Math.PI * 2);
  ctx.fill();
  ctx.beginPath();
  ctx.arc(60, H - 70, 150, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();

  // 브랜드 타이틀
  ctx.textAlign = "left";
  ctx.textBaseline = "middle";
  ctx.fillStyle = pal.fg;
  ctx.font = "900 50px " + FONT;
  ctx.fillText(m.brand || "일단 눌러보는 타자", 72, 104);

  // 모드·역할 배지 (오른쪽 정렬 pill)
  ctx.font = "800 28px " + FONT;
  const badgeText = String(m.badgeText || "");
  const bw = Math.min(W - 144, Math.ceil(ctx.measureText(badgeText).width) + 56);
  const bx = W - 72 - bw;
  rr(ctx, bx, 72, bw, 62, 31);
  ctx.fillStyle = pal.accentSoft;
  ctx.fill();
  ctx.lineWidth = 2;
  ctx.strokeStyle = pal.accent;
  ctx.stroke();
  ctx.fillStyle = pal.accent;
  ctx.textAlign = "center";
  ctx.fillText(badgeText, bx + bw / 2, 104);

  // 헤드라인 + 서브라인
  ctx.textAlign = "left";
  ctx.fillStyle = pal.fg;
  fitFont(ctx, m.headline || "", W - 144, 64, 34, 900);
  ctx.fillText(String(m.headline || ""), 72, 224);
  if (m.subline) {
    ctx.fillStyle = pal.muted;
    fitFont(ctx, m.subline, W - 144, 30, 20, 700);
    ctx.fillText(String(m.subline), 72, 294);
  }

  // 구분선
  ctx.strokeStyle = pal.border;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(72, 338);
  ctx.lineTo(W - 72, 338);
  ctx.stroke();

  // 기록 타일 (2열 그리드)
  const tiles = Array.isArray(m.tiles) ? m.tiles : [];
  const cols = 2;
  const gap = 24;
  const tileW = Math.floor((W - 144 - gap) / cols);
  const rows = Math.ceil(Math.min(tiles.length, 6) / cols) || 1;
  const tileH = rows >= 3 ? 146 : 170;
  const top = 380;
  for (let i = 0; i < tiles.length && i < 6; i++) {
    const col = i % cols;
    const row = Math.floor(i / cols);
    const tx = 72 + col * (tileW + gap);
    const ty = top + row * (tileH + gap);
    rr(ctx, tx, ty, tileW, tileH, 24);
    ctx.fillStyle = pal.panel;
    ctx.fill();
    ctx.lineWidth = 2;
    ctx.strokeStyle = pal.border;
    ctx.stroke();
    ctx.textAlign = "left";
    ctx.fillStyle = pal.muted;
    ctx.font = "700 24px " + FONT;
    ctx.fillText(String(tiles[i].label), tx + 28, ty + 40);
    ctx.fillStyle = pal.fg;
    fitFont(ctx, tiles[i].value, tileW - 56, 50, 26, 900);
    ctx.fillText(String(tiles[i].value), tx + 28, ty + tileH - 48);
  }

  // 닉네임 + 날짜 줄
  const footY = Math.min(H - 190, top + rows * (tileH + gap) + 46);
  rr(ctx, 72, footY, W - 144, 78, 20);
  ctx.fillStyle = pal.panel2;
  ctx.fill();
  ctx.textAlign = "left";
  ctx.fillStyle = pal.muted;
  ctx.font = "700 24px " + FONT;
  ctx.fillText("도전자", 100, footY + 40);
  ctx.fillStyle = pal.accent;
  fitFont(ctx, m.nickname || "도전자", 520, 36, 22, 900);
  ctx.fillText(String(m.nickname || "도전자"), 196, footY + 40);
  ctx.textAlign = "right";
  ctx.fillStyle = pal.muted;
  ctx.font = "700 26px " + FONT;
  ctx.fillText(String(m.dateText || ""), W - 100, footY + 40);

  // 라이브 URL
  ctx.textAlign = "center";
  ctx.fillStyle = pal.muted;
  ctx.font = "700 28px " + FONT;
  ctx.fillText(String(m.url || CERT_URL), W / 2, H - 78);
  ctx.fillStyle = pal.accent;
  ctx.fillRect(W / 2 - 190, H - 54, 380, 4);

  ctx.restore();
  return m;
}

/**
 * 브라우저에서 1080×1080 캔버스를 만들어 인증 카드를 그리고 돌려준다.
 * @param {object} model buildCertModel() 결과
 * @param {Document} [doc] 테스트용 주입
 */
export function renderCertCardCanvas(model, doc) {
  const d = doc || (typeof document !== "undefined" ? document : null);
  if (!d || typeof d.createElement !== "function") return null;
  const canvas = d.createElement("canvas");
  const m = model || {};
  canvas.width = m.width || CERT_WIDTH;
  canvas.height = m.height || CERT_HEIGHT;
  if (!canvas.getContext) return canvas;
  const ctx = canvas.getContext("2d");
  if (ctx) drawCertCard(ctx, m);
  return canvas;
}
