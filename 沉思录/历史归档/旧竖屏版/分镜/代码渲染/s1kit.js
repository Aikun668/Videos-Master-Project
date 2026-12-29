// S1 专用工具库：电影剪影 · 体积光。放在 common.js 之后引入。
// 色板按幕划分；光锥、光晕、衰减、浮尘、雾、轮廓光和收尾层都从两张标杆里提炼。

const S1_PALETTE = {
  // 第一幕 冷·崩溃
  act1: {
    bg: '#07090b',
    light: '#c9d6da',
    lightAlt: '#dfe8ea',
    tint: '#16323d',
    tintOpacity: 0.3,
  },
  // 第二幕 烛光·古罗马
  act2: {
    bg: '#0b0705',
    light: '#ffb75e',
    glow: '#ff9a3c',
    tint: '#5a2a0a',
    tintOpacity: 0.25,
  },
  // 第三幕 压迫
  act3: {
    bg: '#07090b',
    light: '#cbd8dc',
    accent: '#7b1f22',
    tint: '#16323d',
    tintOpacity: 0.3,
  },
  // 第四幕 疗愈
  act4: {
    bg: '#0b0806',
    light: '#f2c38a',
    cool: '#d8f3ef',
    tint: '#ff9a5a',
    tintOpacity: 0.12,
  },
  // 第五幕 回家（黄昏渐变照抄 S1_C 的 sky）
  act5: {
    sky: [
      { offset: 0, color: '#1c1a31' },
      { offset: 0.35, color: '#3b2f4f' },
      { offset: 0.62, color: '#874f66' },
      { offset: 0.82, color: '#d4855f' },
      { offset: 0.94, color: '#f1b26b' },
      { offset: 1, color: '#f8d08f' },
    ],
    light: '#ffe6ad',
    rim: '#f2b673',
    tint: '#ff9a5a',
    tintOpacity: 0.12,
  },
};

let _s1uid = 0;
function s1uid(prefix = 's1') {
  _s1uid += 1;
  return prefix + _s1uid;
}

// 常用模糊滤镜：b3 / b8 / b12 / b30 / b40 / b80
function s1Defs() {
  const box = (s) => (s >= 40 ? ['-100%', '-100%', '300%', '300%'] : ['-50%', '-50%', '200%', '200%']);
  return [3, 8, 12, 30, 40, 80].map((s) => {
    const [x, y, w, h] = box(s);
    return `<filter id="b${s}" x="${x}" y="${y}" width="${w}" height="${h}"><feGaussianBlur stdDeviation="${s}"/></filter>`;
  }).join('');
}

// 体积光锥：以 (x,y) 为顶端中心的模糊梯形，带纵向渐变
// x,y 顶端中心；topW/bottomW 顶底宽度；length 长度；color 光色；opacity 顶部不透明度；angle 绕顶端的旋转角（度，顺时针）
function lightCone({ x, y, topW, bottomW, length, color, opacity, angle = 0 }) {
  const id = s1uid('cone');
  const ht = topW / 2, hb = bottomW / 2;
  const mid = Math.max(0.08, opacity * 0.27);
  return `<defs>
    <linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="${color}" stop-opacity="${opacity}"/>
      <stop offset=".7" stop-color="${color}" stop-opacity="${mid}"/>
      <stop offset="1" stop-color="${color}" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <g transform="rotate(${angle} ${x} ${y})">
    <polygon points="${x - ht},${y} ${x + ht},${y} ${x + hb},${y + length} ${x - hb},${y + length}" fill="url(#${id})" filter="url(#b30)"/>
  </g>`;
}

// 光晕：带模糊的椭圆。blur 对应 s1Defs 里的 b3/b8/b12/b30/b40/b80，其他值会临时生成滤镜
function glow({ x, y, rx, ry, color, opacity, blur = 40 }) {
  const allowed = [3, 8, 12, 30, 40, 80];
  if (allowed.includes(blur)) {
    return `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="${color}" opacity="${opacity}" filter="url(#b${blur})"/>`;
  }
  const id = s1uid('glowBlur');
  return `<defs><filter id="${id}" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="${blur}"/></filter></defs>
    <ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="${color}" opacity="${opacity}" filter="url(#${id})"/>`;
}

// 以光源为中心向外压暗的径向衰减层。cx,cy,r 用画布像素；color 通常是近黑
function radialFalloff({ cx, cy, r, color }) {
  const id = s1uid('falloff');
  return `<defs>
    <radialGradient id="${id}" gradientUnits="userSpaceOnUse" cx="${cx}" cy="${cy}" r="${r}">
      <stop offset="0" stop-color="${color}" stop-opacity="0"/>
      <stop offset=".18" stop-color="${color}" stop-opacity=".05"/>
      <stop offset=".4" stop-color="${color}" stop-opacity=".55"/>
      <stop offset=".62" stop-color="${color}" stop-opacity=".88"/>
      <stop offset="1" stop-color="${color}" stop-opacity=".78"/>
    </radialGradient>
  </defs>
  <rect width="${W}" height="${H}" fill="url(#${id})"/>`;
}

// 只出现在光锥范围内的浮尘：在 yTop~yBottom 之间，横向半径由 spreadTop 线性过渡到 spreadBottom
// cx 水平中心；cy 保留与光源对齐（若给出则浮尘围绕它做轻微纵向参考，实际采样仍在 yTop~yBottom）
function dustInLight({ seed, n, cx, cy, spreadTop, spreadBottom, yTop, yBottom }) {
  const r = rng(seed);
  let s = '';
  for (let i = 0; i < n; i++) {
    const t = r();
    const y = yTop + t * (yBottom - yTop);
    const spread = spreadTop + t * (spreadBottom - spreadTop);
    const x = cx + (r() - 0.5) * 2 * spread;
    s += `<circle cx="${x}" cy="${y}" r="${0.8 + r() * 1.8}" fill="#dfe8ea" opacity="${0.12 + r() * 0.4}"/>`;
  }
  return s;
}

// 地面雾：在 y ~ y+height 的水平带里铺若干横向椭圆
function fogBand({ seed, y, height, color }) {
  const r = rng(seed);
  let s = '';
  for (let i = 0; i < 16; i++) {
    s += `<ellipse cx="${r() * W}" cy="${y + r() * height}" rx="${220 + r() * 260}" ry="${30 + r() * 40}" fill="${color}" opacity="${0.04 + r() * 0.05}" filter="url(#b30)"/>`;
  }
  return s;
}

// 剪影 + 轮廓光。照 S1_C 的写法：光色那一份偏移后垫在下面
// svgOfFigure 人物 SVG；fill 剪影色；rim 轮廓光色；dx,dy 光色图层的偏移（朝光源方向，约 2~3px）
function rimSilhouette(svgOfFigure, { fill, rim, dx = 0, dy = -2 }) {
  const recolor = (svg, color) => svg
    .replace(/fill="(?!none)[^"]*"/g, `fill="${color}"`)
    .replace(/stroke="[^"]*"/g, `stroke="${color}"`);
  return `<g transform="translate(${dx},${dy})">${recolor(svgOfFigure, rim)}</g>${recolor(svgOfFigure, fill)}`;
}

// 把整个人当成一块 Alpha 做偏移轮廓光，关节处不会出现一圈圈描边。
function rimUnion(svgOfFigure, { fill, rim, dx = 0, dy = -2 }) {
  const id = s1uid('ru');
  return `<defs>
    <filter id="${id}" x="-30%" y="-30%" width="160%" height="160%" color-interpolation-filters="sRGB">
      <feOffset in="SourceAlpha" dx="${dx}" dy="${dy}" result="off"/>
      <feFlood flood-color="${rim}" result="rc"/>
      <feComposite in="rc" in2="off" operator="in" result="rimC"/>
      <feComposite in="rimC" in2="SourceAlpha" operator="out" result="rimOnly"/>
      <feFlood flood-color="${fill}" result="fc"/>
      <feComposite in="fc" in2="SourceAlpha" operator="in" result="body"/>
      <feMerge>
        <feMergeNode in="rimOnly"/>
        <feMergeNode in="body"/>
      </feMerge>
    </filter>
  </defs>
  <g filter="url(#${id})">${svgOfFigure}</g>`;
}

// 整个人的外轮廓均匀加一圈光边（逆光贴边），关节处仍是一块 Alpha。
function rimHalo(svgOfFigure, { fill, rim, radius = 3 }) {
  const id = s1uid('rh');
  return `<defs>
    <filter id="${id}" x="-30%" y="-30%" width="160%" height="160%" color-interpolation-filters="sRGB">
      <feMorphology in="SourceAlpha" operator="dilate" radius="${radius}" result="dil"/>
      <feFlood flood-color="${rim}" result="rc"/>
      <feComposite in="rc" in2="dil" operator="in" result="rimC"/>
      <feComposite in="rimC" in2="SourceAlpha" operator="out" result="rimOnly"/>
      <feFlood flood-color="${fill}" result="fc"/>
      <feComposite in="fc" in2="SourceAlpha" operator="in" result="body"/>
      <feMerge>
        <feMergeNode in="rimOnly"/>
        <feMergeNode in="body"/>
      </feMerge>
    </filter>
  </defs>
  <g filter="url(#${id})">${svgOfFigure}</g>`;
}

// 最后三层，按规范顺序：暗角、色调层、颗粒
function finish({ tint, tintOpacity, vigOpacity = 0.85, grain = 0.22 }) {
  const id = s1uid('vig');
  return `<defs>
    <radialGradient id="${id}" cx=".5" cy=".45" r=".75">
      <stop offset=".45" stop-color="#000" stop-opacity="0"/>
      <stop offset="1" stop-color="#000" stop-opacity="${vigOpacity}"/>
    </radialGradient>
  </defs>
  <rect width="${W}" height="${H}" fill="url(#${id})"/>
  <rect width="${W}" height="${H}" fill="${tint}" opacity="${tintOpacity}" style="mix-blend-mode:soft-light"/>
  ${grainLayer('grain', grain)}`;
}

// 趴在书桌上的剪影部件（侧面）。本地坐标：原点在头部中心附近，+y 向下
// 椅背、桌面和台灯不在这组部件里，由画面自己画
const FIG_S1 = {
  slumpDesk: {
    body: 'M-302,62 C-315,25 -285,-32 -220,-70 C-182,-92 -152,-98 -130,-84 C-95,-62 -65,-38 -40,-15 C-25,-2 -15,8 -18,16 C-35,26 -100,54 -205,74 C-252,82 -292,80 -302,62 Z',
    head: 'M-22,-10 C-32,-32 -12,-56 12,-52 C36,-48 52,-26 46,-4 C42,16 22,30 2,28 C-18,26 -28,10 -22,-10 Z',
    upperArm: 'M-50,-15 C-70,2 -88,18 -98,28',
    armLower: 'M-100,30 C-40,34 25,30 85,25',
    armUpper: 'M-82,16 C-30,18 25,15 72,12',
    paper: 'M78,6 C70,18 78,36 98,38 C116,40 130,26 126,12 C132,2 118,-8 102,-8 C88,-10 82,-2 78,6 Z',
  },
};

// 把 FIG_S1.slumpDesk 画成 SVG（不含纸团，纸团要单独画成被光照亮的一块）
// x,y 是原点在画布上的位置，s 为缩放，rot 为旋转角（度），fill 为剪影色
function renderSlumpDesk(parts = FIG_S1.slumpDesk, { x, y, s = 1, rot = 0, fill = '#0a0d0f' } = {}) {
  return `<g transform="translate(${x},${y}) rotate(${rot}) scale(${s})" fill="${fill}">
    <path d="${parts.body}"/>
    <path d="${parts.upperArm}" fill="none" stroke="${fill}" stroke-width="22" stroke-linecap="round"/>
    <path d="${parts.armLower}" fill="none" stroke="${fill}" stroke-width="20" stroke-linecap="round"/>
    <path d="${parts.armUpper}" fill="none" stroke="${fill}" stroke-width="17" stroke-linecap="round"/>
    <path d="${parts.head}"/>
  </g>`;
}

// 接触阴影：物件落地用的深色扁椭圆。blur 用 s1Defs 里的 b3 或 b8
function contactShadow({ x, y, rx, ry, blur = 8, opacity = 0.55 }) {
  const b = blur <= 3 ? 3 : 8;
  return `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="#000" opacity="${opacity}" filter="url(#b${b})"/>`;
}

// 手机屏幕：很小的圆角亮矩形。x,y 是中心，w,h 宽高，rot 旋转角（度），color 屏幕色
function renderPhone({ x, y, w = 26, h = 46, rot = 0, color = '#dfe8ea' }) {
  return `<g transform="translate(${x},${y}) rotate(${rot})">
    <rect x="${-w / 2}" y="${-h / 2}" width="${w}" height="${h}" rx="3" fill="${color}"/>
  </g>`;
}

