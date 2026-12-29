'use strict';
// 跨分镜复用的道具：清单、勾叉、阴霾、问号、陶碗、海绵、鞭影、两种手。

const CHECK = ['......', '.....G', '....GG', 'G..GG.', 'GGGG..', '.GG...'];
const CROSS = ['R....R', 'RR..RR', '.RRRR.', '.RRRR.', 'RR..RR', 'R....R'];

// marks: 'v' 勾 / 'x' 叉 / '' 空；opts.faceDown 扣过去；opts.xTone 红叉亮度
function checklist(x, y, marks, opts = {}) {
  rect(x + 1, y + 2, 30, 50, '#00000040');
  if (opts.faceDown) {
    rect(x, y, 30, 50, '#4a3e34'); rect(x + 1, y + 1, 28, 48, '#b9a98e');
    rect(x + 2, y + 2, 26, 1, '#cbbca0');
    for (let i = 0; i < 4; i++) rect(x + 5, y + 12 + i * 9, 20, 1, '#a8987e');
    return;
  }
  rect(x, y, 30, 50, '#5a4a3a'); rect(x + 1, y + 1, 28, 48, '#e9dcc0');
  rect(x + 1, y + 1, 28, 4, '#c9b896'); rect(x + 11, y - 1, 8, 4, '#8a7a68');
  const red = { normal: '#c8433a', flash: '#ff6a5a', dim: '#8a4a44' }[opts.xTone || 'normal'];
  marks.forEach((m, i) => {
    const ry = y + 8 + i * 8;
    rect(x + 4, ry, 7, 7, '#5a4a3a'); rect(x + 5, ry + 1, 5, 5, '#f4ead4');
    rect(x + 14, ry + 2, 11, 2, '#a8987e'); rect(x + 14, ry + 5, 7, 1, '#c4b498');
    if (m === 'v') sprite(CHECK, { G: '#5f8a4e' }, x + 4, ry);
    if (m === 'x') sprite(CROSS, { R: red }, x + 4, ry);
  });
}

// k: 0 完整，1–3 消散程度
function gloom(cx, cy, k = 0) {
  const rows = ['...ddd...', '.ddmmmdd.', 'dmmmmmmmd', 'dmmmmmmmd', '.dmmmmmd.', '..ddddd..'];
  const keep = 1 - k * .3;
  const s = seed; reseed(cx * 31 + cy);
  rows.forEach((row, j) => [...row].forEach((c, i) => {
    if (c === '.' || rand() > keep) return;
    rect(cx - 4 + i + (k ? Math.round((rand() - .5) * k * 2) : 0), cy - 3 + j - k, 1, 1, c === 'd' ? '#211b26' : '#3d3445');
  }));
  seed = s;
}

const QMARK = ['.OOOOO.', 'OWWWWWO', 'OWWOWWO', 'OOOOWWO', '..OWWO.', '..OWWO.', '..OOOO.', '..OWWO.', '..OOOO.'];
function question(x, y) { sprite(QMARK, { O: '#211c24', W: '#f6f2ea' }, x, y); }

function bowl(cx, cy, opts = {}) {
  disc(cx + 1, cy + 3, 11, '#00000050', 4);
  disc(cx, cy + 2, 10, '#6e4a32', 5);
  disc(cx, cy, 10, '#b08060', 4);
  disc(cx, cy, 8, '#8a6040', 3);
  disc(cx, cy, 7, opts.warm ? '#f0dc96' : '#e8d890', 2);
  rect(cx - 4, cy - 1, 2, 1, '#ffffff');
  if (opts.ripple) { rect(cx - 5, cy, 3, 1, '#fff4c8'); rect(cx + 2, cy + 1, 3, 1, '#fff4c8'); rect(cx - 1, cy - 2, 2, 1, '#fff4c8'); }
  if (opts.reflect) { ctx.globalAlpha = .55; disc(cx + 2, cy, 2, opts.reflect, 1); ctx.globalAlpha = 1; }
}
function sponge(x, y, wet = false) {
  rect(x, y, 10, 6, '#5a4a30');
  rect(x + 1, y + 1, 8, 4, wet ? '#c9ad62' : '#e6cf8a');
  rect(x + 1, y + 1, 8, 1, wet ? '#e2c87a' : '#f4e2a6');
  for (const [i, j] of [[2, 2], [5, 3], [7, 2], [3, 4], [6, 4]]) rect(x + i, y + j, 1, 1, wet ? '#8a6e38' : '#a88a50');
  if (wet) { rect(x + 2, y + 1, 1, 1, '#ffffff'); rect(x + 7, y + 3, 1, 1, '#fff4c8'); }
}
function drop(x, y) { rect(x, y, 1, 2, '#f4ecc0'); rect(x, y + 2, 1, 1, '#d8c890'); }

function whipShadow(p0, p1, p2, alpha = .75) {
  ctx.globalAlpha = alpha;
  curve(p0, p1, p2, '#16141c', 3, 1);
  ctx.globalAlpha = 1;
}

// 粗线段：四边形手臂，放大后仍是像素边缘。
function band(x0, y0, x1, y1, w, fill) {
  const dx = x1 - x0, dy = y1 - y0, n = Math.hypot(dx, dy) || 1;
  const ox = -dy / n * w / 2, oy = dx / n * w / 2;
  polygon([[x0 + ox, y0 + oy], [x1 + ox, y1 + oy], [x1 - ox, y1 - oy], [x0 - ox, y0 - oy]], fill);
}

// 皇帝的手：从画面上方入画，(px,py) 是笔尖或手指位置。
function emperorHand(px, py, hold = 'quill') {
  const wx = px + 5, wy = py - 9;
  band(px + 34, -6, wx, wy, 13, '#5a3a5a');
  band(px + 34, -6, wx, wy, 11, '#efe9dc');
  band(px + 33, -6, wx + 2, wy - 1, 3, '#d8d0c0');
  band(wx + 3, wy - 2, wx - 1, wy + 2, 12, '#7a3a8a');
  rect(px + 1, py - 8, 9, 7, '#5a3a2a'); rect(px + 2, py - 7, 7, 5, '#d9a070'); rect(px + 2, py - 7, 7, 1, '#e8b888');
  if (hold === 'quill') {
    line(px, py, px + 12, py - 16, '#b8a890');
    for (let i = 4; i < 14; i++) rect(px + i, py - i - 2 - (i % 2), 2, 1, '#f4f0e6');
    rect(px, py, 1, 1, '#211c24');
  }
  if (hold === 'sponge') sponge(px - 1, py - 2, true);
}

// 现代人的手：从画面下方入画，衣服色与街景主角一致。
function heroHand(px, py, hold = 'pen') {
  const wx = px + 4, wy = py + 9;
  band(px + 14, 186, wx, wy, 12, '#18181b');
  band(px + 14, 186, wx, wy, 10, '#39393f');
  rect(px, py + 1, 9, 8, '#18181b'); rect(px + 1, py + 2, 7, 6, '#ffe078'); rect(px + 1, py + 2, 7, 1, '#fff0a8');
  if (hold === 'pen') { line(px - 2, py - 4, px + 4, py + 4, '#2a2a30'); rect(px - 2, py - 4, 1, 1, '#c8433a'); }
  if (hold === 'sponge') sponge(px, py - 3, true);
}
