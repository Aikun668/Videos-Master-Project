// 三套风格共用的几何：画布、随机数、雕像、人物
const W = 1080, H = 1920;

function rng(seed) {
  let s = seed >>> 0;
  return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
}

// 沿椭圆弧排布的卷发/卷须
function curlsArc({ cx, cy, rx, ry, a0, a1, n, rMin, rMax, rows = 2, inset = 55, seed = 1 }) {
  const r = rng(seed), out = [];
  for (let row = 0; row < rows; row++) {
    const k = row * inset, count = n - row;
    for (let i = 0; i < count; i++) {
      const t = (i + (row ? 0.5 : 0)) / (n - 1);
      const a = (a0 + (a1 - a0) * t) * Math.PI / 180;
      out.push({
        x: cx + (rx - k) * Math.cos(a) + (r() - 0.5) * 16,
        y: cy + (ry - k) * Math.sin(a) + (r() - 0.5) * 16,
        r: rMin + (rMax - rMin) * r(),
      });
    }
  }
  return out;
}

// 罗马皇帝式胸像，正面俯视，中心 (cx, cy)，基准尺寸 rx=290 ry=370
function statueGeometry(cx = 540, cy = 640) {
  const p = (x, y) => `${cx + x},${cy + y}`;
  return {
    head: { cx, cy, rx: 290, ry: 370 },
    hair: curlsArc({ cx, cy: cy - 10, rx: 300, ry: 372, a0: 186, a1: 354, n: 21, rMin: 34, rMax: 48, rows: 3, inset: 42, seed: 7 }),
    beard: curlsArc({ cx, cy: cy + 25, rx: 268, ry: 362, a0: 10, a1: 170, n: 19, rMin: 30, rMax: 44, rows: 3, inset: 48, seed: 11 }),
    brows: [`M${p(-215, -95)} Q${p(-110, -140)} ${p(-20, -85)}`, `M${p(215, -95)} Q${p(110, -140)} ${p(20, -85)}`],
    sockets: [{ x: cx - 105, y: cy - 30, rx: 88, ry: 52 }, { x: cx + 105, y: cy - 30, rx: 88, ry: 52 }],
    eyes: [{ x: cx - 105, y: cy - 24, rx: 56, ry: 30 }, { x: cx + 105, y: cy - 24, rx: 56, ry: 30 }],
    lids: [`M${p(-165, -34)} Q${p(-105, -70)} ${p(-45, -34)}`, `M${p(165, -34)} Q${p(105, -70)} ${p(45, -34)}`],
    nose: `M${p(-18, -45)} L${p(-38, 125)} Q${p(0, 152)} ${p(38, 125)} L${p(18, -45)} Z`,
    noseRidge: `M${p(0, -60)} L${p(0, 120)}`,
    nostril: { x: cx, y: cy + 150, rx: 52, ry: 14 },
    moustache: `M${p(-95, 195)} Q${p(0, 150)} ${p(95, 195)} Q${p(45, 212)} ${p(0, 192)} Q${p(-45, 212)} ${p(-95, 195)} Z`,
    mouth: `M${p(-58, 232)} Q${p(0, 220)} ${p(58, 232)}`,
    shoulders: `M-60,${cy + 900} C80,${cy + 420} 320,${cy + 360} ${cx},${cy + 360} C760,${cy + 360} 1000,${cy + 420} 1140,${cy + 900} L1140,${cy + 1300} L-60,${cy + 1300} Z`,
    folds: [
      `M${p(-330, 430)} Q${p(-250, 520)} ${p(-300, 640)}`,
      `M${p(-170, 380)} Q${p(-120, 500)} ${p(-170, 660)}`,
      `M${p(170, 380)} Q${p(120, 500)} ${p(170, 660)}`,
      `M${p(330, 430)} Q${p(250, 520)} ${p(300, 640)}`,
    ],
  };
}