// 沙发里蜷着看手机。本地坐标：原点在脸附近（手机在脸前），+y 向下，面朝右
FIG_S1.couchCurl = {
  body: 'M-160,65 C-205,35 -215,-45 -175,-102 C-145,-142 -105,-145 -68,-110 C-40,-82 -22,-52 -5,-22 C-30,8 -90,40 -135,70 C-148,78 -156,76 -160,65 Z',
  head: 'M-20,-20 C-30,-45 -10,-70 15,-68 C38,-66 52,-44 44,-22 C38,-2 20,10 0,6 C-15,3 -15,-8 -20,-20 Z',
  thigh: 'M-130,60 C-70,50 -10,25 25,-5',
  shin: 'M25,-5 C5,35 -50,70 -100,75',
  arm1: 'M-50,-65 C-20,-52 10,-30 32,-8',
  arm2: 'M-32,-50 C-8,-36 16,-18 36,0',
};

// 把 FIG_S1.couchCurl 画成 SVG。x,y 是原点（脸）在画布上的位置
function renderCouchCurl(parts = FIG_S1.couchCurl, { x, y, s = 1, rot = 0, fill = '#0a0d0f' } = {}) {
  return `<g transform="translate(${x},${y}) rotate(${rot}) scale(${s})" fill="${fill}">
    <path d="${parts.body}"/>
    <path d="${parts.thigh}" fill="none" stroke="${fill}" stroke-width="36" stroke-linecap="round"/>
    <path d="${parts.shin}" fill="none" stroke="${fill}" stroke-width="28" stroke-linecap="round"/>
    <path d="${parts.arm1}" fill="none" stroke="${fill}" stroke-width="16" stroke-linecap="round"/>
    <path d="${parts.arm2}" fill="none" stroke="${fill}" stroke-width="14" stroke-linecap="round"/>
    <path d="${parts.head}"/>
  </g>`;
}

// 镜中正面剪影，右手高举鞭子。本地坐标：原点在脚底中心，+y 向下
FIG_S1.frontWhip = {
  leftLeg: 'M-8,-278 C-36,-200 -44,-110 -34,-18 L-8,-12 C-14,-110 -10,-200 -2,-278 Z',
  rightLeg: 'M8,-278 C36,-200 44,-110 34,-18 L8,-12 C14,-110 10,-200 2,-278 Z',
  leftShoe: { x: -22, y: -6, rx: 20, ry: 8 },
  rightShoe: { x: 22, y: -6, rx: 20, ry: 8 },
  torso: 'M-42,-280 C-50,-360 -52,-450 -40,-520 C-28,-545 28,-545 40,-520 C52,-450 50,-360 42,-280 C20,-270 -20,-270 -42,-280 Z',
  neck: 'M-19,-528 L-16,-580 L16,-580 L19,-528 Z',
  leftArm: 'M-38,-530 C-72,-500 -84,-420 -76,-340 C-72,-280 -68,-240 -72,-200',
  rightArm: 'M38,-530 L100,-630 L90,-715',
  hand: { x: 90, y: -715, r: 12 },
  head: { x: 0, y: -620, r: 38 },
  whip: 'M90,-715 C145,-800 230,-790 255,-710 C280,-630 270,-520 255,-400 C240,-280 245,-180 250,-100 C255,-60 230,-40 200,-55',
  whipHilite: 'M90,-715 C145,-800 230,-790 255,-710 C275,-650 278,-590 270,-530',
};

// 把 FIG_S1.frontWhip 画成 SVG。x,y 是脚底中心；includeWhip 为 false 时可先画人再单独画鞭
function renderFrontWhip(parts = FIG_S1.frontWhip, { x, y, s = 1, rot = 0, fill = '#0a0d0f', includeWhip = true } = {}) {
  const whip = includeWhip
    ? `<path d="${parts.whip}" fill="none" stroke="${fill}" stroke-width="5" stroke-linecap="round"/>`
    : '';
  const neck = parts.neck ? `<path d="${parts.neck}"/>` : '';
  return `<g transform="translate(${x},${y}) rotate(${rot}) scale(${s})" fill="${fill}">
    <path d="${parts.leftLeg}"/>
    <path d="${parts.rightLeg}"/>
    <ellipse cx="${parts.leftShoe.x}" cy="${parts.leftShoe.y}" rx="${parts.leftShoe.rx}" ry="${parts.leftShoe.ry}"/>
    <ellipse cx="${parts.rightShoe.x}" cy="${parts.rightShoe.y}" rx="${parts.rightShoe.rx}" ry="${parts.rightShoe.ry}"/>
    <path d="${parts.torso}"/>
    ${neck}
    <path d="${parts.leftArm}" fill="none" stroke="${fill}" stroke-width="18" stroke-linecap="round"/>
    <path d="${parts.rightArm}" fill="none" stroke="${fill}" stroke-width="18" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="${parts.hand.x}" cy="${parts.hand.y}" r="${parts.hand.r}"/>
    <circle cx="${parts.head.x}" cy="${parts.head.y}" r="${parts.head.r}"/>
    ${whip}
  </g>`;
}

// 过肩近景：背影的头和肩，双手下垂。本地坐标：原点在肩胸，+y 向下
FIG_S1.backShoulders = {
  // 上宽下窄、略扁的蛋形后脑勺
  head: 'M0,-318 C50,-315 100,-282 104,-236 C106,-198 90,-168 56,-154 C28,-146 -28,-146 -56,-154 C-90,-168 -106,-198 -104,-236 C-100,-282 -50,-315 0,-318 Z',
  // 脖子宽约头宽的一半，清楚接在头和肩之间
  neck: 'M-48,-154 C-52,-124 -52,-96 -50,-72 L50,-72 C52,-96 52,-124 48,-154 C20,-148 -20,-148 -48,-154 Z',
  // 斜方肌：从脖子两侧向外缓缓下斜，到肩头再转入手臂。肩宽 520
  shoulders: 'M-50,-72 C-120,-60 -200,-10 -260,30 C-250,58 -200,92 -80,108 C-20,116 20,116 80,108 C200,92 250,58 260,30 C200,-10 120,-60 50,-72 C20,-78 -20,-78 -50,-72 Z',
  leftArm: 'M-260,30 C-282,150 -278,290 -255,430',
  rightArm: 'M260,30 C282,150 278,290 255,430',
  rimHead: 'M-96,-210 C-92,-270 -50,-312 0,-318 C50,-312 92,-270 96,-210',
  rimShoulders: 'M-255,28 C-200,-10 -120,-60 -50,-72 M50,-72 C120,-60 200,-10 255,28',
};

// 把 FIG_S1.backShoulders 画成 SVG。x,y 是肩胸原点在画布上的位置
// rim 若传入颜色，只沿头顶和肩线上沿勾边，不描整圈
function renderBackShoulders(parts = FIG_S1.backShoulders, { x, y, s = 1, rot = 0, fill = '#0a0d0f', rim = null, rimWidth = 3 } = {}) {
  const rimSvg = rim
    ? `<g fill="none" stroke="${rim}" stroke-width="${rimWidth}" stroke-linecap="round" stroke-linejoin="round" opacity=".9">
    <path d="${parts.rimHead}"/>
    <path d="${parts.rimShoulders}"/>
  </g>`
    : '';
  return `<g transform="translate(${x},${y}) rotate(${rot}) scale(${s})" fill="${fill}">
    <path d="${parts.shoulders}"/>
    <path d="${parts.neck}"/>
    <path d="${parts.head}"/>
    <path d="${parts.leftArm}" fill="none" stroke="${fill}" stroke-width="52" stroke-linecap="round"/>
    <path d="${parts.rightArm}" fill="none" stroke="${fill}" stroke-width="52" stroke-linecap="round"/>
    ${rimSvg}
  </g>`;
}

// ---- B3：第二幕 烛光·古罗马（只追加，不改上面已有函数的签名） ----

// 烛火用的暖色浮尘（不改 dustInLight 的冷色默认）
function warmDust({ seed, n, cx, cy, spreadX, yTop, yBottom, color = '#ffd08a' }) {
  const r = rng(seed);
  let s = '';
  for (let i = 0; i < n; i++) {
    const y = yTop + r() * (yBottom - yTop);
    const x = cx + (r() - 0.5) * 2 * spreadX;
    s += `<circle cx="${x}" cy="${y}" r="${0.7 + r() * 1.6}" fill="${color}" opacity="${0.1 + r() * 0.35}"/>`;
  }
  return s;
}

// 液体 / 软物的 gooey 轮廓：叠圆后模糊再把 alpha 阈值化
function gooFilter(id = 'goo', { blur = 5, contrast = 20, bias = -8 } = {}) {
  return `<filter id="${id}" x="-40%" y="-40%" width="180%" height="180%">
    <feGaussianBlur stdDeviation="${blur}" result="b"/>
    <feColorMatrix in="b" mode="matrix" values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 ${contrast} ${bias}"/>
  </filter>`;
}

// 一支细蜡烛。x,yBase 是底座中心；height 是蜡身高度；火苗在蜡顶上方约 25px
function renderCandle({ x, yBase, height = 130, fill = '#c4a882' }) {
  const waxTop = yBase - height;
  const flameY = waxTop - 25;
  const w = 16;
  return `<g>
    ${contactShadow({ x, y: yBase + 6, rx: 30, ry: 8, blur: 8, opacity: 0.5 })}
    <ellipse cx="${x}" cy="${yBase}" rx="28" ry="8" fill="#2a1a10"/>
    <ellipse cx="${x}" cy="${yBase - 4}" rx="22" ry="5" fill="#3a2818"/>
    <rect x="${x - w / 2}" y="${waxTop}" width="${w}" height="${height}" fill="${fill}"/>
    <rect x="${x - w / 2 + 2}" y="${waxTop}" width="3" height="${height}" fill="#f0dfc0" opacity=".35"/>
    <rect x="${x - 1}" y="${waxTop - 8}" width="2" height="10" fill="#3a2a18"/>
    <ellipse cx="${x}" cy="${flameY}" rx="11" ry="18" fill="#ff9a3c" opacity=".95" filter="url(#b8)"/>
    <ellipse cx="${x}" cy="${flameY}" rx="7" ry="13" fill="#ffb75e"/>
    <ellipse cx="${x}" cy="${flameY - 4}" rx="3.5" ry="7" fill="#ffe2a6"/>
  </g>`;
}

// 马可·奥勒留侧面剪影。本地坐标：原点在头部中心，+y 向下，面朝右
FIG_S1.emperorProfile = {
  head: 'M-16,46 C-40,38 -54,16 -52,-2 C-50,-30 -28,-54 0,-56 C20,-56 30,-44 32,-26 L33,-8 L56,10 L53,18 L44,20 L46,30 L38,46 C24,58 4,58 -12,52 C-16,50 -16,48 -16,46 Z',
  neck: 'M-14,52 L6,56 L0,78 L-24,74 Z',
  cloak: 'M-26,72 C-50,50 -80,24 -92,50 C-106,88 -100,150 -82,220 C-66,280 -36,318 0,324 C48,328 96,318 108,300 C96,248 78,198 54,150 C36,118 18,96 2,82 C-6,76 -16,74 -26,72 Z',
  cloakFold: 'M-20,90 L20,150 L8,156 L-36,92 Z',
  // 有粗细的闭合手臂：肩粗、肘部弯折更明显、腕细
  arm: 'M 22.0,82.0 L 52.0,128.0 L 58.0,168.0 L 86.0,206.0 L 128.0,246.0 L 116.0,260.0 L 70.0,216.0 L 36.0,174.0 L 28.0,128.0 L -4.0,90.0 Z',
  thumb: 'M126,248 C128,236 138,226 150,224 C156,232 152,244 144,252 C136,256 128,254 126,248 Z',
  palm: 'M114,244 L130,252 L136,268 L116,270 L108,256 Z',
  fingers: 'M130,258 C138,254 154,258 164,268 C160,278 148,280 138,274 C132,270 128,266 130,258 Z',
  pen: { x1: 152, y1: 258, x2: 192, y2: 274 },
};

