// 把 behaviors.js 的正面动作按 30fps 采样成逻辑像素帧，供 Python 渲染使用。
const fs = require('node:fs');
const path = require('node:path');
const PixelIP = require(path.resolve(__dirname, '../../../素材库/IP/通用动作/pixel_ip_actions/behaviors.js'));
const out = {};
for (const [name, meta] of Object.entries(PixelIP.ACTIONS)) {
  const period = meta.duration;
  const n = Math.round(period * 30);
  out[name] = [];
  for (let i = 0; i < n; i++) {
    const f = PixelIP.frame(name, i / 30, {});
    out[name].push({ ground: f.ground, w: f.width, h: f.height, cells: f.cells.map(c => [c.x, c.y, c.color]) });
  }
}
const neutral = PixelIP.frame('idle', 0, { neutral: true });
out.neutral = [{ ground: neutral.ground, w: neutral.width, h: neutral.height, cells: neutral.cells.map(c => [c.x, c.y, c.color]) }];
fs.writeFileSync(path.join(__dirname, 'cache', 'front_actions.json'), JSON.stringify(out));
console.log(Object.entries(out).map(([k, v]) => `${k}:${v.length}`).join(' '), 'ground', neutral.ground);