// 人物：本地坐标，原点在脚底中心，身高约 260
const FIG = {
  // 背影，站立仰望
  backStandParts: {
    legs: ['M-32,-125 L-8,-125 L-12,-3 L-32,-3 Z', 'M8,-125 L32,-125 L32,-3 L12,-3 Z'],
    shoes: [{ x: -22, y: -3, rx: 15, ry: 6 }, { x: 22, y: -3, rx: 15, ry: 6 }],
    torso: 'M-40,-118 C-45,-160 -44,-196 -32,-212 C-18,-221 18,-221 32,-212 C44,-196 45,-160 40,-118 C26,-113 -26,-113 -40,-118 Z',
    arms: ['M-36,-204 C-50,-186 -51,-152 -42,-130', 'M36,-204 C50,-186 51,-152 42,-130'],
    hood: { x: 0, y: -213, rx: 27, ry: 12 },
    head: { x: 0, y: -240, r: 21 },
  },
  // 背影，散步
  backWalkParts: {
    legs: ['M-32,-125 L-8,-125 L-14,-3 L-34,-3 Z', 'M8,-125 L32,-125 L30,-16 L12,-14 Z'],
    shoes: [{ x: -24, y: -3, rx: 15, ry: 6 }, { x: 21, y: -14, rx: 12, ry: 6 }],
    torso: 'M-40,-118 C-45,-160 -44,-196 -32,-212 C-18,-221 18,-221 32,-212 C44,-196 45,-160 40,-118 C26,-113 -26,-113 -40,-118 Z',
    arms: ['M-36,-204 C-52,-186 -52,-152 -40,-132', 'M36,-204 C52,-186 52,-152 40,-132'],
    hood: { x: 0, y: -213, rx: 27, ry: 12 },
    head: { x: 0, y: -237, r: 21 },
  },
  // 侧面抱膝坐（面朝右），高约 220
  sit: {
    body: 'M-78,0 C-92,-55 -78,-120 -40,-160 C-18,-182 20,-182 40,-165 L62,-150 C78,-144 80,-128 74,-112 L72,-8 C74,0 98,-2 98,0 Z',
    arm: 'M-22,-150 Q20,-118 66,-98',
    head: { x: 38, y: -182, r: 31 },
  },
  // 侧面半蹲伸手（面朝左），高约 220
  crouch: {
    torso: 'M38,-62 C44,-122 22,-178 -4,-188 C-30,-184 -38,-152 -32,-120 L-20,-60 Z',
    legs: ['M0,-70 L-48,-98 L-48,-6', 'M22,-70 L42,-10 L98,-10'],
    arm: 'M-12,-166 Q-62,-142 -108,-118',
    hand: { x: -114, y: -115, r: 13 },
    head: { x: -14, y: -210, r: 29 },
  },
};

// 把人物部件渲染成 SVG，fill/stroke 由调用方决定
function renderBackFigure(parts, { x, y, s = 1, fill, extra = '' }) {
  const e = (o, r = o.rx) => `<ellipse cx="${o.x}" cy="${o.y}" rx="${r}" ry="${o.ry}"/>`;
  return `<g transform="translate(${x},${y}) scale(${s})" fill="${fill}" ${extra}>
    ${parts.legs.map(d => `<path d="${d}"/>`).join('')}
    ${parts.shoes.map(o => e(o)).join('')}
    ${parts.arms.map(d => `<path d="${d}" fill="none" stroke="${fill}" stroke-width="19" stroke-linecap="round"/>`).join('')}
    <path d="${parts.torso}"/>
    ${e(parts.hood)}
    <circle cx="${parts.head.x}" cy="${parts.head.y}" r="${parts.head.r}"/>
  </g>`;
}

// 链条：沿二次贝塞尔排列小椭圆
function chainLinks(x0, y0, cx, cy, x1, y1, n, size = 9) {
  const out = [];
  for (let i = 0; i <= n; i++) {
    const t = i / n, u = 1 - t;
    const x = u * u * x0 + 2 * u * t * cx + t * t * x1;
    const y = u * u * y0 + 2 * u * t * cy + t * t * y1;
    const dx = 2 * u * (cx - x0) + 2 * t * (x1 - cx), dy = 2 * u * (cy - y0) + 2 * t * (y1 - cy);
    const ang = Math.atan2(dy, dx) * 180 / Math.PI + (i % 2 ? 90 : 0);
    out.push({ x, y, ang, rx: size, ry: size * 0.55 });
  }
  return out;
}

function mount(svgInner, bg = '#000') {
  document.body.style.cssText = `margin:0;background:${bg};`;
  document.body.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">${svgInner}</svg>`;
}