// 把 FIG_S1.emperorProfile 画成 SVG。x,y 是头心在画布上的位置
function renderEmperorProfile(parts = FIG_S1.emperorProfile, { x, y, s = 1, rot = 0, fill = '#120d0a' } = {}) {
  const rHair = rng(7);
  let hair = '';
  // 头顶和后脑一串小圆弧（卷发外轮廓），抖动很小，以免飞离头颅
  const hairN = 13;
  for (let i = 0; i < hairN; i++) {
    const t = i / (hairN - 1);
    const a = (200 + 130 * t) * Math.PI / 180;
    const cx = -4 + 49 * Math.cos(a) + (rHair() - 0.5) * 3;
    const cy = -6 + 51 * Math.sin(a) + (rHair() - 0.5) * 3;
    hair += `<circle cx="${cx}" cy="${cy}" r="${6 + rHair() * 4}"/>`;
  }
  const rBeard = rng(11);
  let beard = '';
  for (let i = 0; i < 9; i++) {
    const t = i / 8;
    const a = (20 + 135 * t) * Math.PI / 180;
    const cx = 8 + 28 * Math.cos(a) + (rBeard() - 0.5) * 2;
    const cy = 36 + 20 * Math.sin(a) + (rBeard() - 0.5) * 2;
    beard += `<circle cx="${cx}" cy="${cy}" r="${4.5 + rBeard() * 3}"/>`;
  }
  const pen = parts.pen
    ? `<line x1="${parts.pen.x1}" y1="${parts.pen.y1}" x2="${parts.pen.x2}" y2="${parts.pen.y2}" stroke="${fill}" stroke-width="3" stroke-linecap="round"/>`
    : '';
  const fold = parts.cloakFold ? `<path d="${parts.cloakFold}" fill="#0a0705" opacity=".55"/>` : '';
  return `<g transform="translate(${x},${y}) rotate(${rot}) scale(${s})" fill="${fill}">
    <path d="${parts.cloak}"/>
    ${fold}
    <path d="${parts.neck}"/>
    <path d="${parts.head}"/>
    ${hair}
    ${beard}
    <path d="${parts.arm}"/>
    <path d="${parts.palm}"/>
    <path d="${parts.thumb}"/>
    <path d="${parts.fingers}"/>
    ${pen}
  </g>`;
}

// 沙漏。x,y 是中心；rot 默认 −10°（正在被扳动）。本地：高 420，最宽 190，原点在腰
function renderHourglass({ x, y, rot = -10, wood = '#2a1a10', sand = '#d9b27a', glass = '#ffb75e' } = {}) {
  const upper = 'M-18,-200 C-88,-198 -96,-140 -84,-90 C-72,-40 -28,-10 0,-8 C28,-10 72,-40 84,-90 C96,-140 88,-198 18,-200 Z';
  const lower = 'M-18,200 C-88,198 -96,140 -84,90 C-72,40 -28,10 0,8 C28,10 72,40 84,90 C96,140 88,198 18,200 Z';
  const upId = s1uid('hgUp'), loId = s1uid('hgLo');
  const darkL = s1uid('hgDark');
  const glassLit = s1uid('hgGlass');
  return `<g transform="translate(${x},${y}) rotate(${rot})">
    <defs>
      <linearGradient id="${glassLit}" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0" stop-color="${glass}" stop-opacity="0.04"/>
        <stop offset=".55" stop-color="${glass}" stop-opacity="0.12"/>
        <stop offset="1" stop-color="#ffe2a6" stop-opacity="0.28"/>
      </linearGradient>
    </defs>
    <ellipse cx="0" cy="-210" rx="95" ry="16" fill="${wood}"/>
    <path d="M48,-210 A95,16 0 0 1 -6,-224" fill="none" stroke="#ffe2a6" stroke-width="3.2" opacity=".95"/>
    <ellipse cx="0" cy="210" rx="95" ry="16" fill="${wood}"/>
    <path d="M48,210 A95,16 0 0 1 -6,196" fill="none" stroke="#ffe2a6" stroke-width="3.2" opacity=".85"/>
    <path d="${upper}" fill="url(#${glassLit})"/>
    <path d="${lower}" fill="url(#${glassLit})"/>
    <path d="${upper}" fill="none" stroke="${glass}" stroke-width="1.2" opacity=".4"/>
    <path d="${lower}" fill="none" stroke="${glass}" stroke-width="1.2" opacity=".4"/>
    <!-- 左侧偏暗，右侧一条更亮的竖高光 -->
    <path d="M-18,-200 C-88,-198 -96,-140 -84,-90 C-72,-40 -28,-10 0,-8 C-40,-20 -70,-80 -60,-150 C-50,-190 -30,-200 -18,-200 Z" fill="#0b0705" opacity=".38"/>
    <path d="M-18,200 C-88,198 -96,140 -84,90 C-72,40 -28,10 0,8 C-40,20 -70,80 -60,150 C-50,190 -30,200 -18,200 Z" fill="#0b0705" opacity=".38"/>
    <path d="M78,-170 C94,-110 90,-48 26,-12" fill="none" stroke="#ffe2a6" stroke-width="4.4" opacity=".9"/>
    <path d="M78,170 C94,110 90,48 26,12" fill="none" stroke="#ffe2a6" stroke-width="4.4" opacity=".78"/>
    <rect x="-16" y="-8" width="10" height="16" rx="2" fill="${wood}"/>
    <rect x="6" y="-8" width="10" height="16" rx="2" fill="${wood}"/>
    <clipPath id="${upId}"><path d="${upper}"/></clipPath>
    <clipPath id="${loId}"><path d="${lower}"/></clipPath>
    <g clip-path="url(#${upId})">
      <path d="M-20,-58 L20,-58 C12,-32 8,-20 6,-14 L-6,-14 C-8,-20 -12,-32 -20,-58 Z" fill="${sand}"/>
    </g>
    <rect x="-1.5" y="-16" width="3" height="36" fill="${sand}" opacity=".95"/>
    <g clip-path="url(#${loId})">
      <path d="M-48,196 L48,196 L28,142 L-28,142 Z" fill="${sand}"/>
    </g>
  </g>`;
}

function renderHand({ x = 0, y = 0, rot = 0, fill = '#120d0a', rim = null, armStart = 0, wristW = 44 } = {}) {
  // 画布坐标：前臂从左缘 (0,760) 收到手腕 (400,720)，掌扣在上盘左侧上方，四指弯下扣住上沿和右沿，拇指在近侧。
  // 只填近黑剪影；轮廓光由调用方用 rimSilhouette 加，不要在手指内部发光。
  // armStart / wristW 仅镜 06 微调时传入；默认值保持原几何，镜 12 的手不会变。
  const wh = wristW / 2;
  const body = `
    <path d="M${armStart},715 C${armStart + 80},708 200,702 400,${720 - wh} L400,${720 + wh} C200,760 ${armStart + 80},790 ${armStart},805 Z"/>
    <path d="M400,698 C435,652 495,642 528,658 C542,666 542,688 528,702 C510,718 455,738 400,742 C398,720 398,720 400,698 Z"/>
    <path d="M 520.6,638.1 L 565.0,631.0 L 612.8,637.9 L 646.0,652.8 A 10.0,10.0 0 0 1 638.0,671.2 L 607.2,658.1 L 565.0,653.0 L 523.4,657.9 A 10.0,10.0 0 0 1 520.6,638.1 Z"/>
    <path d="M 522.7,657.1 L 575.0,650.0 L 628.7,657.1 L 657.6,674.5 A 11.0,11.0 0 0 1 646.4,693.5 L 621.3,678.9 L 575.0,674.0 L 525.3,678.9 A 11.0,11.0 0 0 1 522.7,657.1 Z"/>
    <path d="M 520.6,679.1 L 568.3,673.0 L 615.6,682.1 L 645.0,699.3 A 10.0,10.0 0 0 1 635.0,716.7 L 608.4,701.9 L 567.7,695.0 L 523.4,700.9 A 11.0,11.0 0 0 1 520.6,679.1 Z"/>
    <path d="M 515.0,700.1 L 555.8,696.0 L 595.8,707.3 L 622.7,724.3 A 9.0,9.0 0 0 1 613.3,739.7 L 588.2,724.7 L 554.2,716.0 L 517.0,719.9 A 10.0,10.0 0 0 1 515.0,700.1 Z"/>
    <path d="M 439.8,721.8 L 489.5,740.0 L 525.9,724.3 L 548.8,694.0 A 11.0,11.0 0 0 1 567.2,706.0 L 544.1,745.7 L 490.5,770.0 L 430.2,748.2 A 14.0,14.0 0 0 1 439.8,721.8 Z"/>
  `;
  return `<g transform="translate(${x},${y}) rotate(${rot})" fill="${fill}">${body}</g>`;
}

function renderSponge({ x, y, w = 190, h = 120, seed = 19, gooId = 'gooSponge' } = {}) {
  const r = rng(seed);
  const id = s1uid('spg');
  // 10~12 个圆叠成不规则、略扁的团块
  const nBlob = 11;
  let body = '';
  for (let i = 0; i < nBlob; i++) {
    const ang = (i / nBlob) * Math.PI * 2 + (r() - 0.5) * 0.5;
    const rad = 0.18 + r() * 0.16;
    const dx = Math.cos(ang) * (0.28 + r() * 0.18) * w;
    const dy = Math.sin(ang) * (0.22 + r() * 0.14) * h;
    const rr = rad * Math.min(w, h);
    body += `<circle cx="${dx}" cy="${dy}" r="${rr}" fill="url(#${id})"/>`;
  }
  body += `<circle cx="${(r() - 0.5) * w * 0.12}" cy="${(r() - 0.5) * h * 0.1}" r="${0.36 * Math.min(w, h)}" fill="url(#${id})"/>`;
  // 40~60 个大小悬殊、形状不规则、部分相连的孔；光从右来，左侧内壁亮、右侧内壁暗
  const nHole = 48;
  let holes = '';
  for (let i = 0; i < nHole; i++) {
    const hx = (r() - 0.5) * w * 0.78;
    const hy = (r() - 0.5) * h * 0.68;
    const hr = 3 + r() * 13;
    const ry = hr * (0.55 + r() * 0.55);
    const rot = (r() - 0.5) * 80;
    // 偶尔再叠一个小孔，造成相连
    holes += `<g transform="translate(${hx},${hy}) rotate(${rot})">
      <ellipse cx="0" cy="0" rx="${hr}" ry="${ry}" fill="#2a1608" opacity="${0.7 + r() * 0.25}"/>
      <ellipse cx="${-hr * 0.28}" cy="${-ry * 0.1}" rx="${hr * 0.42}" ry="${ry * 0.35}" fill="#e8c888" opacity="${0.35 + r() * 0.25}"/>
      <ellipse cx="${hr * 0.32}" cy="${ry * 0.08}" rx="${hr * 0.38}" ry="${ry * 0.32}" fill="#1a0c06" opacity="${0.45 + r() * 0.3}"/>
    </g>`;
    if (r() < 0.28) {
      const ox = hx + (r() - 0.5) * hr * 1.2;
      const oy = hy + (r() - 0.5) * ry * 1.2;
      const hr2 = hr * (0.4 + r() * 0.5);
      holes += `<ellipse cx="${ox}" cy="${oy}" rx="${hr2}" ry="${hr2 * (0.6 + r() * 0.4)}" fill="#1a0c06" opacity=".7" transform="rotate(${(r() - 0.5) * 60} ${ox} ${oy})"/>`;
    }
  }
  const stain = `
    <ellipse cx="22" cy="-18" rx="28" ry="13" fill="#efe6d0" opacity=".55" transform="rotate(-18 22 -18)"/>
    <path d="M8,-24 Q24,-32 40,-18" fill="none" stroke="#d8f3ef" stroke-width="2.8" opacity="1"/>
    <path d="M16,-14 Q26,-18 34,-12" fill="none" stroke="#d8f3ef" stroke-width="1.8" opacity=".95"/>
    <circle cx="26" cy="-16" r="2.4" fill="#d8f3ef"/>
    <circle cx="36" cy="-20" r="1.6" fill="#d8f3ef"/>
  `;
  return `<g transform="translate(${x},${y})">
    <defs>
      <linearGradient id="${id}" x1="1" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="#e0a85a"/>
        <stop offset="1" stop-color="#6b4420"/>
      </linearGradient>
    </defs>
    <g filter="url(#${gooId})">${body}</g>
    <g>${holes}</g>
    ${stain}
  </g>`;
}

// ---- B4：第三幕 压迫（只追加，不改上面已有函数的签名） ----

