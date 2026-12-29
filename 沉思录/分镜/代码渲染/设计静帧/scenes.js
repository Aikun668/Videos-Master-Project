'use strict';
// 三个场景：古罗马书桌（分镜 2）、现代书桌（分镜 3）、黄昏街道（分镜 4）。

// ---------- 分镜 2：古罗马书桌 ----------
const CANDLE = { x: 251, y: 58 };
const ROMAN_LIST = { x: 196, y: 88 };

function romanRoom() {
  rect(0, 0, LW, 62, '#241c24');
  for (let y = 0, row = 0; y < 62; y += 6, row++) {
    for (let x = row % 2 ? -7 : 0; x < LW; x += 14) {
      rect(x, y, 13, 5, ['#2e232c', '#33272f', '#2a2029'][Math.floor(rand() * 3)]);
    }
  }
  rect(0, 60, LW, 120, '#8e4e36');
  for (let y = 66; y < LH; y += 6) {
    for (let x = Math.floor(rand() * -20); x < LW;) {
      const len = 18 + Math.floor(rand() * 40);
      rect(x, y, len, 1, '#7a4030');
      if (rand() > .6) rect(x + 4, y - 2, 6 + Math.floor(rand() * 10), 1, '#a26740');
      x += len + 6 + Math.floor(rand() * 10);
    }
  }
  rect(0, 60, LW, 2, '#4a2418'); rect(0, 62, LW, 1, '#b07050');
}
function laurel(cx = 70, cy = 74) {
  disc(cx, cy + 2, 15, '#00000038', 6);
  for (let i = 0; i < 24; i++) {
    if (i === 6 || i === 7) continue;
    const a = i / 24 * Math.PI * 2;
    rect(Math.round(cx + Math.cos(a) * 13) - 1, Math.round(cy + Math.sin(a) * 5), 3, 2, ['#6f7a2e', '#9a9438', '#c8a848'][i % 3]);
  }
}
function candle(lit = true, tilt = 0) {
  disc(250, 86, 9, '#3a2a24', 3); disc(250, 85, 8, '#7a5a44', 2);
  rect(247, 66, 7, 19, '#e8dcc0'); rect(247, 66, 2, 19, '#f6eedc'); rect(252, 66, 2, 19, '#c8b898');
  rect(248, 66, 5, 1, '#fff6e0'); rect(250, 63, 1, 3, '#211c24');
  if (!lit) return;
  rect(249 + tilt, 55, 3, 8, '#f0ae59'); rect(250 + tilt, 57, 1, 5, '#ffe1a0'); rect(250 + tilt * 2, 53, 1, 2, '#f0ae59');
}
function inkRow(x0, x1, y, frac = 1) {
  const end = x0 + (x1 - x0) * frac;
  let x = x0;
  while (x < end) {
    const len = Math.min(3 + Math.floor(rand() * 6), Math.ceil(end - x));
    rect(x, y, len, 1, '#342b36');
    x += len + 2;
  }
  return Math.min(Math.round(end), x1);
}
// lines: 右页已写满的行号列表；partial: {row, frac}；返回笔尖位置
function book({ lines = [], partial = null } = {}) {
  rect(97, 79, 96, 58, '#00000040'); rect(96, 77, 96, 58, '#4a2418');
  for (const px of [99, 145]) {
    rect(px, 79, 44, 54, '#e4ae6a'); rect(px, 79, 44, 2, '#f0c080');
    rect(px === 99 ? 139 : 145, 79, 4, 54, '#d29968'); rect(px, 132, 44, 1, '#b88050');
  }
  rect(143, 78, 2, 56, '#7a4a30');
  const s = seed; reseed(77);
  for (let i = 0; i < 7; i++) inkRow(103, 137, 85 + i * 7);
  let tip = { x: 151, y: 85 };
  for (const r of lines) { inkRow(151, 185, 85 + r * 7); tip = { x: 185, y: 85 + r * 7 }; }
  if (partial) tip = { x: inkRow(151, 185, 85 + partial.row * 7, partial.frac), y: 85 + partial.row * 7 };
  seed = s;
  return tip;
}
function coldShadow(extent, alpha = .7) {
  const tip = Math.round(98 * extent);
  const layer = withLayer(() => {
    rect(-20, 82, tip - 12 + 20, 46, '#3a3f5c');
    [[84, 0], [93, 3], [102, 1], [111, 6]].forEach(([y, back]) => {
      for (let x = tip - 16; x < tip - back; x++) rect(x, y + (x % 3 === 0 ? 1 : 0), 1, 6, '#3a3f5c');
    });
    for (let x = tip - 30; x < tip - 18; x++) rect(x, 122 + Math.floor((x - tip + 30) / 3), 1, 6, '#3a3f5c');
  });
  ctx.globalAlpha = alpha; ctx.drawImage(layer, 0, 0); ctx.globalAlpha = 1;
}