// 胶片颗粒（叠加层）
function grainLayer(id, opacity = 0.12, freq = 0.85, blend = 'overlay') {
  return `<filter id="${id}" x="0" y="0" width="100%" height="100%">
      <feTurbulence type="fractalNoise" baseFrequency="${freq}" numOctaves="2" seed="4" stitchTiles="stitch"/>
      <feColorMatrix type="saturate" values="0"/>
    </filter>
    <rect width="${W}" height="${H}" filter="url(#${id})" opacity="${opacity}" style="mix-blend-mode:${blend}"/>`;
}

// 雕像高度图：白=凸起，黑=凹陷。配合 reliefFilter 用光照滤镜渲染出浮雕质感
function statueHeightmap(g, { shoulders = true } = {}) {
  const dome = c => `<circle cx="${c.x}" cy="${c.y}" r="${c.r}" fill="url(#hDome)"/>`;
  return `
  <defs>
    <radialGradient id="hDome" cx=".42" cy=".38" r=".62"><stop offset="0" stop-color="#fff"/><stop offset=".7" stop-color="#9a9a9a"/><stop offset="1" stop-color="#3a3a3a"/></radialGradient>
    <radialGradient id="hHead" cx=".5" cy=".42" r=".58"><stop offset="0" stop-color="#e6e6e6"/><stop offset=".78" stop-color="#9c9c9c"/><stop offset="1" stop-color="#4a4a4a"/></radialGradient>
    <radialGradient id="hShoulder" cx=".5" cy=".05" r=".9"><stop offset="0" stop-color="#bdbdbd"/><stop offset="1" stop-color="#3c3c3c"/></radialGradient>
    <radialGradient id="hEye" cx=".5" cy=".4" r=".6"><stop offset="0" stop-color="#e4e4e4"/><stop offset="1" stop-color="#6c6c6c"/></radialGradient>
    <filter id="hb8" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="8"/></filter>
    <filter id="hb3" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3"/></filter>
  </defs>
  ${shoulders ? `<path d="${g.shoulders}" fill="url(#hShoulder)"/>
  ${g.folds.map(d => `<path d="${d}" fill="none" stroke="#2a2a2a" stroke-width="26" filter="url(#hb8)"/>`).join('')}` : ''}
  ${g.hair.map(dome).join('')}
  <ellipse cx="${g.head.cx}" cy="${g.head.cy}" rx="${g.head.rx}" ry="${g.head.ry}" fill="url(#hHead)"/>
  <ellipse cx="${g.head.cx - 160}" cy="${g.head.cy + 90}" rx="90" ry="70" fill="#f0f0f0" opacity=".35" filter="url(#hb8)"/>
  <ellipse cx="${g.head.cx + 160}" cy="${g.head.cy + 90}" rx="90" ry="70" fill="#f0f0f0" opacity=".35" filter="url(#hb8)"/>
  ${g.beard.map(dome).join('')}
  ${g.brows.map(d => `<path d="${d}" fill="none" stroke="#fff" stroke-width="30" stroke-linecap="round" filter="url(#hb8)"/>`).join('')}
  ${g.sockets.map(s => `<ellipse cx="${s.x}" cy="${s.y}" rx="${s.rx}" ry="${s.ry}" fill="#303030" filter="url(#hb8)"/>`).join('')}
  ${g.eyes.map(e => `<ellipse cx="${e.x}" cy="${e.y}" rx="${e.rx}" ry="${e.ry}" fill="url(#hEye)" filter="url(#hb3)"/>`).join('')}
  ${g.lids.map(d => `<path d="${d}" fill="none" stroke="#f4f4f4" stroke-width="10" stroke-linecap="round" filter="url(#hb3)"/>`).join('')}
  <path d="${g.nose}" fill="#ececec" filter="url(#hb3)"/>
  <circle cx="${g.nostril.x - 40}" cy="${g.nostril.y - 14}" r="24" fill="url(#hDome)"/><circle cx="${g.nostril.x + 40}" cy="${g.nostril.y - 14}" r="24" fill="url(#hDome)"/>
  <path d="${g.noseRidge}" stroke="#fff" stroke-width="30" stroke-linecap="round" filter="url(#hb8)"/>
  <ellipse cx="${g.nostril.x}" cy="${g.nostril.y}" rx="${g.nostril.rx}" ry="${g.nostril.ry}" fill="#2a2a2a" filter="url(#hb3)"/>
  <path d="${g.moustache}" fill="#dcdcdc" filter="url(#hb8)"/>
  <path d="${g.mouth}" fill="none" stroke="#1e1e1e" stroke-width="12" stroke-linecap="round" filter="url(#hb3)"/>`;
}