// 侧面站立、面朝右。本地坐标：原点在脚底中心，身高约 330，+y 向下
// 头微低，盯着胸前托着的海绵；上臂向下约 40 宽，前臂抬到胸口。全部是有粗细的闭合形状。
FIG_S1.standProfile = {
  backLeg: 'M-25.86,-177.28 L-28.94,-129.36 L-29.99,-84.60 L-29.98,-43.41 L-25.99,-9.53 A8.00,8.00 0 0 1 -10.01,-10.47 L-10.02,-44.59 L-6.01,-83.40 L0.94,-126.64 L9.86,-172.72 A18.00,18.00 0 0 1 -25.86,-177.28 Z',
  backShoe: 'M-32,-12 C-34,-2 -28,3 -10,3 L8,3 C16,2 16,-4 12,-10 C4,-16 -18,-18 -32,-12 Z',
  frontLeg: 'M-7.94,-173.47 L-0.94,-126.70 L6.07,-80.74 L12.02,-43.45 L16.01,-7.56 A8.00,8.00 0 0 1 31.99,-8.44 L31.98,-44.55 L29.93,-83.26 L28.94,-129.30 L27.94,-176.53 A18.00,18.00 0 0 1 -7.94,-173.47 Z',
  frontShoe: 'M10,-10 C8,0 16,5 36,5 L50,4 C58,3 60,-4 52,-11 C42,-16 20,-16 10,-10 Z',
  hips: 'M-28,-180 C-20,-152 10,-150 34,-172 L30,-188 C16,-196 -10,-196 -24,-188 Z',
  torso: 'M-16,-258 C-30,-248 -34,-240 -32,-226 C-30,-196 -24,-176 -14,-162 C-4,-154 22,-154 34,-164 C36,-198 38,-230 36,-246 C32,-258 20,-266 6,-270 C-4,-270 -10,-266 -16,-258 Z',
  neck: 'M-2,-270 C-6,-262 -6,-254 -2,-248 L16,-244 C18,-254 16,-264 12,-272 C6,-276 0,-276 -2,-270 Z',
  head: 'M-8,-288 C-16,-308 -2,-328 18,-332 C36,-334 48,-318 46,-300 C46,-290 42,-282 44,-272 C48,-266 56,-264 58,-256 C54,-252 46,-252 44,-248 C46,-244 44,-240 38,-240 C28,-238 16,-240 8,-246 C-2,-254 -6,-268 -8,-288 Z',
  upperArm: 'M10.06,-251.49 L6.08,-224.19 L9.80,-198.54 L17.72,-179.12 A17.00,17.00 0 0 1 50.28,-188.88 L46.20,-209.46 L45.92,-227.81 L45.94,-248.51 A18.00,18.00 0 0 1 10.06,-251.49 Z',
  forearm: 'M43.76,-172.61 L57.19,-186.81 L69.04,-201.55 L79.76,-213.09 A9.00,9.00 0 0 1 68.24,-226.91 L54.96,-218.45 L38.81,-205.19 L24.24,-195.39 A15.00,15.00 0 0 1 43.76,-172.61 Z',
  hand: 'M70,-226 C66,-216 74,-208 86,-208 C98,-208 106,-216 104,-226 C102,-234 92,-240 82,-238 C76,-236 70,-232 70,-226 Z',
  sponge: { x: 90, y: -224 },
};

function renderStandProfile(parts = FIG_S1.standProfile, { x, y, s = 1, rot = 0, fill = '#0a0d0f' } = {}) {
  return `<g transform="translate(${x},${y}) rotate(${rot}) scale(${s})" fill="${fill}">
    <path d="${parts.backLeg}"/>
    <path d="${parts.backShoe}"/>
    <path d="${parts.frontLeg}"/>
    <path d="${parts.frontShoe}"/>
    <path d="${parts.hips}"/>
    <path d="${parts.torso}"/>
    <path d="${parts.upperArm}"/>
    <path d="${parts.forearm}"/>
    <path d="${parts.hand}"/>
    <path d="${parts.neck}"/>
    <path d="${parts.head}"/>
  </g>`;
}

// 胸前那块小海绵（不走 renderSponge，避免暖色蛋清渍被轮廓光重染色）
function renderSmallSponge({ x, y, w = 50, h = 36, fill = '#3a464c' } = {}) {
  const rw = w / 2, rh = h / 2;
  return `<g transform="translate(${x},${y})" fill="${fill}">
    <ellipse cx="0" cy="0" rx="${rw}" ry="${rh}"/>
    <ellipse cx="${rw * 0.42}" cy="${-rh * 0.35}" rx="${rw * 0.52}" ry="${rh * 0.58}"/>
    <ellipse cx="${-rw * 0.38}" cy="${rh * 0.28}" rx="${rw * 0.48}" ry="${rh * 0.5}"/>
    <ellipse cx="${rw * 0.12}" cy="${rh * 0.4}" rx="${rw * 0.36}" ry="${rh * 0.4}"/>
    <circle cx="${rw * 0.2}" cy="${rh * 0.05}" r="${Math.max(3, w * 0.1)}" fill="#14181c"/>
    <circle cx="${-rw * 0.28}" cy="${-rh * 0.2}" r="${Math.max(2.4, w * 0.08)}" fill="#14181c"/>
    <circle cx="${rw * 0.36}" cy="${rh * 0.36}" r="${Math.max(2, w * 0.07)}" fill="#14181c"/>
    <path d="M${-rw * 0.3},${-rh * 0.5} C${rw * 0.1},${-rh * 0.8} ${rw * 0.55},${-rh * 0.2} ${rw * 0.45},${rh * 0.05}" fill="none" stroke="#cbd8dc" stroke-width="1.2" opacity=".4"/>
  </g>`;
}

// 侧面跑步、面朝右。本地坐标：原点在前脚着地点，身高约 150。身体前倾，后腿伸直，前腿蹬地，双臂前后摆。
FIG_S1.runProfile = {
  torso: 'M-22,-70 C-28,-92 -16,-116 4,-126 C16,-132 34,-126 40,-114 C36,-96 20,-80 10,-68 C2,-62 -14,-62 -22,-70 Z',
  neck: 'M10,-126 L24,-120 L20,-108 L4,-114 Z',
  head: 'M12,-128 C8,-140 18,-152 32,-154 C44,-154 52,-144 50,-134 C50,-128 48,-124 50,-120 C46,-117 40,-117 32,-120 C22,-124 16,-124 12,-128 Z',
  backLeg: 'M-16.59,-86.87 L-20.06,-79.14 L-38.02,-70.05 L-57.60,-58.00 L-76.91,-45.24 L-94.43,-34.37 A5.00,5.00 0 0 1 -89.57,-25.63 L-71.09,-34.76 L-50.40,-46.00 L-29.98,-53.95 L-11.94,-60.86 L0.59,-73.13 A11.00,11.00 0 0 1 -16.59,-86.87 Z',
  backShoe: 'M-104,-36 C-110,-30 -108,-22 -96,-18 L-82,-20 C-78,-26 -82,-34 -90,-38 Z',
  frontThigh: 'M-11.38,-76.21 L-3.78,-60.22 L14.37,-45.23 L25.22,-29.76 A8.00,8.00 0 0 1 38.78,-38.24 L29.63,-54.77 L11.78,-75.78 L11.38,-83.79 A12.00,12.00 0 0 1 -11.38,-76.21 Z',
  frontShin: 'M24.41,-40.53 L20.71,-23.78 L11.52,-9.20 A5.50,5.50 0 0 1 20.48,-2.80 L31.29,-16.22 L39.59,-35.47 A8.00,8.00 0 0 1 24.41,-40.53 Z',
  frontShoe: 'M2,-8 C0,0 10,5 32,4 L46,3 C54,1 54,-6 46,-11 C32,-16 10,-14 2,-8 Z',
  backArm: 'M4.42,-124.31 L-12.98,-119.21 L-29.29,-107.51 L-32.47,-89.76 L-26.02,-77.99 A4.50,4.50 0 0 1 -17.98,-82.01 L-23.53,-94.24 L-18.71,-104.49 L-7.02,-108.79 L7.58,-111.69 A6.50,6.50 0 0 1 4.42,-124.31 Z',
  frontArm: 'M25.09,-112.19 L40.51,-105.12 L53.42,-96.95 L61.36,-89.86 L57.82,-79.67 A4.50,4.50 0 0 1 66.18,-76.33 L70.64,-86.14 L62.58,-103.05 L47.49,-114.88 L30.91,-123.81 A6.50,6.50 0 0 1 25.09,-112.19 Z',
};

function renderRunProfile(parts = FIG_S1.runProfile, { x, y, s = 1, rot = 0, fill = '#0a0d0f' } = {}) {
  return `<g transform="translate(${x},${y}) rotate(${rot}) scale(${s})" fill="${fill}">
    <path d="${parts.backLeg}"/>
    <path d="${parts.backShoe}"/>
    <path d="${parts.frontThigh}"/>
    <path d="${parts.frontShin}"/>
    <path d="${parts.frontShoe}"/>
    <path d="${parts.backArm}"/>
    <path d="${parts.torso}"/>
    <ellipse cx="-6" cy="-70" rx="18" ry="14"/>
    <circle cx="30" cy="-36" r="10"/>
    <path d="${parts.frontArm}"/>
    <path d="${parts.neck}"/>
    <path d="${parts.head}"/>
  </g>`;
}

// 背面站立。本地坐标：原点在脚底中心，身高约 420。头、颈、肩分清，手臂是闭合形状。
FIG_S1.backStand = {
  leftLeg: 'M-38.97,-220.97 L-41.00,-150.00 L-37.00,-79.68 L-33.00,-11.74 A9.00,9.00 0 0 1 -15.00,-12.26 L-15.00,-80.32 L-11.00,-150.00 L-5.03,-219.03 A17.00,17.00 0 0 1 -38.97,-220.97 Z',
  rightLeg: 'M5.03,-219.03 L11.00,-150.00 L15.00,-80.32 L15.00,-12.26 A9.00,9.00 0 0 1 33.00,-11.74 L37.00,-79.68 L41.00,-150.00 L38.97,-220.97 A17.00,17.00 0 0 1 5.03,-219.03 Z',
  leftShoe: 'M-44,-10 C-46,2 -32,8 -14,8 L-2,6 C6,4 6,-6 -4,-12 C-18,-16 -36,-16 -44,-10 Z',
  rightShoe: 'M44,-10 C46,2 32,8 14,8 L2,6 C-6,4 -6,-6 4,-12 C18,-16 36,-16 44,-10 Z',
  torso: 'M-52,-200 C-60,-255 -58,-308 -40,-334 C-22,-350 22,-350 40,-334 C58,-308 60,-255 52,-200 C34,-188 -34,-188 -52,-200 Z',
  neck: 'M-18,-334 C-20,-320 -20,-308 -16,-300 L16,-300 C20,-308 20,-320 18,-334 C8,-340 -8,-340 -18,-334 Z',
  head: 'M0,-418 C30,-416 50,-396 52,-368 C54,-344 40,-324 16,-318 C6,-316 -6,-316 -16,-318 C-40,-324 -54,-344 -52,-368 C-50,-396 -30,-416 0,-418 Z',
  leftArm: 'M-50.17,-332.56 L-67.99,-280.48 L-67.92,-228.71 L-59.93,-182.97 A8.00,8.00 0 0 1 -44.07,-185.03 L-48.08,-231.29 L-44.01,-279.52 L-25.83,-323.44 A13.00,13.00 0 0 1 -50.17,-332.56 Z',
  rightArm: 'M25.83,-323.44 L44.01,-279.52 L48.08,-231.29 L44.07,-185.03 A8.00,8.00 0 0 1 59.93,-182.97 L67.92,-228.71 L67.99,-280.48 L50.17,-332.56 A13.00,13.00 0 0 1 25.83,-323.44 Z',
  leftHand: 'M-60,-186 A10,8 0 1 0 -44,-186 A10,8 0 1 0 -60,-186 Z',
  rightHand: 'M44,-186 A10,8 0 1 0 60,-186 A10,8 0 1 0 44,-186 Z',
  rimHead: 'M-38,-390 C-26,-412 0,-422 0,-422 C0,-422 26,-412 38,-390',
  rimShoulders: 'M-54,-326 C-36,-342 -16,-350 0,-350 C16,-350 36,-342 54,-326',
  rim: 'M-58,-326 C-40,-342 -22,-350 -16,-336 C-18,-324 -20,-314 -16,-318 C-40,-324 -54,-344 -52,-368 C-50,-396 -30,-416 0,-418 C30,-416 50,-396 52,-368 C54,-344 40,-324 16,-318 C20,-314 18,-324 16,-336 C22,-350 40,-342 58,-326',
};

function renderBackStand(parts = FIG_S1.backStand, { x, y, s = 1, rot = 0, fill = '#0a0d0f', rim = null, rimWidth = 2, rimOpacity = 0.8 } = {}) {
  const rimPath = parts.rim || (parts.rimHead && parts.rimShoulders ? `${parts.rimHead} ${parts.rimShoulders}` : '');
  const rimSvg = rim
    ? `<g fill="none" stroke="${rim}" stroke-width="${rimWidth}" stroke-linecap="round" stroke-linejoin="round" opacity="${rimOpacity}">
    <path d="${rimPath}"/>
  </g>`
    : '';
  const forearm = parts.rightForearm ? `<path d="${parts.rightForearm}"/>` : '';
  return `<g transform="translate(${x},${y}) rotate(${rot}) scale(${s})" fill="${fill}">
    <path d="${parts.leftLeg}"/>
    <path d="${parts.rightLeg}"/>
    <path d="${parts.leftShoe}"/>
    <path d="${parts.rightShoe}"/>
    <path d="${parts.leftArm}"/>
    <path d="${parts.rightArm}"/>
    ${forearm}
    <path d="${parts.leftHand}"/>
    <path d="${parts.rightHand}"/>
    <path d="${parts.torso}"/>
    <path d="${parts.neck}"/>
    <path d="${parts.head}"/>
    ${rimSvg}
  </g>`;
}