/**
 * @param {object} o 古罗马书桌的状态，字段见各镜头配置
 */
function romanScene(o = {}) {
  reseed(0x51a2);
  romanRoom();
  laurel();
  candle(o.lit !== false, o.tilt || 0);
  const tip = book(o.book || {});
  if (o.cold) coldShadow(o.cold);
  if (o.list) checklist(ROMAN_LIST.x, ROMAN_LIST.y, o.list, { xTone: o.xTone });
  if (o.bowl) bowl(64, 140, { ripple: o.ripple });
  if (o.sponge) sponge(o.sponge[0], o.sponge[1], true);
  if (o.drop) drop(...o.drop);
  if (o.hand) emperorHand(o.hand.x ?? tip.x, o.hand.y ?? tip.y, o.hand.hold);
  const r = o.glow ?? 170;
  darkness(o.dark ?? .72, r ? [{ x: CANDLE.x, y: CANDLE.y, r, ry: r * .72, s: o.glowS ?? 1 }] : []);
  if (r) tint({ x: CANDLE.x, y: CANDLE.y, r, ry: r * .72 }, '#f0ae59', .1);
  if (o.cool) { wash('#7f93b8', o.cool * .4); darkness(o.cool * .35, [{ x: 211, y: 112, r: 40, ry: 34 }], '#0c1020'); }
  (o.gloom || []).forEach(([x, y, k]) => gloom(x, y, k));
  if (o.redPop) checklistRed(ROMAN_LIST, o.redPop);
  (o.q || []).forEach(([x, y]) => question(x, y));
}
// 在光照之后重画红叉，让它成为画面里最亮的东西。
function checklistRed(at, tone) {
  sprite(CROSS, { R: tone === 'flash' ? '#ff6a5a' : '#e0483c' }, at.x + 4, at.y + 8 + 2 * 8);
}

// ---------- 分镜 3：现代书桌 ----------
const LAMP = {
  down: { head: [[238, 40], [250, 36], [252, 46], [240, 52]], bulb: [241, 50], t: { x: 160, y: 112, r: 50, ry: 28 } },
  normal: { head: [[236, 38], [250, 36], [250, 46], [238, 48]], bulb: [239, 46], t: { x: 165, y: 116, r: 78, ry: 44 } },
  away: { head: [[232, 36], [246, 33], [244, 44], [233, 47]], bulb: [234, 45], t: { x: 88, y: 112, r: 56, ry: 32 } },
};
const MOD_LIST = { x: 145, y: 90 };

