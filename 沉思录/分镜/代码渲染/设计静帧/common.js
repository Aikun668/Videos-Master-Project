'use strict';
// 设计静帧共用：320×180 逻辑画布、绘制原语、光照、镜头。
const LW = 320, LH = 180;
const pixel = document.createElement('canvas');
pixel.width = LW; pixel.height = LH;
let ctx = pixel.getContext('2d', { alpha: false });
let seed = 0x9a1856;
let GLOW = 1;

function reseed(v = 0x9a1856) { seed = v; }
function rand() {
  seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
  return seed / 2 ** 32;
}
function rect(x, y, w, h, fill) { ctx.fillStyle = fill; ctx.fillRect(x, y, w, h); }
function polygon(points, fill) {
  ctx.beginPath(); ctx.moveTo(...points[0]);
  for (const p of points.slice(1)) ctx.lineTo(...p);
  ctx.closePath(); ctx.fillStyle = fill; ctx.fill();
}
function gradient(x, y, ex, ey, stops) {
  const g = ctx.createLinearGradient(x, y, ex, ey);
  for (const [at, c] of stops) g.addColorStop(at, c);
  return g;
}
function alphaHex(hex, a) {
  const v = Math.max(0, Math.min(255, Math.round(a)));
  return hex + v.toString(16).padStart(2, '0');
}
// 逐行填充的硬边椭圆，放大后边缘仍是像素台阶。
function disc(cx, cy, rx, fill, ry = rx) {
  const n = Math.floor(ry);
  for (let y = -n; y <= n; y++) {
    const w = Math.floor(rx * Math.sqrt(Math.max(0, 1 - (y * y) / (ry * ry))));
    rect(Math.round(cx - w), Math.round(cy + y), w * 2 + 1, 1, fill);
  }
}
function line(x0, y0, x1, y1, fill, t = 1) {
  const n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0)) | 0 || 1;
  for (let i = 0; i <= n; i++) {
    rect(Math.round(x0 + (x1 - x0) * i / n), Math.round(y0 + (y1 - y0) * i / n), t, t, fill);
  }
}
function curve(p0, p1, p2, fill, t0 = 2, t1 = 1, steps = 60) {
  for (let i = 0; i <= steps; i++) {
    const k = i / steps, a = (1 - k) ** 2, b = 2 * (1 - k) * k, c = k * k;
    const t = Math.round(t0 + (t1 - t0) * k);
    rect(Math.round(a * p0[0] + b * p1[0] + c * p2[0]), Math.round(a * p0[1] + b * p1[1] + c * p2[1]), t, t, fill);
  }
}
function sprite(rows, colors, x, y) {
  rows.forEach((row, j) => [...row].forEach((c, i) => {
    if (colors[c]) rect(x + i, y + j, 1, 1, colors[c]);
  }));
}
function withLayer(fn) {
  const c = document.createElement('canvas');
  c.width = LW; c.height = LH;
  const prev = ctx;
  ctx = c.getContext('2d');
  fn();
  ctx = prev;
  return c;
}

// 环境暗度 + 光源挖出三圈台阶式亮区。
function darkness(alpha, lights, tone = '#120c16') {
  const layer = withLayer(() => {
    rect(0, 0, LW, LH, tone);
    ctx.globalCompositeOperation = 'destination-out';
    for (const L of lights) {
      for (const [k, a] of [[1, .35], [.72, .3], [.48, .35]]) {
        ctx.globalAlpha = a * (L.s ?? 1);
        disc(L.x, L.y, L.r * k, '#000', (L.ry ?? L.r) * k);
      }
    }
  });
  ctx.globalAlpha = alpha; ctx.drawImage(layer, 0, 0); ctx.globalAlpha = 1;
}
function tint(L, color, a = .1) {
  ctx.globalAlpha = a;
  for (const k of [1, .72, .48]) disc(L.x, L.y, L.r * k, color, (L.ry ?? L.r) * k);
  ctx.globalAlpha = 1;
}
function wash(color, a) { ctx.globalAlpha = a; rect(0, 0, LW, LH, color); ctx.globalAlpha = 1; }

// 视线发虚：1 级重影，2 级再降一半分辨率。
function blurLevel(level) {
  if (!level) return;
  const copy = withLayer(() => ctx.drawImage(pixel, 0, 0));
  if (level >= 2) {
    const small = document.createElement('canvas');
    small.width = LW / 2; small.height = LH / 2;
    const s = small.getContext('2d');
    s.drawImage(pixel, 0, 0, small.width, small.height);
    ctx.imageSmoothingEnabled = false;
    ctx.globalAlpha = .5; ctx.drawImage(small, 0, 0, LW, LH); ctx.globalAlpha = 1;
  }
  ctx.globalAlpha = .35; ctx.drawImage(copy, 2, 1); ctx.drawImage(copy, -1, 0); ctx.globalAlpha = 1;
}

// 镜头：w 只取 320/240/192/160/128/96/80，保证整数倍放大。
function present(cam = { x: 160, y: 90, w: 320 }, post) {
  const out = document.getElementById('scene');
  const b = out.getContext('2d', { alpha: false });
  b.imageSmoothingEnabled = false;
  const w = cam.w, h = w * 9 / 16;
  const sx = Math.max(0, Math.min(LW - w, Math.round(cam.x - w / 2)));
  const sy = Math.max(0, Math.min(LH - h, Math.round(cam.y - h / 2)));
  b.drawImage(pixel, sx, sy, w, h, 0, 0, 1920, 1080);
  if (post) post(b, { sx, sy, k: 1920 / w });
}