function renderShoes({ x, y, s = 1 } = {}) {
  const shoe = (ox, oy, k, lite) => {
    const up0 = lite ? '#4a585e' : '#2a363c';
    const up1 = lite ? '#2a363c' : '#1a2226';
    const hi = lite ? '#dfe8ea' : '#9aadb4';
    const hop = lite ? 0.5 : 0.35;
    const id = s1uid('shoe');
    return `<g transform="translate(${ox},${oy}) scale(${k})">
      <defs>
        <linearGradient id="${id}u" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="${up0}"/>
          <stop offset=".5" stop-color="${up1}"/>
          <stop offset="1" stop-color="#14181c"/>
        </linearGradient>
        <linearGradient id="${id}s" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#8a9aa0"/>
          <stop offset="1" stop-color="#5a6a70"/>
        </linearGradient>
      </defs>
      <path d="M-92,6 C-100,6 -104,16 -96,26 L-70,36 C-20,44 50,42 100,32 C118,28 124,18 112,10 L98,4 L-84,6 Z" fill="url(#${id}s)"/>
      <path d="M-86,6 L102,4 C110,4 114,12 102,16 L-80,18 C-92,18 -94,8 -86,6 Z" fill="#6a7a80"/>
      <path d="M-80,6 L-80,-6 C-80,-24 -64,-38 -42,-36 C-30,-34 -24,-22 -22,-10 C-14,-24 10,-34 36,-30 C62,-26 84,-14 98,-2 C108,0 110,6 98,6 Z" fill="url(#${id}u)"/>
      <path d="M-28,-8 C-20,-28 -4,-36 16,-32 C8,-18 -4,-8 -16,-4 Z" fill="${lite ? '#3a484e' : '#2a363c'}"/>
      <path d="M-22,-22 C-10,-30 6,-30 16,-24" fill="none" stroke="#8a9aa0" stroke-width="1.2" opacity=".45"/>
      <path d="M-42,-34 C-30,-32 -24,-20 -22,-10 C-30,-6 -50,-8 -62,-16 C-70,-22 -64,-32 -42,-34 Z" fill="#0e1418" opacity=".75"/>
      <path d="M-6,-6 L12,-16 M8,-4 L24,-14 M20,-2 L36,-10" fill="none" stroke="#cbd8dc" stroke-width="1.8" opacity="${hop + 0.05}" stroke-linecap="round"/>
      <path d="M-78,-8 C-86,-18 -84,-28 -74,-30 C-66,-30 -64,-22 -68,-12 Z" fill="${lite ? '#2a363c' : '#1e282c'}"/>
      <path d="M-76,-10 C-82,-18 -80,-26 -74,-28" fill="none" stroke="#8a9aa0" stroke-width="1.2" opacity=".4"/>
      <path d="M-36,-30 C-8,-38 40,-34 86,-10" fill="none" stroke="${hi}" stroke-width="2" opacity="${hop}"/>
    </g>`;
  };
  return `<g transform="translate(${x},${y}) scale(${s})">
    ${contactShadow({ x: -52, y: 26, rx: 80, ry: 12, blur: 8, opacity: 0.5 })}
    ${contactShadow({ x: 40, y: 30, rx: 90, ry: 13, blur: 8, opacity: 0.55 })}
    ${shoe(-56, -8, 0.88, false)}
    ${shoe(40, 0, 1, true)}
  </g>`;
}

function renderBookStack({ x, y, s = 1 } = {}) {
  const book = (ox, oy, rot, w, h, spine, top, side) => `<g transform="translate(${ox},${oy}) rotate(${rot})">
    <rect x="${-w / 2}" y="${-h}" width="${w}" height="${h}" fill="${spine}"/>
    <rect x="${-w / 2}" y="${-h}" width="${w}" height="5" fill="${top}"/>
    <rect x="${-w / 2}" y="${-h}" width="6" height="${h}" fill="${side}"/>
    <path d="M${-w / 2},${-h} L${w / 2},${-h}" stroke="#cbd8dc" stroke-width="1.2" opacity=".35"/>
  </g>`;
  return `<g transform="translate(${x},${y}) scale(${s})">
    ${contactShadow({ x: 0, y: 8, rx: 120, ry: 16, blur: 8, opacity: 0.5 })}
    ${book(0, 0, -3, 180, 28, '#1a2024', '#4a565c', '#2a3438')}
    ${book(6, -26, 2, 168, 24, '#2a3238', '#6a787e', '#3a4448')}
    ${book(-8, -48, -4, 160, 22, '#242c30', '#5a686e', '#3a4246')}
    ${book(10, -68, 5, 148, 20, '#3a444a', '#8a9aa0', '#4a5458')}
    ${book(-4, -88, -2, 140, 18, '#151a1e', '#5a686e', '#2a3236')}
  </g>`;
}

// 竖直放置的卷起瑜伽垫，顶部是螺旋切面。x,y 是落地中心。
function renderYogaMat({ x, y, s = 1 } = {}) {
  const id = s1uid('mat');
  return `<g transform="translate(${x},${y}) scale(${s})">
    ${contactShadow({ x: 0, y: 18, rx: 58, ry: 14, blur: 8, opacity: 0.55 })}
    <defs>
      <linearGradient id="${id}s" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0" stop-color="#1c282e"/>
        <stop offset=".28" stop-color="#3a4950"/>
        <stop offset=".78" stop-color="#5a6e76"/>
        <stop offset=".9" stop-color="#cbd8dc"/>
        <stop offset="1" stop-color="#2a383e"/>
      </linearGradient>
      <radialGradient id="${id}t" cx=".42" cy=".4" r=".75">
        <stop offset="0" stop-color="#6a7c82"/>
        <stop offset=".7" stop-color="#3a4950"/>
        <stop offset="1" stop-color="#243238"/>
      </radialGradient>
    </defs>
    <rect x="-48" y="-150" width="96" height="160" fill="url(#${id}s)"/>
    <rect x="-49" y="-82" width="98" height="14" fill="#1a2428"/>
    <rect x="-49" y="-82" width="98" height="2" fill="#0a1014" opacity=".7"/>
    <rect x="-49" y="-70" width="98" height="1.5" fill="#6a7c82" opacity=".35"/>
    <ellipse cx="0" cy="10" rx="48" ry="14" fill="#243238"/>
    <ellipse cx="0" cy="-150" rx="48" ry="16" fill="url(#${id}t)"/>
    <path d="M3.52,-150.00 L3.67,-149.88 L3.78,-149.74 L3.85,-149.60 L3.89,-149.45 L3.88,-149.30 L3.82,-149.14 L3.72,-148.98 L3.57,-148.82 L3.37,-148.67 L3.11,-148.51 L2.81,-148.37 L2.46,-148.23 L2.06,-148.10 L1.61,-147.98 L1.13,-147.88 L0.60,-147.79 L0.04,-147.72 L-0.55,-147.67 L-1.16,-147.64 L-1.80,-147.63 L-2.45,-147.65 L-3.10,-147.68 L-3.76,-147.75 L-4.41,-147.84 L-5.05,-147.95 L-5.66,-148.08 L-6.25,-148.25 L-6.80,-148.43 L-7.32,-148.64 L-7.78,-148.87 L-8.19,-149.11 L-8.54,-149.38 L-8.82,-149.66 L-9.03,-149.96 L-9.16,-150.26 L-9.22,-150.58 L-9.19,-150.90 L-9.07,-151.22 L-8.87,-151.55 L-8.58,-151.87 L-8.21,-152.18 L-7.74,-152.48 L-7.19,-152.77 L-6.56,-153.05 L-5.85,-153.31 L-5.06,-153.54 L-4.21,-153.75 L-3.29,-153.93 L-2.32,-154.08 L-1.30,-154.20 L-0.23,-154.28 L0.86,-154.33 L1.98,-154.34 L3.11,-154.32 L4.24,-154.25 L5.37,-154.14 L6.47,-154.00 L7.55,-153.81 L8.59,-153.59 L9.58,-153.33 L10.50,-153.03 L11.36,-152.70 L12.13,-152.33 L12.82,-151.94 L13.41,-151.52 L13.90,-151.08 L14.27,-150.62 L14.53,-150.14 L14.67,-149.65 L14.68,-149.15 L14.56,-148.65 L14.31,-148.15 L13.93,-147.65 L13.41,-147.17 L12.77,-146.70 L12.01,-146.25 L11.12,-145.82 L10.12,-145.42 L9.01,-145.05 L7.80,-144.72 L6.49,-144.43 L5.11,-144.18 L3.65,-143.97 L2.13,-143.82 L0.57,-143.72 L-1.03,-143.66 L-2.65,-143.67 L-4.28,-143.73 L-5.90,-143.84 L-7.50,-144.01 L-9.06,-144.23 L-10.57,-144.51 L-12.02,-144.84 L-13.39,-145.23 L-14.66,-145.66 L-15.83,-146.13 L-16.88,-146.65 L-17.81,-147.20 L-18.59,-147.79 L-19.23,-148.41 L-19.71,-149.05 L-20.03,-149.71 L-20.18,-150.39 L-20.16,-151.07 L-19.96,-151.75 L-19.59,-152.43 L-19.04,-153.10 L-18.32,-153.75 L-17.42,-154.38 L-16.37,-154.98 L-15.15,-155.55 L-13.79,-156.08 L-12.29,-156.56 L-10.66,-156.99 L-8.91,-157.37 L-7.06,-157.70 L-5.12,-157.96 L-3.11,-158.15 L-1.05,-158.28 L1.06,-158.34 L3.18,-158.33 L5.31,-158.24 L7.42,-158.09 L9.50,-157.86 L11.52,-157.56 L13.48,-157.19 L15.34,-156.76 L17.10,-156.26 L18.73,-155.70 L20.22,-155.08 L21.56,-154.41 L22.73,-153.70 L23.73,-152.94 L24.53,-152.15 L25.13,-151.33 L25.52,-150.49 L25.70,-149.63 L25.65,-148.77 L25.39,-147.90 L24.91,-147.04 L24.20,-146.20 L23.28,-145.38 L22.15,-144.59 L20.82,-143.83 L19.29,-143.12 L17.57,-142.46 L15.69,-141.86 L13.64,-141.32 L11.46,-140.85 L9.15,-140.45 L6.74,-140.12 L4.24,-139.88 L1.67,-139.72 L-0.94,-139.65 L-3.57,-139.67 L-6.20,-139.78 L-8.80,-139.97 L-11.36,-140.25 L-13.86,-140.62 L-16.26,-141.07 L-18.54,-141.61 L-20.70,-142.22 L-22.70,-142.91 L-24.53,-143.66 L-26.17,-144.48 L-27.60,-145.35 L-28.81,-146.27 L-29.78,-147.24 L-30.52,-148.23 L-30.99,-149.26 L-31.21,-150.30 L-31.17,-151.35 L-30.85,-152.39 L-30.27,-153.43 L-29.43,-154.45 L-28.32,-155.44 L-26.96,-156.40 L-25.35,-157.31 L-23.52,-158.17 L-21.46,-158.96 L-19.20,-159.69 L-16.75,-160.34 L-14.14,-160.91 L-11.38,-161.39 L-8.49,-161.78 L-5.50,-162.07 L-2.44,-162.26 L0.67,-162.35 L3.81,-162.34 L6.94,-162.22 L10.04,-161.99 L13.09,-161.66 L16.06,-161.22 L18.91,-160.69 L21.63,-160.06 L24.19,-159.33 L26.57,-158.53 L28.74,-157.64 L30.69,-156.67 L32.39,-155.65 L33.83,-154.56 L35.00,-153.43 L35.88,-152.25 L36.46,-151.05 L36.73,-149.82 L36.69,-148.59 L36.34,-147.36 L35.67,-146.14 L34.70,-144.94 L33.42,-143.78 L31.84,-142.66 L29.98,-141.59 L27.84,-140.58 L25.45,-139.65 L22.83,-138.79 L19.98,-138.03 L16.94,-137.36 L13.74,-136.79 L10.38,-136.33 L6.91,-135.98 L3.36,-135.75 L-0.26,-135.64 L-3.90,-135.65 L-7.54,-135.79 L-11.15,-136.04 L-14.69,-136.42 L-18.13,-136.91 L-21.44,-137.52 L-24.60,-138.25 L-27.58,-139.08 L-30.34,-140.00 L-32.87,-141.02 L-35.14,-142.13 L-37.12,-143.31 L-38.81,-144.56 L-40.17,-145.86 L-41.21,-147.21 L-41.90,-148.59 L-42.24,-150.00" fill="none" stroke="#6c7c82" stroke-width="1.6" stroke-linecap="round"/>
    <path d="M46,-148 C48,-80 48,-20 46,8" fill="none" stroke="#dfe8ea" stroke-width="2.2" opacity=".55"/>
  </g>`;
}