// 光照浮雕滤镜：高度图 -> 漫反射 + 高光 + 凹处压暗
function reliefFilter(id, { azimuth = 270, elevation = 40, color = '#fff', surface = 16, spec = 0.4, ambient = 0.3, noise = 0.06, grain = 0.6, diffuse = 1.15 } = {}) {
  return `<filter id="${id}" x="-5%" y="-5%" width="110%" height="110%" color-interpolation-filters="sRGB">
    <feGaussianBlur in="SourceGraphic" stdDeviation="4.5" result="hb"/>
    <feColorMatrix in="hb" type="luminanceToAlpha" result="h0"/>
    <feTurbulence type="fractalNoise" baseFrequency="${grain}" numOctaves="3" seed="9" result="n"/>
    <feColorMatrix in="n" type="luminanceToAlpha" result="na"/>
    <feComposite in="h0" in2="na" operator="arithmetic" k2="1" k3="${noise}" k4="${-noise / 2}" result="h"/>
    <feDiffuseLighting in="h" surfaceScale="${surface}" diffuseConstant="${diffuse}" lighting-color="${color}" result="d">
      <feDistantLight azimuth="${azimuth}" elevation="${elevation}"/></feDiffuseLighting>
    <feSpecularLighting in="h" surfaceScale="${surface}" specularConstant="${spec}" specularExponent="20" lighting-color="#fff" result="s">
      <feDistantLight azimuth="${azimuth}" elevation="${elevation}"/></feSpecularLighting>
    <feComponentTransfer in="hb" result="ao"><feFuncR type="linear" slope="${1 - ambient}" intercept="${ambient}"/>
      <feFuncG type="linear" slope="${1 - ambient}" intercept="${ambient}"/><feFuncB type="linear" slope="${1 - ambient}" intercept="${ambient}"/></feComponentTransfer>
    <feBlend in="d" in2="ao" mode="multiply" result="lit"/>
    <feComposite in="s" in2="lit" operator="arithmetic" k2="1" k3="1" result="all"/>
    <feComposite in="all" in2="SourceAlpha" operator="in"/>
  </filter>`;
}

// 水彩：纸纹、晕染（边缘扭曲 + 边缘积色 + 颗粒）、铅笔线、毛边
function wcDefs() {
  const wash = (id, seed, scale, freq = 0.012) => `<filter id="${id}" x="-20%" y="-20%" width="140%" height="140%">
    <feTurbulence type="fractalNoise" baseFrequency="${freq}" numOctaves="4" seed="${seed}" result="n"/>
    <feDisplacementMap in="SourceGraphic" in2="n" scale="${scale}" xChannelSelector="R" yChannelSelector="G" result="d"/>
    <feGaussianBlur in="d" stdDeviation="1.2" result="b"/>
    <feGaussianBlur in="b" stdDeviation="9" result="bb"/>
    <feComposite in="b" in2="bb" operator="arithmetic" k2="1.7" k3="-0.7" result="edge"/>
    <feTurbulence type="fractalNoise" baseFrequency=".018" numOctaves="3" seed="${seed + 1}" result="blot"/>
    <feColorMatrix in="blot" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -0.9 1.3" result="ba"/>
    <feComposite in="edge" in2="ba" operator="in" result="e2"/>
    <feTurbulence type="fractalNoise" baseFrequency=".35" numOctaves="2" seed="${seed + 2}" result="g"/>
    <feColorMatrix in="g" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -0.45 1.15" result="ga"/>
    <feComposite in="e2" in2="ga" operator="in"/>
  </filter>`;
  return `
  ${wash('wc', 3, 36)}${wash('wc2', 8, 22)}${wash('wcSoft', 13, 60, 0.006)}
  <filter id="wet" x="-30%" y="-30%" width="160%" height="160%">
    <feTurbulence type="fractalNoise" baseFrequency=".008" numOctaves="3" seed="5" result="n"/>
    <feDisplacementMap in="SourceGraphic" in2="n" scale="90" result="d"/>
    <feGaussianBlur in="d" stdDeviation="14"/>
  </filter>
  <filter id="pencil" x="-10%" y="-10%" width="120%" height="120%">
    <feTurbulence type="fractalNoise" baseFrequency=".04" numOctaves="2" seed="2" result="n"/>
    <feDisplacementMap in="SourceGraphic" in2="n" scale="4" result="d"/>
    <feTurbulence type="fractalNoise" baseFrequency="1.2" numOctaves="1" seed="6" result="g"/>
    <feColorMatrix in="g" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -1.6 1.5" result="ga"/>
    <feComposite in="d" in2="ga" operator="in"/>
  </filter>
  <filter id="paper" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency=".045" numOctaves="4" seed="1" result="n"/>
    <feDiffuseLighting in="n" surfaceScale="1.6" lighting-color="#fff" result="l"><feDistantLight azimuth="225" elevation="55"/></feDiffuseLighting>
  </filter>
  <filter id="deckle" x="-5%" y="-5%" width="110%" height="110%">
    <feTurbulence type="fractalNoise" baseFrequency=".02" numOctaves="4" seed="4" result="n"/>
    <feDisplacementMap in="SourceGraphic" in2="n" scale="50"/>
  </filter>
  <mask id="deckleMask"><rect x="44" y="44" width="992" height="1832" fill="#fff" filter="url(#deckle)"/></mask>`;
}

