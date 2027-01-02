#!/usr/bin/env python3
"""Karnak's stone surfaces for the web page. Run after `pf web`:  python3 carve.py <project folder>

The page draws the textures itself in the browser (nothing is added to its download): sunk relief on the columns,
walls and lintels, weathering and thin drum joints on the shafts, rough block courses, flagstones and gravel.
The marks are abstract shapes. They are not hieroglyphs and say nothing. A plain `pf web` writes the page afresh,
so run this again after every rebuild. Running it twice does no harm.
"""
import os
import sys

JS = r"""
// ---- ka-carve: Karnak stone surfaces, drawn in the browser ----
const KA = {};
function kaRand(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = Math.imul(a ^ (a >>> 15), 1 | a);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const kaG = v => `rgb(${v},${v},${v})`;
// one sunk cut: the shadow under its upper edge, the light on its lower edge, then the floor of the groove
function kaCut(g, path, w, k) { const d = Math.max(1.2, w * 0.55) * (k || 1); g.lineCap = g.lineJoin = 'round';
  for (const [dy, col, lw] of [[-d * 0.75, kaG(66), w], [d * 0.8, kaG(182), w * 0.85], [0, kaG(104), w * 0.8]]) {
    g.save(); g.translate(0, dy); g.strokeStyle = col; g.lineWidth = lw; g.beginPath(); path(g); g.stroke(); g.restore(); } }
// a small sign in a box w by h pixels: curved outlines only
function kaSign(g, R, x, y, w, h, lw) {
  const cx = x + w / 2, cy = y + h / 2, k = Math.floor(R() * 11), c = (f, q) => kaCut(g, f, q || lw);
  if (k === 0) c(p => p.ellipse(cx, cy, w * 0.42, h * 0.24, 0, 0, 6.3));
  else if (k === 1) { c(p => { p.moveTo(x, cy + h * 0.15); p.bezierCurveTo(x + w * 0.2, y, x + w * 0.8, y, x + w, cy + h * 0.15); p.closePath(); }); }
  else if (k === 2) c(p => { p.moveTo(x, cy); for (let i = 1; i <= 6; i++) p.quadraticCurveTo(x + w * (i - 0.5) / 6, cy + (i % 2 ? -h : h) * 0.18, x + w * i / 6, cy); });
  else if (k === 3) { c(p => p.ellipse(cx, y + h * 0.28, w * 0.18, h * 0.24, 0, 0, 6.3)); c(p => { p.moveTo(cx, y + h * 0.52); p.lineTo(cx, y + h); p.moveTo(x + w * 0.2, y + h * 0.64); p.lineTo(x + w * 0.8, y + h * 0.64); }); }
  else if (k === 4) c(p => { p.moveTo(cx, y); p.bezierCurveTo(x + w, y + h * 0.35, x + w * 0.75, y + h, cx, y + h); p.bezierCurveTo(x + w * 0.25, y + h, x, y + h * 0.35, cx, y); p.moveTo(cx, y + h * 0.15); p.quadraticCurveTo(cx + w * 0.1, cy, cx, y + h * 0.9); });
  else if (k === 5) { c(p => { p.moveTo(x + w * 0.2, y + h); p.bezierCurveTo(x - w * 0.05, cy, x + w * 0.1, y + h * 0.3, cx - w * 0.1, y + h * 0.3); p.bezierCurveTo(x + w * 0.4, y, x + w, y, x + w * 0.85, y + h * 0.3); p.quadraticCurveTo(x + w * 0.6, y + h * 0.35, x + w * 0.65, cy); p.quadraticCurveTo(x + w, cy + h * 0.15, x + w, y + h * 0.85); p.quadraticCurveTo(x + w * 0.6, y + h * 0.8, x + w * 0.5, y + h); }); }
  else if (k === 6) c(p => { p.moveTo(x + w * 0.25, y); p.quadraticCurveTo(x, cy, x + w * 0.3, y + h * 0.85); p.quadraticCurveTo(cx, y + h * 1.05, x + w * 0.7, y + h * 0.85); p.quadraticCurveTo(x + w, cy, x + w * 0.75, y); p.closePath(); });
  else if (k === 7) { c(p => { p.arc(cx, cy, Math.min(w, h) * 0.34, 0, 6.3); }); c(p => { p.arc(cx, cy, Math.min(w, h) * 0.07, 0, 6.3); }); }
  else if (k === 8) { for (let i = 0; i < 3; i++) c(p => { p.moveTo(x + w * (0.2 + 0.3 * i), y + h * 0.15); p.quadraticCurveTo(x + w * (0.33 + 0.3 * i), cy, x + w * (0.2 + 0.3 * i), y + h * 0.85); }); }
  else if (k === 9) { c(p => { p.moveTo(x, y + h * 0.7); p.quadraticCurveTo(cx, y - h * 0.1, x + w, y + h * 0.35); p.moveTo(x, y + h * 0.7); p.quadraticCurveTo(cx, y + h * 0.9, x + w, y + h * 0.35); }); }
  else { c(p => { p.moveTo(x + w * 0.2, y + h); p.lineTo(x + w * 0.35, y + h * 0.2); p.quadraticCurveTo(cx, y - h * 0.05, x + w * 0.65, y + h * 0.2); p.lineTo(x + w * 0.8, y + h); p.moveTo(x + w * 0.3, y + h * 0.55); p.lineTo(x + w * 0.7, y + h * 0.55); }); }
}
// upright columns of small signs between thin incised rules
function kaText(g, R, x, y, w, h, sx, sy, lw) {
  const colW = 0.46 * sx, n = Math.max(1, Math.round(w / colW)), cw = w / n;
  for (let i = 0; i <= n; i++) kaCut(g, p => { p.moveTo(x + i * cw, y); p.lineTo(x + i * cw, y + h); }, lw * 0.8);
  for (let i = 0; i < n; i++) { let v = y + 0.08 * sy;
    while (v < y + h - 0.18 * sy) { const sh = (0.15 + R() * 0.22) * sy, two = R() < 0.35, sw = cw * (two ? 0.34 : 0.68);
      if (v + sh > y + h) break;
      if (two) { kaSign(g, R, x + i * cw + cw * 0.12, v, sw, sh, lw); kaSign(g, R, x + i * cw + cw * 0.54, v, sw, sh, lw); }
      else kaSign(g, R, x + i * cw + cw * 0.16, v, sw, sh, lw);
      v += sh + 0.08 * sy; } }
}
function kaCartouche(g, R, cx, y, w, h, lw) {
  const r = w / 2;
  kaCut(g, p => { p.moveTo(cx - r, y + r); p.arc(cx, y + r, r, Math.PI, 0); p.lineTo(cx + r, y + h - r); p.arc(cx, y + h - r, r, 0, Math.PI); p.closePath(); }, lw * 1.6);
  kaCut(g, p => { p.moveTo(cx - r * 1.12, y + h + lw * 2.4); p.lineTo(cx + r * 1.12, y + h + lw * 2.4); }, lw * 1.8);
  let v = y + r * 0.45; const n = 3 + (R() < 0.5), sh = (h - r * 0.9) / n;
  for (let i = 0; i < n; i++, v += sh) { if (R() < 0.4) { kaSign(g, R, cx - w * 0.33, v, w * 0.29, sh * 0.82, lw); kaSign(g, R, cx + w * 0.04, v, w * 0.29, sh * 0.82, lw); }
    else kaSign(g, R, cx - w * 0.31, v, w * 0.62, sh * 0.82, lw); }
}
// a standing figure in outline, feet at (x, y), h pixels tall, looking dir = 1 right or -1 left
function kaFigure(g, R, x, y, h, dir, lw) {
  const X = a => x + dir * a * h, Y = b => y - b * h;
  const line = pts => kaCut(g, p => { p.moveTo(X(pts[0][0]), Y(pts[0][1])); for (let i = 1; i < pts.length; i++) { const q = pts[i]; if (q.length === 4) p.quadraticCurveTo(X(q[0]), Y(q[1]), X(q[2]), Y(q[3])); else p.lineTo(X(q[0]), Y(q[1])); } }, lw * 1.5);
  line([[-0.17, 0], [-0.08, 0], [-0.07, 0.02, -0.11, 0.035], [-0.07, 0.22, -0.01, 0.40]]);
  line([[-0.17, 0], [-0.15, 0.22, -0.10, 0.44]]);
  line([[0.06, 0], [0.19, 0], [0.16, 0.035, 0.11, 0.04], [0.09, 0.25, 0.08, 0.40]]);
  line([[0.06, 0], [0.02, 0.22, -0.01, 0.40]]);
  line([[-0.10, 0.43], [-0.07, 0.56], [0.07, 0.56], [0.12, 0.40], [-0.10, 0.43]]);
  line([[-0.065, 0.56], [-0.08, 0.64, -0.145, 0.735], [0, 0.76, 0.13, 0.735], [0.06, 0.64, 0.06, 0.56]]);
  line([[0.12, 0.73], [0.18, 0.62], [0.30, 0.66]]); line([[0.14, 0.76], [0.20, 0.67], [0.30, 0.705]]);
  line([[-0.135, 0.73], [-0.17, 0.60, -0.14, 0.47]]);
  line([[-0.02, 0.76], [-0.08, 0.80, -0.05, 0.86], [0.0, 0.90, 0.055, 0.86], [0.085, 0.83], [0.055, 0.815], [0.05, 0.78], [0.02, 0.76]]);
  const c = R();
  if (c < 0.35) line([[-0.05, 0.875], [-0.10, 0.98, -0.02, 1.08], [0.06, 1.0, 0.05, 0.875]]);
  else if (c < 0.7) { line([[-0.04, 0.88], [-0.04, 1.07], [0.005, 1.10, 0.01, 0.89]]); line([[0.015, 0.89], [0.02, 1.10, 0.06, 1.07], [0.055, 0.87]]); }
  else kaCut(g, p => p.arc(X(0.0), Y(0.95), 0.06 * h, 0, 6.3), lw * 1.5);
  kaSign(g, R, X(0.34) - 0.06 * h, Y(0.74), 0.12 * h, 0.09 * h, lw);
}
function kaBand(g, y, x, w, sy, lw, n) { for (let i = 0; i < (n || 2); i++) kaCut(g, p => { p.moveTo(x, y + i * 0.13 * sy); p.lineTo(x + w, y + i * 0.13 * sy); }, lw * 1.2); }
// pointed leaves standing up (dir -1) or the stems of a flower capital
function kaLeaves(g, x, w, yb, yt, n, lw) {
  const s = w / n;
  for (let i = 0; i < n; i++) { const a = x + i * s, m = a + s / 2;
    kaCut(g, p => { p.moveTo(a + s * 0.04, yb); p.bezierCurveTo(a + s * 0.04, yb - (yb - yt) * 0.55, m - s * 0.18, yt + (yb - yt) * 0.2, m, yt); p.bezierCurveTo(m + s * 0.18, yt + (yb - yt) * 0.2, a + s * 0.96, yb - (yb - yt) * 0.55, a + s * 0.96, yb); }, lw * 1.3);
    kaCut(g, p => { p.moveTo(m, yb); p.lineTo(m, yt + (yb - yt) * 0.3); }, lw);
    kaCut(g, p => { p.moveTo(a, yb); p.quadraticCurveTo(a + s * 0.05, yb - (yb - yt) * 0.3, a, yt + (yb - yt) * 0.35); }, lw);
  }
}
// an irregular patch of smooth repair: it covers the carving
function kaPatch(g, R, cx, cy, rx, ry, v) {
  const pts = []; for (let i = 0; i < 9; i++) { const a = i / 9 * 6.283, r = 0.6 + R() * 0.55; pts.push([cx + Math.cos(a) * rx * r, cy + Math.sin(a) * ry * r]); }
  const path = () => { g.beginPath(); g.moveTo((pts[0][0] + pts[8][0]) / 2, (pts[0][1] + pts[8][1]) / 2); for (let i = 0; i < 9; i++) { const a = pts[i], b = pts[(i + 1) % 9]; g.quadraticCurveTo(a[0], a[1], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2); } g.closePath(); };
  path(); g.fillStyle = kaG(v); g.fill(); g.strokeStyle = 'rgba(70,70,70,0.35)'; g.lineWidth = 2; g.stroke();
}
function kaGrain(g, R, x, y, w, h, n) { for (let i = 0; i < n; i++) { const v = R() < 0.55 ? 40 : 215; g.fillStyle = `rgba(${v},${v},${v},${0.05 + R() * 0.12})`;
  g.beginPath(); g.ellipse(x + R() * w, y + R() * h, 1 + R() * 3.5, 1 + R() * 2.5, R() * 3, 0, 6.3); g.fill(); } }
function kaPaint(g, R, x, y, w, h, n) { const cols = ['rgba(176,72,40,', 'rgba(80,120,122,', 'rgba(182,140,50,'];
  g.save(); g.globalCompositeOperation = 'multiply';
  for (let i = 0; i < n; i++) { const c = cols[Math.floor(R() * 3)]; g.fillStyle = c + (0.28 + R() * 0.4) + ')'; g.beginPath(); g.ellipse(x + R() * w, y + R() * h, 5 + R() * 22, 3 + R() * 11, R() - 0.5, 0, 6.3); g.fill(); }
  g.restore(); }
function kaTexture(cv, wrapS, wrapT) { const t = new THREE.CanvasTexture(cv); t.wrapS = wrapS ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping; t.wrapT = wrapT ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping; t.anisotropy = 8; return t; }
function kaCanvas(w, h) { const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); g.fillStyle = kaG(128); g.fillRect(0, 0, w, h); return [c, g]; }
function kaColumns() {
  if (KA.col) return KA.col;
  const S = (window.innerWidth < 700) ? 2048 : 4096, [cv, g] = kaCanvas(S, S), W = S / 4, H = S / 2;
  for (let row = 0; row < 2; row++) for (let i = 0; i < 4; i++) {
    const great = row === 1, total = great ? 22 : 16, sx = W / (great ? 10.6 : 8.8), sy = H / total, lw = Math.max(1.5, 0.022 * sy), R = kaRand(101 + row * 17 + i * 5);
    const X = i * W, Yh = m => row * H + (1 - m / total) * H;      // canvas y of a height in metres
    g.save(); g.beginPath(); g.rect(X, row * H, W, H); g.clip();
    const wrap = f => { for (const o of [-W, 0, W]) { g.save(); g.translate(o, 0); f(); g.restore(); } };
    const band = m => { kaBand(g, Yh(m), X - 10, W + 20, sy, lw, 2); };
    const cartRow = (top, bot, n) => { const s = W / n, off = R() * s; const seed = Math.floor(R() * 1e6);
      wrap(() => { const Q = kaRand(seed); for (let k = 0; k < n; k++) { const cx = X + off + k * s; if (cx > X + W) continue;
        if (k % 2) kaText(g, Q, cx - s * 0.36, Yh(top), s * 0.72, Yh(bot) - Yh(top), sx, sy, lw);
        else { const w = Math.min(s * 0.62, 0.85 * sx); kaCartouche(g, Q, cx, Yh(top) + 0.28 * sy, w, Yh(bot) - Yh(top) - 0.55 * sy, lw);
          kaSign(g, Q, cx - w * 0.5, Yh(top), w, 0.22 * sy, lw); } } }); };
    const scene = (top, bot) => { const off = R() * W, seed = Math.floor(R() * 1e6), fh = (Yh(bot) - Yh(top)) * 0.82;
      wrap(() => { const Q = kaRand(seed), cx = X + off;
        for (const o of [-W, 0]) { const a = cx + o + W * 0.16, b = cx + o + W * 0.62;
          kaFigure(g, Q, a, Yh(bot) - 4, fh, 1, lw); kaFigure(g, Q, b, Yh(bot) - 4, fh, -1, lw);
          kaText(g, Q, a + fh * 0.17, Yh(top), Math.max(20, b - a - fh * 0.34), fh * 0.24, sx, sy, lw);
          kaCut(g, p => { const m = (a + b) / 2; p.moveTo(m - 0.35 * sx, Yh(bot) - fh * 0.42); p.lineTo(m + 0.35 * sx, Yh(bot) - fh * 0.42); p.moveTo(m, Yh(bot) - fh * 0.42); p.lineTo(m, Yh(bot)); }, lw * 1.5);
          kaSign(g, Q, (a + b) / 2 - 0.25 * sx, Yh(bot) - fh * 0.62, 0.5 * sx, 0.18 * fh, lw);
          kaText(g, Q, b + fh * 0.22, Yh(top), Math.max(16, cx + o + W * 1.16 - fh * 0.24 - b - fh * 0.22), Yh(bot) - Yh(top), sx, sy, lw); } }); };
    const text = (top, bot) => { const seed = Math.floor(R() * 1e6); kaText(g, kaRand(seed), X, Yh(top), W, Yh(bot) - Yh(top), sx, sy, lw); };
    if (!great) {
      kaLeaves(g, X, W, Yh(0.9), Yh(2.5), 7 + i % 2, lw); band(2.95);
      if (i % 2) { scene(6.9, 3.1); band(7.35); cartRow(8.9, 7.35, 8); band(9.25); text(11.1, 9.35); }
      else { cartRow(4.9, 3.2, 6 + i); band(5.3); scene(9.2, 5.4); band(9.65); text(11.1, 9.75); }
      band(11.2);
      kaLeaves(g, X, W, Yh(12.15), Yh(13.7), 8, lw); cartRow(14.7, 13.6, 10); band(14.95);
    } else {
      kaLeaves(g, X, W, Yh(1.0), Yh(3.4), 8 + i % 2, lw); band(4.0);
      if (i % 2) { cartRow(6.6, 4.1, 6); band(6.95); scene(12.4, 7.1); band(12.9); cartRow(15.3, 13.0, 8); band(15.7); text(16.9, 15.8); }
      else { scene(9.3, 4.1); band(9.7); text(11.6, 9.8); band(12.0); cartRow(14.6, 12.1, 6 + i); band(15.0); text(16.9, 15.1); }
      band(17.0);
      kaLeaves(g, X, W, Yh(17.9), Yh(20.7), 8, lw); kaLeaves(g, X + W / 16, W, Yh(17.9), Yh(19.4), 8, lw); kaLeaves(g, X - W / 16 * 15, W, Yh(17.9), Yh(19.4), 8, lw);
      cartRow(20.4, 19.4, 12); band(20.75);
    }
    for (let k = 0; k < 6; k++) { const px = X + R() * W, low = k < 3, m = low ? 1 + R() * 4.5 : 5 + R() * (total - 8), rx = (0.4 + R() * (low ? 1.5 : 0.9)) * sx, ry = (0.25 + R() * (low ? 1.0 : 0.6)) * sy, v = 132 + Math.floor(R() * 14), seed = Math.floor(R() * 1e6);
      wrap(() => kaPatch(g, kaRand(seed), px, Yh(m), rx, ry, v)); }
    // traces of colour left under the lintels: bands and leaves, mostly worn away
    g.save(); g.globalCompositeOperation = 'multiply';
    const tints = ['rgba(186,96,62,', 'rgba(104,140,138,', 'rgba(196,158,72,'], topm = total - 0.2, botm = great ? 17.9 : 12.15, n = 16, lw2 = W / n;
    for (let k = 0; k < n; k++) for (let j = 0; j < 2; j++) { if (R() < 0.35) continue;
      const yb = Yh(botm), yt = Yh(botm + (topm - botm) * (j ? 0.55 : 0.92)), m = X + (k + 0.5) * lw2, wdt = lw2 * (j ? 0.18 : 0.34);
      g.fillStyle = tints[(k + j) % 3] + (0.16 + R() * 0.2) + ')';
      g.beginPath(); g.moveTo(m - wdt, yb); g.quadraticCurveTo(m - wdt, (yb + yt) / 2, m, yt); g.quadraticCurveTo(m + wdt, (yb + yt) / 2, m + wdt, yb); g.closePath(); g.fill(); }
    for (let k = 0; k < 3; k++) { g.fillStyle = tints[k] + '0.3)'; g.fillRect(X, Yh(botm - 0.25 - k * 0.22), W, 0.09 * sy); }
    g.restore();
    for (let k = 0; k < 90; k++) { g.fillStyle = `rgba(132,132,132,${0.35 + R() * 0.5})`; g.beginPath(); g.ellipse(X + R() * W, Yh(botm - 0.8 + R() * (total - botm + 0.6)), 4 + R() * 22, 3 + R() * 12, R() * 3, 0, 6.3); g.fill(); }
    kaGrain(g, R, X, row * H, W, H, S > 2048 ? 2600 : 900);
    g.restore();
  }
  return (KA.col = kaTexture(cv, false, false));
}
function kaWall() {
  if (KA.wall) return KA.wall;
  const S = (window.innerWidth < 700) ? 1024 : 2048, [cv, g] = kaCanvas(S * 2, S), W = S * 2, H = S, sx = W / 18, sy = H / 9, lw = Math.max(1.5, 0.022 * sy), R = kaRand(977);
  const Y = m => H - m * sy;
  for (const m of [0.25, 3.95, 4.6, 8.45]) kaBand(g, Y(m), 0, W, sy, lw, 2);
  kaText(g, R, 0, Y(8.3), W, 0.75 * sy, sx, sy, lw);
  for (let reg = 0; reg < 2; reg++) { const bot = reg ? 4.75 : 0.45, top = bot + 3.05; let x = 0, k = reg;
    while (x < W - 2.0 * sx) { const kind = k++ % 3;
      if (kind === 2) { const w = (0.9 + R() * 0.9) * sx; kaText(g, R, x + 0.15 * sx, Y(top), w, Y(bot) - Y(top), sx, sy, lw); x += w + 0.35 * sx; }
      else { const w = (3.3 + R() * 0.9) * sx, fh = (Y(bot) - Y(top)) * 0.86;
        kaFigure(g, R, x + w * 0.2, Y(bot), fh, 1, lw); kaFigure(g, R, x + w * 0.8, Y(bot), fh, -1, lw);
        kaText(g, R, x + w * 0.38, Y(top + 0.05), w * 0.24, 1.1 * sy, sx, sy, lw);
        kaCartouche(g, R, x + w * 0.5, Y(bot + 1.65), 0.42 * sx, 1.05 * sy, lw); x += w; } }
    if (W - x > 0.5 * sx) kaText(g, R, x + 0.1 * sx, Y(top), W - x - 0.2 * sx, Y(bot) - Y(top), sx, sy, lw); }
  for (let k = 0; k < 16; k++) kaPatch(g, R, R() * W, R() * H, (0.4 + R() * 1.4) * sx, (0.25 + R() * 0.8) * sy, 126 + Math.floor(R() * 14));
  kaGrain(g, R, 0, 0, W, H, 5000);
  return (KA.wall = kaTexture(cv, true, true));
}
function kaLintel() {
  if (KA.lin) return KA.lin;
  const S = (window.innerWidth < 700) ? 1024 : 2048, [cv, g] = kaCanvas(S, S / 8), W = S, H = S / 8, sx = W / 12.8, sy = H / 1.6, lw = Math.max(1.5, 0.022 * sy), R = kaRand(311);
  kaBand(g, 0.06 * sy, 0, W, sy, lw, 2); kaBand(g, 1.4 * sy, 0, W, sy, lw, 2);
  let x = 0.2 * sx, k = 0;
  while (x < W - 1.0 * sx) { if (k++ % 3 === 0) { kaCartouche(g, R, x + 0.38 * sx, 0.33 * sy, 0.62 * sx, 0.92 * sy, lw); x += 0.95 * sx; }
    else { const w = 0.5 * sx; kaSign(g, R, x, 0.34 * sy, w, 0.42 * sy, lw); kaSign(g, R, x, 0.84 * sy, w, 0.42 * sy, lw); x += w + 0.14 * sx; } }
  kaPaint(g, R, 0, 0, W, H, 260);
  kaPatch(g, R, W * 0.31, H * 0.6, 0.8 * sx, 0.5 * sy, 133); kaPatch(g, R, W * 0.77, H * 0.4, 0.6 * sx, 0.4 * sy, 130);
  kaGrain(g, R, 0, 0, W, H, 900);
  return (KA.lin = kaTexture(cv, true, false));
}
const KA_HEAD = `
uniform sampler2D uKa;
float kaLine(float d, float w) { float f = fwidth(d) + 1e-4; return (1.0 - smoothstep(w - f, w + f, d)) * clamp(w * 2.0 / f, 0.0, 1.0); }
// rough masonry: courses that are not quite level, blocks of uneven length, each with its own tone, thin ragged joints
vec3 kaBlocks(vec3 p, vec3 n, vec3 col, float ch, float len, float rough) {
  vec2 q;
  if (abs(n.y) > 0.75) q = vec2(p.x * 0.89 + p.z * 0.45, p.z * 0.89 - p.x * 0.45);
  else { vec3 tg = normalize(cross(n, vec3(0.0, 1.0, 0.0)) + vec3(1e-5)); q = vec2(dot(p, tg), p.y); }
  float wob = (vnoise(p * 0.55) - 0.5) * 0.22 * rough + (vnoise(p * 2.3) - 0.5) * 0.06 * rough;
  float v = (q.y + wob) / ch, row = floor(v);
  float u = q.x / len + hash3(vec3(row, 3.0, 1.0)) * 7.0 + wob * 0.4, cu = floor(u);
  u += (hash3(vec3(cu, row, 5.0)) - 0.5) * 0.35;
  float du = abs(u - floor(u + 0.5)) * len, dv = abs(v - floor(v + 0.5)) * ch;
  float id = hash3(vec3(floor(u), row, 9.0));
  vec3 c = col * (0.80 + 0.40 * id) * (0.90 + 0.20 * fbm(p * 1.7));
  c = mix(c, c * vec3(1.06, 1.0, 0.90), step(0.72, hash3(vec3(floor(u), row, 2.0))));
  float near = 1.0 - smoothstep(0.15, 0.9, fwidth(q.y) / ch);
  c *= 1.0 - (0.38 * kaLine(dv, 0.018) + 0.30 * kaLine(du, 0.014)) * near;
  c *= 1.0 - 0.22 * smoothstep(0.66, 0.80, vnoise(p * 5.5)) * near;
  c *= 1.0 - 0.45 * step(1.0 - 0.03 * rough, hash3(vec3(floor(u), row, 13.0))) * near;      // a stone lost or badly broken
  return c;
}`;
const KA_COL = `{
  vec3 nW = normalize(vNw);
  float y = vW.y, foot = 1.0 - smoothstep(0.8, 5.5, y + (fbm(vW * 0.9) - 0.5) * 5.0);
  vec2 hl = nW.xz; float hlen = length(hl); vec2 hn = hl / max(hlen, 1e-4);
  vec3 c = vW - vec3(hn.x, 0.0, hn.y) * 1.5;
  float e = c.x - 4.994, n = -c.z - 9.801, lu = e * 0.89101 - n * 0.45399, ly = e * 0.45399 + n * 0.89101;
  float great = step(abs(ly), 9.0) * step(abs(lu - 0.5), 24.0);
  vec2 cell = great > 0.5 ? vec2(floor((lu + 3.5) / 8.0 + 0.5), sign(ly) * 20.0) : vec2(floor((lu - 0.5) / 5.6 + 0.5), floor(ly / 6.15 + 0.5));
  float panel = floor(mod(cell.x + 2.0 * cell.y + 40.0, 4.0)), turn = hash3(vec3(cell, 7.0));
  float s = atan(hn.x, hn.y) / 6.2831853 + turn, t = y / (great > 0.5 ? 22.0 : 16.0);
  vec2 ds = vec2(dFdx(s), dFdy(s)); ds -= floor(ds + 0.5);
  vec3 tex = textureGrad(uKa, vec2((panel + fract(s)) / 4.0, (great > 0.5 ? 0.0 : 0.5) + clamp(t, 0.002, 0.998) * 0.5),
    vec2(ds.x / 4.0, dFdx(t) * 0.5), vec2(ds.y / 4.0, dFdy(t) * 0.5)).rgb;
  float side = 1.0 - smoothstep(0.55, 0.8, abs(nW.y));
  vec3 col = diffuseColor.rgb * mix(vec3(1.0), tex * 1.99, 1.3 * side * (1.0 - 0.5 * foot));
  // lighter towards the top, a darker eaten foot, blotches
  col *= mix(vec3(0.90, 0.88, 0.86), vec3(1.14, 1.15, 1.18), smoothstep(3.0, 17.0, y + (vnoise(vW * 0.35) - 0.5) * 6.0));
  col *= 1.0 - foot * (0.26 + 0.30 * vnoise(vW * 2.6)) - 0.12 * (fbm(vW * vec3(0.8, 0.35, 0.8)) - 0.5);
  float mend = smoothstep(0.60, 0.64, fbm(vW * vec3(0.55, 0.9, 0.55) + 31.0)) * (1.0 - smoothstep(3.0, 7.0, y));
  col = mix(col, diffuseColor.rgb * vec3(1.07, 1.06, 1.05), mend * 0.75);
  // drums about a metre high: thin, worn, broken joints
  float dy = (y + (vnoise(vW * 0.8) - 0.5) * 0.07) / 1.05, drum = floor(dy + 0.5);
  float worn = smoothstep(0.25, 0.65, vnoise(vW * 1.4 + 7.0));
  col *= 1.0 - 0.26 * kaLine(abs(dy - drum) * 1.05, 0.009 + 0.012 * vnoise(vW * 6.0)) * (0.35 + 0.65 * worn) * side;
  float a = atan(hn.x, hn.y) + hash3(vec3(cell, floor(dy))) * 3.14159;
  float vj = abs(a - 3.14159 * floor(a / 3.14159 + 0.5)) * 1.5;
  col *= 1.0 - 0.17 * kaLine(vj, 0.008) * worn * side;
  diffuseColor.rgb = col; }`;
const KA_WALL = `{
  vec3 nW = normalize(vNw);
  vec3 col = kaBlocks(vW, nW, diffuseColor.rgb, 0.92, 2.1, 0.35);
  if (abs(nW.y) < 0.55) {
    vec3 tg = normalize(cross(nW, vec3(0.0, 1.0, 0.0)));
    vec2 uv = vec2(dot(vW, tg) / 18.0, vW.y / 9.0);
    vec3 tex = texture2D(uKa, uv).rgb;
    col = mix(col, diffuseColor.rgb, 0.45) * tex * 1.99; }
  diffuseColor.rgb = col * mix(0.86, 1.08, smoothstep(0.5, 8.0, vW.y + (vnoise(vW * 0.5) - 0.5) * 3.0)); }`;
const KA_LIN = `{
  vec3 nW = normalize(vNw);
  vec3 col = diffuseColor.rgb * (0.92 + 0.16 * fbm(vW * 1.3));
  vec3 tg = normalize(cross(nW, vec3(0.0, 1.0, 0.0)) + vec3(1e-5));
  float v = clamp((vW.y - (vW.y < 20.0 ? 16.0 : 22.4)) / 1.6, 0.01, 0.99);
  vec3 tex = texture2D(uKa, vec2(dot(vW, tg) / 12.8, v)).rgb;
  if (abs(nW.y) < 0.55) col *= tex * 1.99;
  diffuseColor.rgb = col; }`;
const KA_STONE = args => `{ diffuseColor.rgb = kaBlocks(vW, normalize(vNw), diffuseColor.rgb, ${args}); }`;
const KA_FLAG = `{
  if (vNw.y > 0.7) { vec2 p = vec2(vW.x, -vW.z) / 1.15, i = floor(p); float d1 = 9.0, d2 = 9.0, id = 0.0;
    for (int a = -1; a <= 1; a++) for (int b = -1; b <= 1; b++) { vec2 c = i + vec2(a, b); vec2 o = c + vec2(hash3(vec3(c, 1.0)), hash3(vec3(c, 2.0))) * 0.8 + 0.1; float d = length(p - o);
      if (d < d1) { d2 = d1; d1 = d; id = hash3(vec3(c, 3.0)); } else if (d < d2) d2 = d; }
    float near = 1.0 - smoothstep(0.1, 0.6, length(fwidth(p)));
    diffuseColor.rgb *= (0.86 + 0.28 * id) * (0.90 + 0.2 * fbm(vW * 2.1)) * (1.0 - 0.32 * kaLine((d2 - d1) * 0.575, 0.016) * near); }
  else diffuseColor.rgb = kaBlocks(vW, normalize(vNw), diffuseColor.rgb, 0.45, 1.1, 0.6); }`;
const KA_GRIT = `{ vec3 p = vW; float near = 1.0 - smoothstep(0.02, 0.25, length(fwidth(p.xz)));
  diffuseColor.rgb *= 0.88 + 0.24 * fbm(p * 0.6) + near * (vnoise(p * 14.0) - 0.5) * 0.55; }`;
function kaCarve(m, info) {
  const n = info.name;
  const mode = n === 'ka_shaft' ? ['col', KA_COL, kaColumns] : n === 'ka_wallcarve' ? ['wall', KA_WALL, kaWall] : n === 'ka_lintel' ? ['lin', KA_LIN, kaLintel]
    : n === 'ka_sand' ? ['sand', KA_STONE('0.72, 1.7, 1.5')] : n === 'ka_pale' ? ['pale', KA_STONE('0.55, 1.3, 0.5')] : n === 'ka_rubble' ? ['rub', KA_STONE('0.55, 0.9, 1.4')]
    : n.startsWith('ka_granite') ? ['gran', KA_STONE('0.6, 1.4, 0.4')] : n.startsWith('ka_mudbrick') ? ['mud', KA_STONE('0.28, 0.55, 1.1')]
    : n === 'ka_paving' ? ['flag', KA_FLAG] : n === 'ka_gravel' ? ['grit', KA_GRIT] : null;
  if (!mode) return;
  m.roughness = Math.max(m.roughness, 0.92);
  const U = mode[2] ? { uKa: { value: mode[2]() } } : {};
  m.onBeforeCompile = sh => { Object.assign(sh.uniforms, U); worldVaryings(sh, '', KA_HEAD);
    sh.fragmentShader = sh.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\n' + mode[1]); };
  m.customProgramCacheKey = () => 'ka-' + mode[0];
}
// ---- end ka-carve ----
"""

HOOK = "  if (info.kind !== 'glass' && !info.panels && !m.transparent) seasonWrap"
CALL = "  if (!info.facade && info.kind === 'solid' && info.name.startsWith('ka_')) kaCarve(m, info);      // ka-carve\n"


def main():
    page = os.path.join(os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "."), "web", "index.html")
    s = open(page, encoding="utf-8").read()
    if "// ---- ka-carve" in s:
        a, b = s.index("// ---- ka-carve"), s.index("// ---- end ka-carve ----\n") + len("// ---- end ka-carve ----\n")
        s = s[:a] + s[b:]
        s = s.replace(CALL, "")
    assert s.count(HOOK) == 1 and s.count("\nconst patternOf") == 1, "the viewer template has changed: carve.py needs updating"
    s = s.replace(HOOK, CALL + HOOK)
    s = s.replace("\nconst patternOf", "\n" + JS.strip("\n") + "\nconst patternOf")
    open(page, "w", encoding="utf-8").write(s)
    print("carve: surfaces added to", os.path.basename(os.path.dirname(os.path.dirname(page))))


if __name__ == "__main__":
    main()