function renderWhipSilhouette({ fill = '#020406', highlight = '#2c4560' } = {}) {
  return `<g>
    <path d="M1127.0,573.8 L1121.7,575.5 L1116.6,577.2 L1111.4,578.8 L1106.2,580.5 L1100.9,582.1 L1095.5,583.6 L1090.1,585.2 L1084.6,586.8 L1079.0,588.4 L1073.4,590.0 L1067.8,591.7 L1062.0,593.3 L1056.3,595.1 L1050.5,596.8 L1044.6,598.6 L1038.7,600.5 L1032.7,602.5 L1026.7,604.6 L1020.7,606.7 L1014.6,609.0 L1008.5,611.3 L1002.3,613.8 L996.1,616.4 L989.9,619.1 L983.8,621.9 L978.0,624.7 L972.3,627.5 L966.6,630.4 L960.9,633.3 L955.1,636.2 L949.3,639.2 L943.5,642.3 L937.8,645.4 L931.9,648.6 L926.1,651.9 L920.3,655.2 L914.5,658.7 L908.6,662.2 L902.8,665.8 L896.9,669.5 L891.1,673.4 L885.2,677.3 L879.4,681.3 L873.5,685.4 L867.7,689.6 L861.8,694.0 L856.0,698.4 L850.1,703.0 L844.3,707.7 L838.4,712.6 L832.6,717.6 L826.7,722.8 L820.9,728.1 L815.1,733.5 L809.4,739.0 L803.7,744.6 L798.0,750.3 L792.3,756.1 L786.7,762.0 L781.1,767.9 L775.5,773.9 L770.0,779.9 L764.4,786.0 L758.9,792.2 L753.4,798.4 L747.9,804.6 L742.4,810.8 L737.0,817.0 L731.5,823.3 L726.1,829.5 L720.7,835.8 L715.3,842.0 L709.9,848.2 L704.5,854.3 L699.0,860.6 L693.4,867.0 L687.9,873.6 L682.3,880.2 L676.8,886.9 L671.4,893.7 L666.0,900.5 L660.6,907.3 L655.3,914.2 L650.0,921.1 L644.7,927.9 L639.4,934.8 L634.1,941.6 L628.9,948.4 L623.6,955.2 L618.3,961.9 L613.0,968.5 L607.7,975.1 L602.4,981.5 L597.1,987.9 L591.8,994.2 L586.4,1000.3 L581.0,1006.3 L575.6,1012.2 L570.1,1017.9 L564.5,1023.6 L558.7,1029.3 L552.8,1035.1 L546.7,1041.0 L540.5,1046.9 L534.3,1052.9 L528.0,1058.8 L521.7,1064.7 L515.3,1070.6 L508.9,1076.3 L502.5,1082.0 L496.1,1087.6 L489.7,1093.1 L483.4,1098.5 L477.0,1103.6 L470.7,1108.6 L464.5,1113.4 L458.4,1117.9 L452.4,1122.3 L446.4,1126.3 L440.6,1130.1 L435.0,1133.6 L429.5,1136.7 L424.2,1139.5 L419.2,1142.0 L414.3,1144.1 L409.7,1145.9 L405.0,1147.3 L400.3,1148.5 L395.5,1149.5 L390.8,1150.2 L386.0,1150.7 L381.2,1150.9 L376.4,1151.0 L371.6,1150.8 L366.9,1150.4 L362.1,1149.9 L357.5,1149.2 L352.8,1148.3 L348.3,1147.3 L343.8,1146.1 L339.4,1144.8 L335.2,1143.4 L331.0,1142.0 L327.0,1140.4 L323.1,1138.8 L319.4,1137.2 L315.9,1135.5 L312.5,1133.8 L309.4,1132.1 L306.5,1130.5 L304.1,1129.0 L301.9,1127.4 L299.8,1125.6 L297.8,1123.5 L295.9,1121.3 L294.0,1118.8 L292.2,1116.2 L290.6,1113.4 L289.0,1110.5 L287.5,1107.4 L286.2,1104.3 L284.9,1101.0 L283.7,1097.7 L282.7,1094.3 L281.7,1091.0 L280.9,1087.6 L280.1,1084.2 L279.4,1080.8 L278.8,1077.5 L278.3,1074.3 L277.9,1071.2 L277.5,1068.2 L277.2,1065.3 L276.9,1062.6 L276.7,1060.1 L276.6,1057.9 L276.7,1055.9 L276.8,1054.0 L277.2,1052.0 L277.6,1050.1 L278.2,1048.2 L278.9,1046.3 L279.8,1044.4 L280.7,1042.6 L281.8,1040.7 L282.9,1038.8 L284.2,1037.0 L285.5,1035.1 L286.9,1033.2 L288.3,1031.3 L289.8,1029.5 L291.3,1027.6 L292.8,1025.7 L294.3,1023.7 L295.8,1021.8 L297.2,1019.8 L298.6,1017.8 L300.0,1015.8 L301.3,1013.7 L302.5,1011.6 A3.0,3.0 0 0 1 297.5,1008.4 L296.2,1010.3 L294.8,1012.1 L293.4,1013.8 L291.9,1015.5 L290.3,1017.2 L288.7,1018.9 L287.0,1020.6 L285.4,1022.3 L283.6,1024.0 L281.9,1025.8 L280.2,1027.5 L278.5,1029.3 L276.8,1031.1 L275.2,1033.0 L273.6,1035.0 L272.0,1037.0 L270.5,1039.1 L269.1,1041.3 L267.9,1043.6 L266.7,1046.0 L265.7,1048.6 L264.8,1051.3 L264.1,1054.1 L263.6,1057.0 L263.3,1059.9 L263.1,1062.8 L263.0,1065.8 L263.0,1069.0 L263.0,1072.3 L263.1,1075.8 L263.3,1079.3 L263.6,1083.0 L264.0,1086.8 L264.4,1090.6 L265.0,1094.5 L265.7,1098.4 L266.5,1102.4 L267.4,1106.4 L268.5,1110.4 L269.8,1114.3 L271.2,1118.3 L272.7,1122.2 L274.5,1126.0 L276.5,1129.8 L278.7,1133.4 L281.1,1137.0 L283.8,1140.4 L286.8,1143.7 L290.1,1146.8 L293.5,1149.5 L296.9,1151.9 L300.4,1154.3 L304.0,1156.7 L308.0,1159.0 L312.1,1161.4 L316.4,1163.6 L320.9,1165.8 L325.5,1168.0 L330.4,1170.0 L335.4,1172.0 L340.6,1173.8 L345.9,1175.5 L351.4,1177.0 L357.0,1178.3 L362.7,1179.5 L368.6,1180.4 L374.6,1181.1 L380.7,1181.6 L386.9,1181.8 L393.2,1181.6 L399.6,1181.2 L406.1,1180.4 L412.6,1179.3 L419.1,1177.8 L425.7,1175.9 L432.2,1173.6 L438.8,1171.0 L445.4,1168.0 L452.1,1164.7 L458.9,1161.1 L465.7,1157.2 L472.6,1153.1 L479.5,1148.8 L486.4,1144.2 L493.4,1139.4 L500.4,1134.4 L507.4,1129.3 L514.5,1124.0 L521.5,1118.6 L528.5,1113.2 L535.5,1107.6 L542.4,1101.9 L549.3,1096.2 L556.2,1090.5 L563.0,1084.7 L569.7,1079.0 L576.3,1073.3 L582.8,1067.6 L589.1,1062.0 L595.5,1056.4 L601.8,1050.7 L608.2,1044.8 L614.5,1038.7 L620.7,1032.6 L626.8,1026.3 L632.9,1019.9 L638.9,1013.5 L644.8,1007.0 L650.7,1000.5 L656.6,994.0 L662.4,987.4 L668.1,980.8 L673.9,974.2 L679.6,967.6 L685.2,961.0 L690.9,954.5 L696.5,948.0 L702.1,941.6 L707.7,935.3 L713.2,929.0 L718.8,922.9 L724.3,916.8 L729.9,910.9 L735.4,905.1 L741.0,899.4 L746.7,893.6 L752.5,887.7 L758.3,881.8 L764.1,875.9 L769.9,870.0 L775.7,864.1 L781.4,858.3 L787.2,852.5 L792.9,846.7 L798.6,841.0 L804.3,835.4 L810.0,829.8 L815.6,824.3 L821.3,818.9 L826.9,813.6 L832.5,808.3 L838.1,803.2 L843.6,798.2 L849.1,793.4 L854.6,788.7 L860.1,784.1 L865.5,779.7 L870.9,775.4 L876.2,771.3 L881.6,767.4 L886.9,763.6 L892.3,759.9 L897.6,756.3 L903.0,752.8 L908.3,749.4 L913.7,746.1 L919.0,743.0 L924.4,739.9 L929.7,736.9 L935.1,734.0 L940.4,731.2 L945.8,728.4 L951.1,725.7 L956.5,723.1 L961.9,720.6 L967.3,718.1 L972.6,715.7 L978.1,713.3 L983.5,711.0 L988.9,708.8 L994.3,706.5 L999.8,704.4 L1005.3,702.2 L1010.8,700.1 L1016.2,698.1 L1021.3,696.2 L1026.3,694.5 L1031.3,692.9 L1036.3,691.4 L1041.4,689.9 L1046.5,688.5 L1051.7,687.2 L1056.9,686.0 L1062.1,684.8 L1067.4,683.6 L1072.7,682.5 L1078.1,681.4 L1083.6,680.3 L1089.0,679.2 L1094.6,678.1 L1100.2,677.1 L1105.8,676.0 L1111.5,674.9 L1117.3,673.8 L1123.1,672.7 L1129.0,671.5 L1135.0,670.2 L1141.0,668.9 L1147.1,667.6 L1153.0,666.2 A48.0,48.0 0 0 1 1127.0,573.8 Z" fill="${fill}"/>
    <path d="M1127.0,573.8 L1121.7,575.5 L1116.6,577.2 L1111.4,578.8 L1106.2,580.5 L1100.9,582.1 L1095.5,583.6 L1090.1,585.2 L1084.6,586.8 L1079.0,588.4 L1073.4,590.0 L1067.8,591.7 L1062.0,593.3 L1056.3,595.1 L1050.5,596.8 L1044.6,598.6 L1038.7,600.5 L1032.7,602.5 L1026.7,604.6 L1020.7,606.7 L1014.6,609.0 L1008.5,611.3 L1002.3,613.8 L996.1,616.4 L989.9,619.1 L983.8,621.9 L978.0,624.7 L972.3,627.5 L966.6,630.4 L960.9,633.3 L955.1,636.2 L949.3,639.2 L943.5,642.3 L937.8,645.4 L931.9,648.6 L926.1,651.9 L920.3,655.2 L914.5,658.7 L908.6,662.2 L902.8,665.8 L896.9,669.5 L891.1,673.4 L885.2,677.3 L879.4,681.3 L873.5,685.4 L867.7,689.6 L861.8,694.0 L856.0,698.4 L850.1,703.0 L844.3,707.7 L838.4,712.6 L832.6,717.6 L826.7,722.8 L820.9,728.1 L815.1,733.5 L809.4,739.0 L803.7,744.6 L798.0,750.3 L792.3,756.1 L786.7,762.0 L781.1,767.9 L775.5,773.9 L770.0,779.9 L764.4,786.0 L758.9,792.2 L753.4,798.4 L747.9,804.6 L742.4,810.8 L737.0,817.0 L731.5,823.3 L726.1,829.5 L720.7,835.8 L715.3,842.0 L709.9,848.2 L704.5,854.3 L699.0,860.6 L693.4,867.0 L687.9,873.6 L682.3,880.2 L676.8,886.9 L671.4,893.7 L666.0,900.5 L660.6,907.3 L655.3,914.2 L650.0,921.1 L644.7,927.9 L639.4,934.8 L634.1,941.6 L628.9,948.4 L623.6,955.2 L618.3,961.9 L613.0,968.5 L607.7,975.1 L602.4,981.5 L597.1,987.9 L591.8,994.2 L586.4,1000.3 L581.0,1006.3 L575.6,1012.2 L570.1,1017.9 L564.5,1023.6 L558.7,1029.3 L552.8,1035.1 L546.7,1041.0 L540.5,1046.9 L534.3,1052.9 L528.0,1058.8 L521.7,1064.7 L515.3,1070.6 L508.9,1076.3 L502.5,1082.0 L496.1,1087.6 L489.7,1093.1 L483.4,1098.5 L477.0,1103.6 L470.7,1108.6 L464.5,1113.4 L458.4,1117.9 L452.4,1122.3 L446.4,1126.3 L440.6,1130.1 L435.0,1133.6 L429.5,1136.7 L424.2,1139.5 L419.2,1142.0 L414.3,1144.1 L409.7,1145.9 L405.0,1147.3 L400.3,1148.5 L395.5,1149.5 L390.8,1150.2 L386.0,1150.7 L381.2,1150.9 L376.4,1151.0 L371.6,1150.8 L366.9,1150.4 L362.1,1149.9 L357.5,1149.2 L352.8,1148.3 L348.3,1147.3 L343.8,1146.1 L339.4,1144.8 L335.2,1143.4 L331.0,1142.0 L327.0,1140.4 L323.1,1138.8 L319.4,1137.2 L315.9,1135.5 L312.5,1133.8 L309.4,1132.1 L306.5,1130.5 L304.1,1129.0 L301.9,1127.4 L299.8,1125.6 L297.8,1123.5 L295.9,1121.3 L294.0,1118.8 L292.2,1116.2 L290.6,1113.4 L289.0,1110.5 L287.5,1107.4 L286.2,1104.3 L284.9,1101.0 L283.7,1097.7 L282.7,1094.3 L281.7,1091.0 L280.9,1087.6 L280.1,1084.2 L279.4,1080.8 L278.8,1077.5 L278.3,1074.3 L277.9,1071.2 L277.5,1068.2 L277.2,1065.3 L276.9,1062.6 L276.7,1060.1" fill="none" stroke="${highlight}" stroke-width="2.4" opacity=".65" stroke-linecap="round"/>
  </g>`;
}