function paperLayer(color = '#f3eee4') {
  return `<rect width="${W}" height="${H}" fill="${color}"/>
  <rect width="${W}" height="${H}" filter="url(#paper)" opacity=".5" style="mix-blend-mode:multiply"/>`;
}

// 大理石纹理：细长的灰色纹路，只出现在源图形范围内
function veinFilter(id, { seed = 12, color = [0.42, 0.39, 0.36], strength = 0.55 } = {}) {
  const peak = Array.from({ length: 25 }, (_, i) => (i === 12 ? strength : i === 11 || i === 13 ? strength * 0.35 : 0)).join(' ');
  return `<filter id="${id}" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency=".0035 .009" numOctaves="5" seed="${seed}" result="n"/>
    <feColorMatrix in="n" type="matrix" values="0 0 0 0 ${color[0]}  0 0 0 0 ${color[1]}  0 0 0 0 ${color[2]}  1 0 0 0 0" result="na"/>
    <feComponentTransfer in="na" result="band"><feFuncA type="table" tableValues="${peak}"/></feComponentTransfer>
    <feComposite in="band" in2="SourceAlpha" operator="in"/>
  </filter>`;
}

// 人物的高度图（配合 reliefFilter 渲染成雕塑）：每个肢体一个凸起
const dome = (cx, cy, rx, ry, rot = 0) => `<ellipse cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}" transform="rotate(${rot} ${cx} ${cy})" fill="url(#hDome)"/>`;
const limb = (d, w) => `<path d="${d}" fill="none" stroke="#bdbdbd" stroke-width="${w}" stroke-linecap="round"/>`;

// 侧面抱膝坐，面朝右
function sitHeight({ x, y, s = 1 }) {
  return `<g transform="translate(${x},${y}) scale(${s})">
    ${dome(-42, -32, 52, 32)}
    ${dome(-28, -98, 50, 80, 18)}
    ${dome(65, -70, 24, 68)}
    ${dome(18, -86, 78, 27, -50)}
    ${dome(86, -10, 32, 12)}
    ${limb('M-8,-150 Q40,-130 72,-96', 24)}
    <circle cx="40" cy="-178" r="31" fill="url(#hDome)"/>
  </g>`;
}
const SIT_SHADOW = 'M-90,0 C-100,-60 -80,-140 -40,-175 C0,-215 80,-215 75,-130 L90,0 Z';

// 侧面单膝跪地伸手，面朝左
function crouchHeight({ x, y, s = 1 }) {
  return `<g transform="translate(${x},${y}) scale(${s})">
    ${dome(68, -14, 36, 14)}
    ${dome(30, -45, 22, 40, -18)}
    ${dome(-50, -54, 20, 50)}
    ${dome(-66, -9, 28, 10)}
    ${dome(8, -128, 44, 64, -15)}
    ${dome(-24, -88, 42, 22, 27)}
    ${limb('M-12,-168 Q-62,-144 -108,-118', 22)}
    <circle cx="-114" cy="-115" r="14" fill="url(#hDome)"/>
    <circle cx="-14" cy="-206" r="29" fill="url(#hDome)"/>
  </g>`;
}
const CROUCH_SHADOW = 'M-80,0 L-70,-110 C-40,-180 -20,-240 10,-235 C50,-200 50,-120 40,-60 L100,-20 L100,0 Z';