function modernRoom() {
  rect(0, 0, LW, 72, '#2b2a38');
  for (let x = 20; x < LW; x += 40) rect(x, 0, 1, 70, '#25242f');
  rect(0, 70, LW, 110, '#5a5560'); rect(0, 70, LW, 2, '#7a7280'); rect(0, 72, LW, 1, '#3a3640');
  for (let y = 78; y < LH; y += 7) {
    for (let x = Math.floor(rand() * -30); x < LW;) {
      const len = 20 + Math.floor(rand() * 50);
      rect(x, y, len, 1, '#544f5a');
      x += len + 8 + Math.floor(rand() * 16);
    }
  }
}
function lamp(mode) {
  const L = LAMP[mode];
  disc(262, 95, 11, '#00000040', 3); disc(262, 94, 10, '#2a2a30', 3); rect(254, 90, 16, 4, '#3a3a44');
  line(262, 90, 274, 50, '#4a4a56', 2); line(274, 50, 246, 40, '#4a4a56', 2);
  rect(273, 49, 3, 3, '#6a6a76');
  polygon(L.head, '#3a3a44');
  rect(L.bulb[0] - 2, L.bulb[1], 5, 2, '#c9d6ec');
}
function alarmClock(dim, ring) {
  const d = ring ? 1 : 0, x = 80 + d;
  rect(75, 92, 2, 2, '#2a2a30'); rect(84, 92, 2, 2, '#2a2a30');
  disc(x - 5, 79, 2, dim ? '#7a6a48' : '#c8a040'); disc(x + 5, 79, 2, dim ? '#7a6a48' : '#c8a040');
  disc(x, 86, 6, '#2a2a30'); disc(x, 86, 5, dim ? '#9a948a' : '#e8e0cc');
  rect(x, 83, 1, 3, '#211c24'); rect(x, 86, 3, 1, '#211c24');
  if (ring) for (const [lx, ly] of [[68, 80], [67, 84], [92, 80], [93, 84]]) rect(lx, ly, 3, 1, '#f6f2ea');
}
function phone(state, x = 106, y = 124) {
  rect(x + 1, y + 1, 10, 16, '#00000040');
  if (state === 'down') { rect(x, y, 10, 16, '#2a2a30'); rect(x + 1, y + 1, 8, 14, '#3a3a42'); rect(x + 2, y + 2, 2, 2, '#111114'); return; }
  rect(x, y, 10, 16, '#111114'); rect(x + 1, y + 1, 8, 14, state === 'on' ? '#9fd3e6' : '#22222a');
}
function shoes(dim) {
  const body = dim ? '#7a5048' : '#d0573f', edge = dim ? '#4a3430' : '#8a3424', sole = dim ? '#a8a4a0' : '#f2eee6';
  for (const [x, y] of [[220, 134], [231, 140]]) {
    rect(x, y + 5, 17, 3, sole); rect(x + 1, y, 10, 6, edge); rect(x + 2, y + 1, 8, 4, body);
    rect(x + 9, y + 3, 7, 3, edge); rect(x + 10, y + 3, 5, 2, body); rect(x + 3, y + 2, 5, 1, sole);
  }
}
function wallX(scale) {
  const L = 3 * scale, t = Math.max(2, Math.round(scale * 1.2));
  ctx.globalAlpha = .6;
  line(160 - L, 34 - L, 160 + L, 34 + L, '#14121a', t); line(160 + L, 34 - L, 160 - L, 34 + L, '#14121a', t);
  ctx.globalAlpha = 1;
}

/**
 * @param {object} o 现代书桌的状态，字段见各镜头配置
 */
function modernScene(o = {}) {
  reseed(0x3c11);
  modernRoom();
  const L = LAMP[o.lamp || 'normal'];
  if (o.xWall) wallX(o.xWall);
  if (o.whipWall) whipShadow(...o.whipWall, .55);
  alarmClock(o.dim, o.ring);
  phone(o.phone || 'off', ...(o.phoneAt || []));
  shoes(o.dim);
  checklist(MOD_LIST.x, MOD_LIST.y, o.list || ['v', 'v', 'x', '', ''], { faceDown: o.faceDown, xTone: o.xTone });
  if (o.bowl) bowl(100, 118, { warm: o.warm > .5 });
  if (o.sponge) sponge(...o.sponge, true);
  if (o.drop) drop(...o.drop);
  if (o.hand) heroHand(o.hand.x, o.hand.y, o.hand.hold);
  lamp(o.lamp || 'normal');
  const warm = o.warm || 0, color = warm > .5 ? '#f0ae59' : '#7f93b8';
  ctx.globalAlpha = .07; polygon([L.bulb, [L.t.x - L.t.r * .9, L.t.y], [L.t.x + L.t.r * .9, L.t.y]], color); ctx.globalAlpha = 1;
  const lights = [{ ...L.t, s: o.flash ? 1.25 : 1 }, { x: L.bulb[0], y: L.bulb[1], r: 10 }];
  if (o.wallLight) lights.push({ x: 160, y: 36, r: 90, ry: 40, s: .7 });
  if (o.candleEdge) lights.push({ x: -30, y: 104, r: 92, ry: 70 });
  if (o.bowlHalo) lights.push({ x: 104, y: 116, r: 18, ry: 12 });
  if (o.phone === 'on') lights.push({ x: 111, y: 132, r: 14, ry: 12, s: .7 });
  darkness(o.dark ?? .58, lights);
  tint(L.t, color, warm > .5 ? .16 : .12);
  if (warm <= .5) wash('#3a4a7a', .1); else wash('#f0ae59', .05);
  if (o.candleEdge) tint({ x: -30, y: 104, r: 92, ry: 70 }, '#f0ae59', .16);
  if (o.bowlHalo) tint({ x: 104, y: 116, r: 18, ry: 12 }, '#f0ae59', .2);
  if (o.whipDesk) whipShadow(...o.whipDesk, .7);
  if (o.xRed) sprite(CROSS, { R: '#e0483c' }, MOD_LIST.x + 4, MOD_LIST.y + 8 + 2 * 8);
  blurLevel(o.blur || 0);
}