// 墙上的雕像头影：只用 statueGeometry 的外轮廓（头椭圆 + 卷发圈 + 胡须圈），不要五官。
// 绕几何中心放大，再竖直平移，让下巴约在 y=1250、头顶出画。
function renderStatueHeadShadow({ cx = 540, cy = 720, scale = 1.9, chinY = 1250, fill = '#05080a', blur = 8, jagged = false } = {}) {
  const g = statueGeometry(cx, cy);
  const beardBottom = Math.max(g.head.cy + g.head.ry, ...g.beard.map(c => c.y + c.r));
  const dy = chinY - (cy + scale * (beardBottom - cy));
  const jr = rng(73);
  const jut = (cx0, cy0, r0) => {
    if (!jagged) return '';
    const a = jr() * Math.PI * 2;
    const rr = r0 * (0.28 + jr() * 0.28);
    const d = r0 * (0.82 + jr() * 0.28);
    return `<circle cx="${cx0 + Math.cos(a) * d}" cy="${cy0 + Math.sin(a) * d}" r="${rr}"/>`;
  };
  const hair = g.hair.map(c => `<circle cx="${c.x}" cy="${c.y}" r="${c.r}"/>${jut(c.x, c.y, c.r)}`).join('');
  const beard = g.beard.map(c => `<circle cx="${c.x}" cy="${c.y}" r="${c.r}"/>${jut(c.x, c.y, c.r)}`).join('');
  const allowed = [3, 8, 12, 30, 40, 80];
  const filt = allowed.includes(blur)
    ? `url(#b${blur})`
    : null;
  const extra = filt ? '' : `<defs><filter id="statueBlur" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="${blur}"/></filter></defs>`;
  const f = filt || 'url(#statueBlur)';
  return `${extra}<g transform="translate(0,${dy}) translate(${cx},${cy}) scale(${scale}) translate(${-cx},${-cy})" fill="${fill}" filter="${f}">
    <ellipse cx="${g.head.cx}" cy="${g.head.cy}" rx="${g.head.rx}" ry="${g.head.ry}"/>
    ${hair}${beard}
  </g>`;
}

// 窄而锐的顶光（blur 3~6），不要用 lightCone 默认的 blur 30。
function sharpBeam({ x, y = 0, topW = 40, bottomW = 150, length, color, opacity = 0.42, blur = 4 } = {}) {
  const id = s1uid('beam');
  const ht = topW / 2, hb = bottomW / 2;
  return `<defs>
    <linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="${color}" stop-opacity="${opacity * 0.7}"/>
      <stop offset=".8" stop-color="${color}" stop-opacity="${opacity}"/>
      <stop offset="1" stop-color="${color}" stop-opacity="${opacity * 0.15}"/>
    </linearGradient>
    <filter id="${id}b" x="-40%" y="-4%" width="180%" height="108%"><feGaussianBlur stdDeviation="${blur}"/></filter>
  </defs>
  <polygon points="${x - ht},${y} ${x + ht},${y} ${x + hb},${y + length} ${x - hb},${y + length}" fill="url(#${id})" filter="url(#${id}b)"/>`;
}

// ---- B5：第四幕 疗愈（只追加；同时上面已重写 backStand 的连续轮廓光、跑鞋和瑜伽垫，签名不变） ----

// 侧面医者上半身。本地坐标：原点在头部中心，面朝右。
FIG_S1.healerUpper = {
  head: 'M4,-86 C28,-90 52,-72 56,-40 C58,-18 54,-2 46,16 C38,36 16,50 -4,46 C-24,40 -36,16 -34,-14 C-32,-48 -20,-76 -2,-84 C0,-86 4,-86 Z',
  neck: 'M-10,40 C-14,62 -12,82 -6,96 L30,92 C34,72 32,52 26,40 C14,34 0,34 -10,40 Z',
  robe: 'M-8,92 L-118,122 C-130,136 -128,160 -116,188 C-108,250 -96,340 -72,425 C-48,462 60,468 96,428 C116,380 122,290 114,200 C108,150 96,124 58,108 L32,94 C16,90 2,90 -8,92 Z',
  upperArm: 'M57.27,140.73 L130.81,207.19 A13.00,13.00 0 0 1 149.19,188.81 L82.73,115.27 A18.00,18.00 0 0 1 57.27,140.73 Z',
  elbow: 'M126,186 A16,16 0 1 0 158,186 A16,16 0 1 0 126,186 Z',
  forearm: 'M152.42,193.85 L184.60,76.67 A9.00,9.00 0 0 1 167.40,71.33 L127.58,186.15 A13.00,13.00 0 0 1 152.42,193.85 Z',
  palm: 'M186,36 C176,50 176,78 184,100 C192,114 210,112 220,98 C226,82 224,62 218,44 C210,30 196,28 186,36 Z',
  idx: 'M199.61,87.59 L257.61,91.59 A5.60,5.60 0 0 1 258.39,80.41 L200.39,76.41 A5.60,5.60 0 0 1 199.61,87.59 Z',
  mid: 'M195.91,68.00 L264.91,69.00 A6.00,6.00 0 0 1 265.09,57.00 L196.09,56.00 A6.00,6.00 0 0 1 195.91,68.00 Z',
  rng: 'M197.82,47.60 L259.82,49.60 A5.60,5.60 0 0 1 260.18,38.40 L198.18,36.40 A5.60,5.60 0 0 1 197.82,47.60 Z',
  pnk: 'M199.80,27.20 L251.80,29.20 A5.20,5.20 0 0 1 252.20,18.80 L200.20,16.80 A5.20,5.20 0 0 1 199.80,27.20 Z',
  thumb: 'M185.79,94.64 L245.79,114.64 A7.00,7.00 0 0 1 250.21,101.36 L190.21,81.36 A7.00,7.00 0 0 1 185.79,94.64 Z',

  fold1: 'M-18,150 C-12,230 -4,330 6,420',
  fold2: 'M28,140 C34,220 44,320 54,410',
};

function renderHealerUpper(parts = FIG_S1.healerUpper, { x, y, s = 1, rot = 0, fill = '#0c0907', includeHand = true } = {}) {
  const r = rng(17);
  let curls = '';
  const spots = [];
  for (const [cx, cy, cr] of spots) {
    curls += `<circle cx="${cx + (r() - 0.5) * 1.5}" cy="${cy + (r() - 0.5) * 1.5}" r="${cr + (r() - 0.5) * 0.8}"/>`;
  }
  const folds = (parts.fold1 && parts.fold2)
    ? `<g fill="none" stroke="#050403" stroke-width="1.6" opacity=".55" stroke-linecap="round">
    <path d="${parts.fold1}"/><path d="${parts.fold2}"/>
  </g>`
    : '';
  const hand = includeHand ? `<path d="${parts.palm}"/><path d="${parts.thumb}"/><path d="${parts.pnk}"/><path d="${parts.rng}"/><path d="${parts.mid}"/><path d="${parts.idx}"/>` : '';
  return `<g transform="translate(${x},${y}) rotate(${rot}) scale(${s})" fill="${fill}">
    <path d="${parts.robe}"/>
    ${folds}
    <path d="${parts.neck}"/>
    <path d="${parts.head}"/>
    ${curls}
    <path d="${parts.upperArm}"/>
    <path d="${parts.elbow}"/>
    <path d="${parts.forearm}"/>
    ${hand}
  </g>`;
}

function renderHealerHand(parts = FIG_S1.healerUpper, { x, y, s = 1, rot = 0, fill = '#0c0907' } = {}) {
  return `<g transform="translate(${x},${y}) rotate(${rot}) scale(${s})" fill="${fill}">
    <path d="${parts.palm}"/>
    <path d="${parts.thumb}"/>
    <path d="${parts.pnk}"/>
    <path d="${parts.rng}"/>
    <path d="${parts.mid}"/>
    <path d="${parts.idx}"/>
  </g>`;
}

// 侧面病人上半身。本地坐标：原点在头部中心，面朝左，头已略后仰。
FIG_S1.patientProfile = {
  head: 'M-4,-82 C10,-96 32,-94 46,-74 C58,-54 60,-24 52,4 C48,28 32,54 12,64 C-6,70 -22,64 -32,52 C-40,44 -42,34 -40,26 C-46,24 -54,28 -52,18 C-44,12 -42,8 -50,2 C-66,-6 -74,-14 -70,-26 C-58,-40 -42,-48 -32,-58 C-22,-72 -16,-80 -4,-82 Z',
  neck: 'M-16,56 C-22,78 -16,102 -4,122 L30,110 C34,86 32,66 24,54 C10,50 -6,50 -16,56 Z',
  robe: 'M-8,118 L-105,150 C-114,168 -108,200 -90,250 C-78,310 -60,390 -20,440 C20,462 90,450 100,370 C108,300 100,230 80,180 C64,148 36,124 18,118 C8,116 0,116 -8,118 Z',
  rim: 'M-4,-82 C-16,-80 -22,-72 -32,-58 C-42,-48 -58,-40 -70,-26 C-74,-14 -66,-6 -50,2 C-42,8 -44,12 -52,18 C-54,28 -46,24 -40,26 C-32,52 -22,78 -8,122',
};

function renderPatientProfile(parts = FIG_S1.patientProfile, { x, y, s = 1, rot = 0, fill = '#1a1410', rim = null, rimWidth = 2.6, rimOpacity = 0.92 } = {}) {
  const rimSvg = rim
    ? `<path d="${parts.rim}" fill="none" stroke="${rim}" stroke-width="${rimWidth}" stroke-linecap="round" stroke-linejoin="round" opacity="${rimOpacity}"/>`
    : '';
  return `<g transform="translate(${x},${y}) rotate(${rot}) scale(${s})" fill="${fill}">
    <path d="${parts.robe}"/>
    <path d="${parts.neck}"/>
    <path d="${parts.head}"/>
    ${rimSvg}
  </g>`;
}

// 淡米色小海绵（疗愈用）。x,y 是中心。
function renderBeigeSponge({ x, y, w = 60, h = 44 } = {}) {
  const rw = w / 2, rh = h / 2;
  const r = rng(29);
  let holes = '';
  const fixed = [[-0.22, -0.12, 0.09], [0.18, 0.08, 0.08], [0.02, -0.22, 0.07], [-0.08, 0.2, 0.1], [0.28, -0.16, 0.06]];
  for (const [dx, dy, k] of fixed) {
    holes += `<ellipse cx="${dx * w}" cy="${dy * h}" rx="${k * w}" ry="${k * h * 0.85}" fill="#6a5840" opacity=".7"/>`;
  }
  for (let i = 0; i < 10; i++) {
    const hx = (r() - 0.5) * w * 0.62;
    const hy = (r() - 0.5) * h * 0.55;
    const hr = 1.6 + r() * 3.4;
    holes += `<circle cx="${hx}" cy="${hy}" r="${hr}" fill="#5a4a34" opacity="${0.45 + r() * 0.4}"/>`;
  }
  return `<g transform="translate(${x},${y})">
    <ellipse cx="0" cy="0" rx="${rw}" ry="${rh}" fill="#c9b48a"/>
    <ellipse cx="${rw * 0.28}" cy="${-rh * 0.3}" rx="${rw * 0.42}" ry="${rh * 0.4}" fill="#e8d6b0"/>
    <ellipse cx="${-rw * 0.28}" cy="${rh * 0.22}" rx="${rw * 0.36}" ry="${rh * 0.38}" fill="#b49a72"/>
    ${holes}
  </g>`;
}

