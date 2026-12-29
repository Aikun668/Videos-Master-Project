'use strict';
// 每个镜头一张代表静帧：draw 画 320×180 逻辑画面，cam 决定取景。
const OLD = ['v', 'v', 'x', '', ''];
const NEW4 = ['v', 'v', 'v', 'v', ''];
const LINES4 = [0, 1, 2, 3];
const BOOK_CAM = { x: 146, y: 104, w: 128 };
const MOD_BASE = { list: OLD, xRed: true };
const STREET_MID = { x: 140, y: 105, w: 240 };

const SHOTS = {
  // 分镜 2
  '2A-1': { cam: { x: 160, y: 90, w: 320 }, draw: () => romanScene({ glow: 150 }) },
  '2A-2': { cam: BOOK_CAM, draw: () => romanScene({ book: { lines: [0, 1, 2], partial: { row: 3, frac: .7 } }, hand: { hold: 'quill' } }) },
  '2B-1': { cam: { x: 170, y: 100, w: 192 }, draw: () => romanScene({ book: { lines: LINES4 }, list: OLD, xTone: 'flash', redPop: 'flash', gloom: [[202, 79, 0], [211, 77, 0], [220, 79, 0]] }) },
  '2B-2': { cam: { x: 170, y: 100, w: 192 }, draw: () => romanScene({ book: { lines: LINES4 }, list: OLD, glow: 190, gloom: [[211, 77, 2], [220, 79, 0]] }) },
  '2B-3': { cam: { x: 211, y: 108, w: 96 }, draw: () => romanScene({ book: { lines: LINES4 }, list: NEW4, glow: 185, hand: { x: 203, y: 131, hold: 'quill' } }) },
  '2C-1': { cam: BOOK_CAM, draw: () => romanScene({ tilt: 1, book: { lines: LINES4, partial: { row: 5, frac: .4 } }, hand: { hold: 'quill' } }) },
  '2C-2': { cam: { x: 130, y: 104, w: 192 }, draw: () => romanScene({ glow: 240, cold: 1, book: { lines: [0, 1, 2, 3, 5] }, list: NEW4, hand: { x: 178, y: 98, hold: 'quill' } }) },
  '2C-3': { cam: { x: 96, y: 128, w: 160 }, draw: () => romanScene({ glow: 250, cold: 1, book: { lines: [0, 1, 2, 3, 5] }, bowl: true, ripple: true, drop: [64, 133], hand: { x: 60, y: 124, hold: 'sponge' } }) },
  '2D-1': { cam: { x: 160, y: 90, w: 320 }, draw: () => romanScene({ glow: 250, cold: 1, book: { lines: [0, 1, 2, 3, 5] }, list: NEW4, bowl: true, sponge: [76, 140], q: [[40, 70], [61, 123]] }) },
  '2D-2': { cam: { x: 211, y: 112, w: 96 }, draw: () => romanScene({ book: { lines: [0, 1, 2, 3, 5] }, list: OLD, glow: 0, dark: .45, cool: 1, redPop: 'normal' }) },

  // 分镜 3
  '3A-1': { cam: { x: 160, y: 90, w: 320 }, draw: () => modernScene({ ...MOD_BASE }) },
  '3A-2': { cam: { x: 160, y: 96, w: 320 }, draw: () => modernScene({ ...MOD_BASE, lamp: 'down', dark: .8 }) },
  '3A-3': { cam: { x: 120, y: 110, w: 160 }, draw: () => modernScene({ ...MOD_BASE, lamp: 'down', ring: true, phone: 'on', hand: { x: 112, y: 140, hold: 'none' } }) },
  '3A-4': { cam: { x: 160, y: 70, w: 192 }, draw: () => modernScene({ ...MOD_BASE, lamp: 'down', xWall: 8, wallLight: true }) },
  '3B-1': { cam: { x: 160, y: 90, w: 320 }, draw: () => modernScene({ ...MOD_BASE, lamp: 'down', wallLight: true, whipWall: [[150, -2], [176, 30], [160, 84]] }) },
  '3B-2': { cam: { x: 160, y: 105, w: 160 }, draw: () => modernScene({ list: ['v', 'v', 'x', 'v', ''], xRed: true, lamp: 'down', whipDesk: [[150, -2], [182, 40], [166, 84]], hand: { x: 153, y: 137, hold: 'pen' } }) },
  '3B-3': { cam: { x: 160, y: 105, w: 160 }, draw: () => modernScene({ faceDown: true, lamp: 'down', flash: true, whipDesk: [[150, -2], [196, 60], [176, 118]], hand: { x: 150, y: 164, hold: 'none' }, blur: 1 }) },
  '3B-4': { cam: { x: 190, y: 112, w: 240 }, draw: () => modernScene({ faceDown: true, lamp: 'away', dim: true, whipDesk: [[236, -2], [252, 60], [228, 128]], blur: 2 }) },
  '3C-1': { cam: { x: 160, y: 90, w: 320 }, draw: () => modernScene({ faceDown: true, lamp: 'away', dim: true, candleEdge: true, whipWall: [[150, -2], [160, 8], [156, 22]], blur: 1 }) },
  '3C-2': { cam: { x: 160, y: 90, w: 320 }, draw: () => modernScene({ faceDown: true, lamp: 'away', dim: true, bowl: true, sponge: [112, 116], phoneAt: [112, 146], bowlHalo: true, blur: 1 }) },
  '3C-3': { cam: { x: 104, y: 118, w: 80 }, draw: () => { modernScene({ faceDown: true, lamp: 'away', dim: true, sponge: [112, 116], phoneAt: [112, 146], bowlHalo: true }); bowl(100, 118, { ripple: true, reflect: '#f0ae59' }); blurLevel(1); } },
  '3D-1': { cam: { x: 160, y: 90, w: 320 }, draw: () => modernScene({ faceDown: true, lamp: 'normal', warm: 1, dim: true, bowl: true, sponge: [112, 116], phoneAt: [112, 146], blur: 1 }) },
  '3D-2': { cam: { x: 112, y: 116, w: 160 }, draw: () => modernScene({ faceDown: true, warm: 1, bowl: true, phoneAt: [112, 146], hand: { x: 108, y: 96, hold: 'sponge' }, drop: [113, 108], blur: 2 }) },
  '3D-3': { cam: { x: 160, y: 90, w: 320 }, draw: () => modernScene({ faceDown: true, warm: 1, bowl: true, sponge: [112, 116], phoneAt: [112, 146] }) },

  // 分镜 4
  '4A-1': { cam: { x: 160, y: 90, w: 320 }, draw: () => streetScene({ glow: .5, panes: [0, 0, 0, 0] }) },
  '4A-2': { cam: STREET_MID, draw: () => streetScene({ glow: .5, panes: [0, 0, 0, 0], bubble: 'mess3', dy: 1 }) },
  '4A-3': { cam: STREET_MID, draw: () => streetScene({ glow: .5, panes: [0, 0, 0, 0], bubble: 'mess3', whipFaint: true }) },
  '4A-4': { cam: { x: 140, y: 108, w: 160 }, draw: () => streetScene({ glow: .5, panes: [0, 0, 0, 0], bubble: 'line', calm: true }) },
  '4B-1': { cam: { x: 230, y: 90, w: 240 }, draw: () => streetScene({ glow: .75, panes: [0, 0, 0, 0] }) },
  '4B-2': { cam: { x: 250, y: 82, w: 80 }, draw: () => streetScene({ glow: .9, panes: [1, 1, 1, 0] }) },
  '4B-3': { cam: { x: 160, y: 90, w: 320 }, draw: () => streetScene({ path: 140, heroLit: true }) },
  '4C-1': { cam: { x: 150, y: 108, w: 240 }, draw: () => streetScene({ path: 140, heroLit: true, lean: 1 }) },
  '4C-2': { cam: { x: 150, y: 108, w: 240 }, draw: () => streetScene({ path: 140, heroLit: true, gloom: [1] }) },
  '4C-3': { cam: { x: 160, y: 90, w: 320 }, draw: () => streetScene({ glow: 1.3, path: 140, heroLit: true, lean: 1, heroB: { pose: 'walk', x: 228 } }) },
  '4D-1': { cam: { x: 150, y: 110, w: 240 }, draw: () => streetScene({ path: 140, heroLit: true, heroB: { pose: 'reach', x: 148 } }) },
  '4D-2': { cam: { x: 160, y: 90, w: 320 }, draw: () => streetScene({ path: 140, heroLit: true, heroB: { pose: 'reach', x: 148 } }) },
};

const id = new URLSearchParams(location.search).get('id') || '4D-2';
const shot = SHOTS[id];
if (!shot) throw new Error(`未知镜头 ${id}`);
shot.draw();
present(shot.cam);
window.SHOT_IDS = Object.keys(SHOTS);
window.RENDERED = id;