// ---------- 分镜 4：黄昏街道（样片原样） ----------
const door = { x: 277, y: 70, width: 22, height: 30 };
const sidewalk = { top: 106, bottom: 147, ground: 132 };
const PANES = [[243, 72, 6, 6], [251, 72, 6, 6], [243, 79, 6, 7], [251, 79, 6, 7]];
const WALK = (() => {
  const rows = [...poses.stand];
  const i = rows.findIndex(r => r.includes('#####..#####'));
  rows[i] = '.............#####...#####';
  rows[i + 1] = '............#bbb#.....#bbb#';
  return rows;
})();

function hero(rows, x, dy = 0) { sprite(rows, poses.colors, x, sidewalk.ground - 27 + dy); }
function bubble(level) {
  rect(150, 90, 20, 13, '#211c24'); rect(151, 91, 18, 11, '#f6f2ea');
  rect(150, 90, 1, 1, '#00000000');
  rect(148, 104, 2, 2, '#211c24'); rect(149, 104, 1, 1, '#f6f2ea'); rect(146, 107, 1, 1, '#211c24');
  if (level === 'line') { rect(154, 96, 12, 1, '#3d3445'); return; }
  const n = { mess1: 5, mess2: 12, mess3: 24 }[level];
  const s = seed; reseed(909);
  let px = 158, py = 96;
  for (let i = 0; i < n; i++) {
    const nx = 153 + Math.floor(rand() * 14), ny = 92 + Math.floor(rand() * 9);
    line(px, py, nx, ny, '#3d3445'); px = nx; py = ny;
  }
  seed = s;
}

/**
 * @param {object} o 街道的状态，字段见各镜头配置
 */
function streetScene(o = {}) {
  GLOW = o.glow ?? 1;
  reseed(0x9a1856);
  garden(); paving(); cottage();
  PANES.forEach(([x, y, w, h], i) => {
    if (o.panes && !o.panes[i]) { rect(x, y, w, h, '#6a3e2c'); rect(x, y, w, 1, '#7a4a34'); }
  });
  if (o.path) {
    polygon([[o.path, 125], [228, 118], [262, 118], [268, 136], [o.path - 4, 136]],
      gradient(o.path, 0, 262, 0, [[0, '#f4cb8030'], [1, '#f4cb8050']]));
  }
  if (o.whipFaint) whipShadow([118, 76], [156, 84], [138, 104], .3);
  overlay();
  shadow(145, sidewalk.ground, 18);
  hero(poses.sit, 124 + (o.lean || 0), o.dy || 0);
  if (o.heroLit) rect(131, 124, 22, 8, '#ffe1a01c');
  if (o.heroB) {
    const rows = { reach: poses.reach, stand: poses.stand, walk: WALK }[o.heroB.pose];
    shadow(o.heroB.x + 21, sidewalk.ground, 16);
    hero(rows, o.heroB.x);
  }
  if (o.calm) { ctx.globalAlpha = .3; for (const k of [1, .75, .5]) disc(141, 119, 18 * k, '#ffe1a0', 15 * k); ctx.globalAlpha = 1; }
  if (o.gloom) gloom(141, 100, o.gloom[0]);
  if (o.bubble) bubble(o.bubble);
}