// 晨光斜向光带：边缘比烛光更清晰（blur 默认 14，不是 lightCone 的 30）
function morningBeam({ x, y, topW, bottomW, length, color, opacity, angle = 0, blur = 14 } = {}) {
  const id = s1uid('mbeam');
  const ht = topW / 2, hb = bottomW / 2;
  return `<defs>
    <linearGradient id="${id}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="${color}" stop-opacity="${opacity}"/>
      <stop offset=".65" stop-color="${color}" stop-opacity="${opacity * 0.45}"/>
      <stop offset="1" stop-color="${color}" stop-opacity="0"/>
    </linearGradient>
    <filter id="${id}b" x="-50%" y="-10%" width="200%" height="120%"><feGaussianBlur stdDeviation="${blur}"/></filter>
  </defs>
  <g transform="rotate(${angle} ${x} ${y})">
    <polygon points="${x - ht},${y} ${x + ht},${y} ${x + hb},${y + length} ${x - hb},${y + length}" fill="url(#${id})" filter="url(#${id}b)"/>
  </g>`;
}


// ---- B6：第五幕 15、16b（只追加，不改已有函数签名） ----

// 自然下垂的侧面站姿。身体与 FIG_S1.standProfile 相同，只换下垂的手臂。原点在脚底，面朝右。
FIG_S1.standHang = {
  backLeg: FIG_S1.standProfile.backLeg,
  backShoe: FIG_S1.standProfile.backShoe,
  frontLeg: FIG_S1.standProfile.frontLeg,
  frontShoe: FIG_S1.standProfile.frontShoe,
  hips: FIG_S1.standProfile.hips,
  torso: FIG_S1.standProfile.torso,
  neck: FIG_S1.standProfile.neck,
  head: FIG_S1.standProfile.head,
  upperArm: 'M13.05,-246.75 L23.04,-175.09 A11.00,11.00 0 0 1 44.96,-176.91 L42.95,-249.25 A15.00,15.00 0 0 1 13.05,-246.75 Z',
  forearm: 'M23.02,-176.67 L21.02,-110.54 A9.00,9.00 0 0 1 38.98,-109.46 L44.98,-175.33 A11.00,11.00 0 0 1 23.02,-176.67 Z',
  hand: 'M20,-108 C18,-96 26,-88 38,-88 C48,-88 54,-96 52,-106 C50,-114 40,-118 30,-116 C24,-114 20,-112 20,-108 Z',
};

// 同站姿，面向对方的那只前臂微微抬起（迎接）。
FIG_S1.standGreet = {
  backLeg: FIG_S1.standProfile.backLeg,
  backShoe: FIG_S1.standProfile.backShoe,
  frontLeg: FIG_S1.standProfile.frontLeg,
  frontShoe: FIG_S1.standProfile.frontShoe,
  hips: FIG_S1.standProfile.hips,
  torso: FIG_S1.standProfile.torso,
  neck: FIG_S1.standProfile.neck,
  head: FIG_S1.standProfile.head,
  upperArm: 'M13.23,-245.39 L29.17,-178.09 A11.00,11.00 0 0 1 50.83,-181.91 L42.77,-250.61 A15.00,15.00 0 0 1 13.23,-245.39 Z',
  forearm: 'M30.94,-173.77 L54.58,-142.90 A9.00,9.00 0 0 1 69.42,-153.10 L49.06,-186.23 A11.00,11.00 0 0 1 30.94,-173.77 Z',
  hand: 'M52,-156 C50,-144 58,-136 70,-138 C80,-140 84,-150 80,-160 C76,-168 64,-168 56,-164 C52,-162 52,-160 52,-156 Z',
};

// 镜中举鞭的正面剪影：身体/腿比例同 backStand，右臂举起握鞭。本地坐标同 backStand（原点在脚底）。
// 在 scale(440/418) 下，鞭柄仍落在未缩放的 (90,-715) 处，即本地 (90*418/440, -715*418/440)。
FIG_S1.mirrorSelf = {
  leftLeg: FIG_S1.backStand.leftLeg,
  rightLeg: FIG_S1.backStand.rightLeg,
  leftShoe: FIG_S1.backStand.leftShoe,
  rightShoe: FIG_S1.backStand.rightShoe,
  torso: FIG_S1.backStand.torso,
  neck: FIG_S1.backStand.neck,
  head: FIG_S1.backStand.head,
  leftArm: FIG_S1.backStand.leftArm,
  leftHand: FIG_S1.backStand.leftHand,
  // 上臂宽约 24 渐收到腕约 15（屏幕像素，按 s≈1.05 换成本地约 22.8→14.2）
  rightArm: 'M 46.0,-330.0 L 110.0,-500.0 A 14.0,14.0 0 0 1 86.0,-516.0 L 28.0,-348.0 A 22.8,22.8 0 0 1 46.0,-330.0 Z',
  rightForearm: 'M 98.0,-508.0 L 92.0,-678.0 A 7.1,7.1 0 0 1 77.6,-674.0 L 80.0,-500.0 A 14.0,14.0 0 0 1 98.0,-508.0 Z',
  rightHand: 'M70,-680 C66,-668 78,-658 96,-660 C108,-662 114,-674 108,-686 C102,-696 86,-698 76,-692 C70,-688 70,-684 70,-680 Z',
};

// 抱膝坐着，侧面朝右，头靠在膝上。本地坐标：原点在着地点，坐姿身高约 250。
// 肢体用同色粗线圆角叠合，关节平滑；手藏在臂弯里，只露一个圆润的拳。
FIG_S1.sitHug = {
  foot: 'M18,2 C16,10 36,14 70,12 C86,10 92,4 86,-4 C74,-10 32,-8 18,2 Z',
  hips: 'M-24,-4 C-36,-34 -16,-64 20,-60 C50,-54 68,-28 62,-6 C50,8 14,12 -24,-4 Z',
  torso: 'M-10,-44 C-36,-80 -28,-140 -8,-180 C8,-200 28,-190 36,-170 C40,-140 32,-100 20,-64 C10,-50 0,-44 -10,-44 Z',
  neck: 'M18,-176 C16,-186 22,-194 30,-198 L42,-186 C40,-176 34,-170 26,-168 C20,-168 18,-172 18,-176 Z',
  head: 'M28,-188 C20,-208 36,-228 56,-230 C74,-226 82,-206 76,-188 C70,-176 58,-170 48,-174 C36,-180 30,-182 28,-188 Z',
  shinD: 'M36,0 L88,-170',
  thighD: 'M10,-30 L88,-170',
  armD: 'M20,-160 C28,-130 48,-110 70,-150 C80,-168 70,-180 58,-172',
};

function renderSitHug(parts = FIG_S1.sitHug, { x, y, s = 1, rot = 0, fill = '#120d10' } = {}) {
  return `<g transform="translate(${x},${y}) rotate(${rot}) scale(${s})" fill="${fill}" stroke="${fill}" stroke-linecap="round" stroke-linejoin="round">
    <path d="${parts.foot}" stroke="none"/>
    <path d="${parts.hips}" stroke="none"/>
    <path d="${parts.shinD}" fill="none" stroke-width="26"/>
    <path d="${parts.thighD}" fill="none" stroke-width="30"/>
    <path d="${parts.torso}" stroke="none"/>
    <path d="${parts.neck}" stroke="none"/>
    <path d="${parts.head}" stroke="none"/>
    <path d="${parts.armD}" fill="none" stroke-width="22"/>
    <ellipse cx="52" cy="-100" rx="12" ry="10" stroke="none"/>
  </g>`;
}

// 蹲下伸手，侧面朝右（调用时可水平镜像成朝左）。原点在着地点，蹲姿身高约 310。
// 肢体同色叠合；只有伸出的那只手画手指（约 1.3 倍、略粗，四指并拢略张开、掌心向上）。
FIG_S1.crouchReach = {
  backFoot: 'M-80,2 C-82,10 -64,14 -32,12 C-16,10 -10,4 -16,-4 C-28,-10 -66,-8 -80,2 Z',
  frontFoot: 'M16,2 C14,10 34,14 68,12 C84,10 90,2 82,-6 C70,-12 32,-10 16,2 Z',
  backShinD: 'M-48,0 L-8,-62',
  frontShinD: 'M50,0 L72,-78',
  thighD: 'M0,-58 L70,-80',
  hips: 'M-30,-48 C-36,-76 -8,-92 22,-80 C38,-72 40,-56 30,-44 C16,-34 -10,-34 -30,-48 Z',
  torso: 'M-8,-70 C-24,-96 -24,-140 -10,-180 C0,-204 24,-214 44,-200 C58,-188 60,-160 54,-128 C46,-98 34,-76 24,-66 C10,-60 -2,-62 -8,-70 Z',
  neck: 'M14,-194 C10,-206 14,-218 22,-226 L40,-216 C42,-202 38,-192 30,-188 C22,-186 16,-188 14,-194 Z',
  head: 'M16,-220 C8,-240 24,-262 44,-266 C62,-266 72,-248 68,-230 C68,-220 62,-212 64,-202 C68,-196 76,-194 76,-186 C70,-182 60,-182 56,-178 C44,-174 28,-182 20,-194 C14,-206 14,-212 16,-220 Z',
  backArmD: 'M-8,-168 L-32,-112',
  backHand: 'M-42,-116 C-46,-104 -34,-96 -20,-98 C-10,-100 -8,-110 -14,-118 C-20,-124 -34,-124 -40,-120 C-42,-118 -42,-116 -42,-116 Z',
  upperArmD: 'M28,-180 L62,-150',
  forearmD: 'M60,-152 L78,-128',
  // 四指并拢略张开，约 1.3 倍、略粗；指尖约 (120,-80)，镜像后落在暖光点 (520,1560) 附近
  palm: 'M72,-136 C70,-116 80,-104 100,-102 C114,-102 122,-114 120,-128 C118,-142 104,-150 88,-148 C78,-146 72,-142 72,-136 Z',
  thumb: 'M94,-104 L112,-86 A7.5,7.5 0 0 1 122,-98 L104,-116 A7.5,7.5 0 0 1 94,-104 Z',
  idx: 'M108,-108 L124,-78 A7.2,7.2 0 0 1 132,-90 L116,-118 A7.2,7.2 0 0 1 108,-108 Z',
  mid: 'M112,-118 L128,-86 A7.6,7.6 0 0 1 136,-98 L120,-128 A7.6,7.6 0 0 1 112,-118 Z',
  rng: 'M110,-128 L124,-98 A7.2,7.2 0 0 1 132,-110 L118,-136 A7.2,7.2 0 0 1 110,-128 Z',
  pnk: 'M104,-136 L116,-110 A6.6,6.6 0 0 1 124,-120 L112,-144 A6.6,6.6 0 0 1 104,-136 Z',
};

function renderCrouchReach(parts = FIG_S1.crouchReach, { x, y, s = 1, rot = 0, fill = '#120d10' } = {}) {
  return `<g transform="translate(${x},${y}) rotate(${rot}) scale(${s})" fill="${fill}" stroke="${fill}" stroke-linecap="round" stroke-linejoin="round">
    <path d="${parts.backFoot}" stroke="none"/>
    <path d="${parts.frontFoot}" stroke="none"/>
    <path d="${parts.backShinD}" fill="none" stroke-width="26"/>
    <path d="${parts.frontShinD}" fill="none" stroke-width="24"/>
    <path d="${parts.thighD}" fill="none" stroke-width="28"/>
    <path d="${parts.hips}" stroke="none"/>
    <path d="${parts.backArmD}" fill="none" stroke-width="20"/>
    <path d="${parts.backHand}" stroke="none"/>
    <path d="${parts.torso}" stroke="none"/>
    <path d="${parts.neck}" stroke="none"/>
    <path d="${parts.head}" stroke="none"/>
    <path d="${parts.upperArmD}" fill="none" stroke-width="24"/>
    <path d="${parts.forearmD}" fill="none" stroke-width="18"/>
    <path d="${parts.palm}" stroke="none"/>
    <path d="${parts.thumb}" stroke="none"/>
    <path d="${parts.idx}" stroke="none"/>
    <path d="${parts.mid}" stroke="none"/>
    <path d="${parts.rng}" stroke="none"/>
    <path d="${parts.pnk}" stroke="none"/>
  </g>`;
}

