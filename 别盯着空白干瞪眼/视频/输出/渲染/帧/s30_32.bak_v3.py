'''镜头 30–32（117.32–132.94，+ 片尾 1.00）：暖色空白画布前别硬憋 → 挑三张最好的参考、写下好与不好 →
房间变冷，一笔山脊线把暖色推回来（全片结尾）。

不分屏（2026-12-15 用户要求）。画笔是镜头 30–32 同一支：木杆 + 银色金属箍 + 蓝色笔头，长度固定 BRUSH_L，
伸缩靠手臂，人物只小步跟着挪。
TODO 正式素材：hero_hold_brush / hero_strain / hero_write_note（现在用现有视角 + 手臂、道具代替）。

出口（132.94，旁白最后一帧）：暖色全景 1.0 倍，镜头中心 (300, 135)，露出右边画廊墙；画布上一道蓝色山脊线带白雪顶，
左上钉着三张参考加 ✓ ✗ 便签；人物背面站在画布前，笔放下。
片尾（132.94–133.94）：人物转成正面点头。render.py 的 TOTAL 改到 133.94 后，把 SPAN 末端改成 TAIL1 才进成片。
'''

from __future__ import annotations

import math
import random
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

import sprites as sp
from audio import Cue
from core import (
    BLUE, CLOTH, DARK_ORANGE, FEET_Y, FLOOR_Y, FPS, GOLD, GREEN, GREY_LIGHT, GREY_MID, H, INK, ORANGE, PINK, PURPLE,
    RED, SKY, TEAL, WARM_WALL, WHITE, WOOD, WOOD_LINE, Key, VFStop, camera, draw_digits, draw_hero,
    draw_viewfinder_track, lerp, progress, shoot,
)

SPAN = (117.32, 132.94)
T30, T31, T32 = 117.32, 122.52, 128.60
TAIL0, TAIL1 = 132.94, 133.94
ONE = 1 / FPS


def snap(t: float) -> float:
    return round(t * FPS) / FPS


# 旁白字起点（transcripts/逐字时间.json）
KA, BU, YING, LE, ZHI, YI, JIAN = 118.36, 119.08, 120.00, 120.56, 120.80, 121.12, 121.24
TIAO, LIGHT_T = 122.60, (122.84, 123.12, 123.28)
PIN_T = (124.00, 124.12, 124.24)
KAN, SHI, XIE, HAO, XING = 125.16, 125.40, 126.04, 126.76, 127.44
PA, KE2, DE, ZHE, KONG2, DENG, YAN = 129.80, 130.36, 130.68, 131.64, 131.80, 132.36, 132.40
OFF0 = snap(DENG)

# ---------------------------------------------------------------- 布景（暖色房间，世界 720×270）
WORLD_W = 720
CANVAS = (78, 14, 402, 200)  # 和镜头 11–13 同一块画布
LEGS_X = (150, 330)
CANVAS_SHADOW = '#e6dcc6'
GALLERY_X, GALLERY_WALL = 440, '#f1e2c2'
REF_W, REF_H = 64, 48
WALL_REFS = ((470, 44), (548, 44), (626, 44))
PIN_REFS = ((176, 116), (248, 116), (320, 116))   # 镜头 31：挂在人物身边，镜头推近
TOP_REFS = ((100, 40), (172, 40), (244, 40))      # 镜头 32：滑到画布上方，让出中间的空白
HERO_X, HERO_GALLERY_X = 150, 450
WALK_IN, WALK_BACK = (TIAO, 123.30), (123.88, 124.82)
GALLERY_ART = ((452, 104, 30, 24), (494, 100, 40, 30), (546, 108, 30, 22), (588, 102, 40, 30), (640, 106, 34, 26),
               (684, 102, 28, 24), (462, 146, 34, 26), (516, 150, 28, 22), (560, 144, 42, 30), (620, 150, 30, 22),
               (668, 146, 36, 28))

# ---------------------------------------------------------------- 画笔
BRUSH_L = 36
HANDLE, HANDLE_HI = '#8a5a2b', '#b07a3e'
BRISTLE, BRISTLE_TIP = '#2a4fa8', '#1d3577'
UP = (0.3, -0.954)

# ---------------------------------------------------------------- 第一笔：照第一张参考（雪山）画的山脊线
RIDGE = ((168, 188), (188, 170), (202, 178), (226, 156), (244, 148), (262, 164), (276, 158), (298, 176), (314, 188))
PAINT, PAINT_HI = '#2a4fa8', '#5b86e5'
MOUNTAIN = '#b9cdf2'
SNOW = ((244, 149), (233, 154), (237, 157), (241, 155), (245, 158), (249, 155), (253, 157))

CAM30 = camera(Key(T30, 240, 128, 1.0))
CAM31 = camera(Key(TIAO, 240, 128, 1.0), Key(TIAO + 0.60, 480, 128, 1.0),
               Key(WALK_BACK[0], 480, 128, 1.0), Key(PIN_T[2], 240, 128, 1.0),
               Key(WALK_BACK[1], 240, 128, 1.0), Key(KAN - 0.04, 262, 148, 1.5, 'out'), Key(T32, 262, 148, 1.5))
CAM32 = camera(Key(T32, 262, 148, 1.5), Key(PA, 240, 140, 1.12), Key(ZHE, 240, 140, 1.12),
               Key(KONG2, 241, 142, 1.18, 'out'), Key(YAN, 241, 142, 1.18),
               Key(TAIL0, 300, 135, 1.0, 'out'), Key(TAIL1, 300, 135, 1.0))
# 镜头 32：雪山那幅的 ✓ 气泡飞下来，落到手里变成画笔
FLY0, FLY1 = snap(ZHE - 0.40), snap(ZHE)
VF31 = (VFStop(snap(KAN), (PIN_REFS[0][0], PIN_REFS[0][1], PIN_REFS[0][0] + REF_W - 1, PIN_REFS[0][1] + REF_H - 1)),)


# ---------------------------------------------------------------- 画
def _rgb(c) -> tuple[int, int, int]:
    if isinstance(c, str):
        c = c.lstrip('#')
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(c[:3])


def _grad(d: ImageDraw.ImageDraw, box, c0, c1, bands: int = 5) -> None:
    """竖向分档渐变（像素风，不做平滑）。"""
    x0, y0, x1, y1 = box
    a, b = _rgb(c0), _rgb(c1)
    for y in range(y0, y1 + 1):
        k = round((y - y0) / max(1, y1 - y0) * bands) / bands
        d.line([x0, y, x1, y], fill=tuple(round(lerp(a[i], b[i], k)) for i in range(3)))


@lru_cache(maxsize=1)
def she_front() -> sp.Sprite:
    """女朋友：和「和懂AI女生恋爱」同一套换色（棕发、粉上衣、红发夹），由 view-front 换色得到。"""
    base = sp.view('view-front')
    rows = list(sp.ITEMS['view-front']['rows'])
    filled = [i for i, r in enumerate(rows) if r.strip('. ')]
    shoe = set(filled[-2:])
    body_top = next((i for i, r in enumerate(rows) if 'b' in r), len(rows))
    out = []
    for i, r in enumerate(rows):
        if i in shoe:
            r = r.replace('b', 'k')
        elif i >= body_top:
            r = r.replace('h', 'c')
        out.append(r)
    hair = [i for i, r in enumerate(out) if 'h' in r]
    if hair:
        top = hair[0] + 1
        cols = [j for j, c in enumerate(out[top]) if c == 'h']
        c0 = cols[0] + round((cols[-1] - cols[0] - 2) * 0.75)
        for dy, patch in ((0, 'pq'), (1, 'pp')):
            row = list(out[top + dy])
            row[c0:c0 + 2] = patch
            out[top + dy] = ''.join(row)
    pal = {**sp.PALETTE, 'h': '#7a4e36', 's': '#5a3826', 'a': '#7a4e36', 'b': '#ff8fb1',
           'k': '#39393f', 'c': '#ffffff', 'p': '#f04438', 'q': '#ffd1e0'}
    cells = tuple((x, y, pal[ch]) for y, r in enumerate(out) for x, ch in enumerate(r) if ch in pal)
    return sp.Sprite(cells, base.ground, base.anchor)


IN_W, IN_H = REF_W - 8, REF_H - 8


def _draw_small(img: Image.Image, spr: sp.Sprite, cx: int, feet_y: int) -> None:
    big = Image.new('RGBA', (IN_W * 2, IN_H * 2), (0, 0, 0, 0))
    sp.draw(big, spr, cx * 2, feet_y * 2, 2)
    small = big.resize((IN_W, IN_H), Image.NEAREST)
    img.paste(small, (0, 0), small)
HEART = (' ## ## ', '#######', ' ##### ', '  ###  ', '   #   ')


def _inner(i: int) -> Image.Image:
    img = Image.new('RGB', (IN_W, IN_H), WHITE)
    d = ImageDraw.Draw(img)
    if i == 0:  # 朝霞雪山湖：山体分明暗面，湖里有倒影
        _grad(d, (0, 0, IN_W - 1, 27), '#6f7fd8', '#ffc49a', 6)
        d.ellipse([38, 14, 45, 21], fill='#ffe078')
        d.polygon([(26, 28), (42, 12), (55, 22), (55, 28)], fill='#9a94d0')
        d.polygon([(0, 28), (20, 5), (20, 28)], fill='#7d9be0')
        d.polygon([(20, 5), (40, 28), (20, 28)], fill='#4c64b8')
        d.polygon([(20, 5), (14, 12), (17, 11), (19, 13), (20, 11)], fill=WHITE)
        d.polygon([(20, 5), (20, 11), (22, 13), (24, 11), (26, 12)], fill='#d6e2ff')
        d.rectangle([0, 27, IN_W - 1, 29], fill='#3fae6a')
        for px in (3, 8, 46, 51):
            d.polygon([(px - 2, 28), (px, 22), (px + 2, 28)], fill='#1f6e46')
        d.rectangle([0, 30, IN_W - 1, IN_H - 1], fill='#4f7fd6')
        d.polygon([(2, 30), (20, 39), (38, 30)], fill='#6b8fe0')
        d.polygon([(16, 30), (20, 34), (24, 30)], fill='#c9d8ff')
        for lx, ly, w in ((34, 32, 6), (40, 34, 4), (8, 36, 5), (44, 37, 6)):
            d.line([lx, ly, lx + w, ly], fill='#ffe0b0')
    elif i == 1:  # 自画像：半身像，头后一圈暖光
        _grad(d, (0, 0, IN_W - 1, IN_H - 1), '#bfe3fa', '#7fb8e8', 4)
        d.ellipse([10, 1, IN_W - 11, IN_H + 8], fill='#ffeec2')
        sp.draw(img, sp.view('view-front'), IN_W / 2, IN_H + 16, 2)
    else:  # 合照：晚霞下两个人并肩，头顶一颗心
        _grad(d, (0, 0, IN_W - 1, 30), '#8f7ad8', '#ffb38a', 5)
        d.ellipse([22, 22, 33, 33], fill='#ffe078')
        d.rectangle([0, 31, IN_W - 1, IN_H - 1], fill='#3fae6a')
        d.line([0, 31, IN_W - 1, 31], fill='#2a8f53')
        _draw_small(img, sp.view('view-front'), 19, IN_H - 2)
        _draw_small(img, she_front(), 37, IN_H - 2)
        for yy, row in enumerate(HEART):
            for xx, ch in enumerate(row):
                if ch == '#':
                    d.point((25 + xx, 2 + yy), fill=RED)
    return img


@lru_cache(maxsize=None)
def ref_art(i: int) -> Image.Image:
    """三张参考：朝霞雪山湖 / 自画像 / 合照，金框。和画廊墙上挂的是同一张，飞过来外观不变。"""
    img = Image.new('RGB', (REF_W, REF_H), DARK_ORANGE)
    d = ImageDraw.Draw(img)
    d.rectangle([1, 1, REF_W - 2, REF_H - 2], fill=GOLD)
    d.rectangle([3, 3, REF_W - 4, REF_H - 4], fill=DARK_ORANGE)
    img.paste(_inner(i), (4, 4))
    d.line([2, 2, REF_W - 3, 2], fill='#fff1b8')
    return img


@lru_cache(maxsize=None)
def gallery_art(i: int, w: int, h: int) -> Image.Image:
    '''画廊墙上常驻的画：风景 / 晚霞海 / 花，金框和木框交替。'''
    rng = random.Random(i * 977 + 13)
    outer, inner = (DARK_ORANGE, GOLD) if i % 2 == 0 else (INK, WOOD_LINE)
    img = Image.new('RGB', (w, h), outer)
    d = ImageDraw.Draw(img)
    d.rectangle([1, 1, w - 2, h - 2], fill=inner)
    x0, y0, x1, y1 = 3, 3, w - 4, h - 4
    kind = i % 3
    if kind == 0:
        d.rectangle([x0, y0, x1, y1], fill=SKY)
        d.ellipse([x0 - 6, y1 - 9, x0 + (x1 - x0) * 2 // 3, y1 + 8], fill=TEAL)
        d.ellipse([x0 + (x1 - x0) // 3, y1 - 7, x1 + 8, y1 + 8], fill=GREEN)
        d.rectangle([x0, y1 + 1, x1, y1 + 1], fill=inner)
        sx = rng.randint(x0 + 3, x1 - 5)
        d.rectangle([sx, y0 + 2, sx + 3, y0 + 5], fill=GOLD)
    elif kind == 1:
        hz = y0 + (y1 - y0) // 2
        d.rectangle([x0, y0, x1, hz], fill=PINK)
        d.rectangle([x0, y0, x1, y0 + 3], fill=PURPLE)
        cx = rng.randint(x0 + 6, x1 - 6)
        d.ellipse([cx - 4, hz - 4, cx + 4, hz + 4], fill=GOLD)
        d.rectangle([x0, hz + 1, x1, y1], fill=BLUE)
        d.line([cx - 3, hz + 3, cx + 3, hz + 3], fill=GOLD)
    else:
        d.rectangle([x0, y0, x1, y1], fill='#fff4dc')
        d.rectangle([x0, y1 - 5, x1, y1], fill=GREEN)
        for _ in range(3):
            fx, fy = rng.randint(x0 + 3, x1 - 3), rng.randint(y0 + 4, y1 - 9)
            d.line([fx, fy, fx, y1 - 1], fill='#2a8f53')
            d.ellipse([fx - 2, fy - 2, fx + 2, fy + 2], fill=rng.choice((RED, ORANGE, PURPLE, PINK)))
    # 边框重画一次，盖住越界的形状
    d.rectangle([0, 0, w - 1, h - 1], outline=outer)
    d.rectangle([1, 1, w - 2, h - 2], outline=inner)
    d.rectangle([2, 2, w - 3, h - 3], outline=inner)
    return img


@lru_cache(maxsize=2)
def bubble_img(ok: bool) -> Image.Image:
    """画角上的小气泡：✓ 在右上角（尾巴朝左下），✗ 在左上角（尾巴朝右下）。"""
    w, h = 15, 15
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    tail = [(3, 10), (7, 10), (3, 14)] if ok else [(7, 10), (11, 10), (11, 14)]
    d.polygon(tail, fill=INK)
    d.rounded_rectangle([0, 0, w - 1, 11], radius=3, fill=WHITE, outline=INK)
    inner = [(4, 11), (6, 11), (4, 12)] if ok else [(8, 11), (10, 11), (10, 12)]
    d.polygon(inner, fill=WHITE)
    if ok:
        d.line([(4, 6), (6, 8), (10, 3)], fill=GREEN, width=2)
    else:
        d.line([(4, 3), (10, 8)], fill=RED, width=2)
        d.line([(10, 3), (4, 8)], fill=RED, width=2)
    return img


@lru_cache(maxsize=1)
def warm_room() -> Image.Image:
    img = Image.new('RGB', (WORLD_W, H), WARM_WALL)
    d = ImageDraw.Draw(img)
    d.rectangle([GALLERY_X, 0, WORLD_W, FLOOR_Y], fill=GALLERY_WALL)  # 画廊墙
    d.rectangle([GALLERY_X, 0, GALLERY_X + 1, FLOOR_Y], fill=WOOD_LINE)
    d.rectangle([GALLERY_X, 36, WORLD_W, 37], fill=WOOD_LINE)  # 挂画线
    d.rectangle([0, FLOOR_Y, WORLD_W, H], fill=WOOD)
    d.line([0, FLOOR_Y, WORLD_W, FLOOR_Y], fill=WOOD_LINE)
    for i, (x, y, w, h) in enumerate(GALLERY_ART):
        img.paste(gallery_art(i, w, h), (x, y))
    for wx, wy in WALL_REFS:  # 三张参考被取走后留下的钉子
        d.rectangle([wx + REF_W // 2 - 1, wy - 3, wx + REF_W // 2, wy - 2], fill=INK)
    x0, y0, x1, y1 = CANVAS
    d.rectangle([x0 + 4, y0 + 4, x1 + 4, y1 + 4], fill=CANVAS_SHADOW)
    for lx in LEGS_X:
        d.rectangle([lx, y1 + 3, lx + 2, 220], fill=INK)
    d.rectangle([x0 - 2, y0 - 2, x1 + 2, y1 + 2], fill=INK)
    d.rectangle(CANVAS, fill=WHITE)
    return img


# ---------------------------------------------------------------- 参考、小钟、便签
def ref_pos(i: int, t: float) -> tuple[float, float, bool]:
    if t >= T32:  # 「空白本身」：三幅一起滑到画布上方
        k = progress(t, T32 + 0.10, T32 + 0.60, 'inout')
        (px, py), (qx, qy) = PIN_REFS[i], TOP_REFS[i]
        return lerp(px, qx, k), lerp(py, qy, k), True
    t1 = PIN_T[i]
    t0 = t1 - 0.24
    (wx, wy), (px, py) = WALL_REFS[i], PIN_REFS[i]
    if t < t0:
        return wx, wy, False
    k = progress(t, t0, t1, 'out')
    return lerp(wx, px, k), lerp(wy, py, k) - 24 * math.sin(math.pi * k), t >= t1


def draw_refs(img: Image.Image, t: float) -> None:
    d = ImageDraw.Draw(img)
    for i in range(3):
        x, y, pinned = ref_pos(i, t)
        x, y = round(x), round(y)
        if LIGHT_T[i] - ONE <= t < PIN_T[i] - 0.24:
            d.rectangle([x - 3, y - 3, x + REF_W + 2, y + REF_H + 2], outline=ORANGE)
            d.rectangle([x - 2, y - 2, x + REF_W + 1, y + REF_H + 1], outline=GOLD)
        img.paste(ref_art(i), (x, y))
        if pinned:
            d.rectangle([x + REF_W // 2 - 1, y - 2, x + REF_W // 2, y - 1], fill=RED)


def draw_clocks(d: ImageDraw.ImageDraw, t: float) -> None:
    if not SHI - 0.12 <= t < XIE:
        return
    a = 2 * math.pi * progress(t, SHI, SHI + 0.24)
    for px, py in PIN_REFS:
        cx, cy = px + REF_W - 2, py - 1
        d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=WHITE, outline=INK)
        d.line([cx, cy, cx + round(3 * math.sin(a)), cy - round(3 * math.cos(a))], fill=RED)


def _paste_scaled(img: Image.Image, b: Image.Image, anchor: tuple[float, float], local: tuple[int, int], s: float) -> None:
    """按 s 缩放后贴上，local 这个点对齐到 anchor。"""
    w, h = max(1, round(b.width * s)), max(1, round(b.height * s))
    bb = b.resize((w, h), Image.NEAREST) if (w, h) != b.size else b
    img.paste(bb, (round(anchor[0] - local[0] * s), round(anchor[1] - local[1] * s)), bb)


def draw_bubbles(img: Image.Image, t: float) -> None:
    """「好」三幅依次弹出 ✓，「行」依次弹出 ✗，间隔 3 帧。"""
    for i in range(3):
        x, y, _ = ref_pos(i, t)
        for j, ok in enumerate((True, False)):
            t1 = snap((HAO, XING)[j]) + 3 * i * ONE
            if t < t1 - ONE or (ok and i == 0 and t >= FLY0):
                continue
            k = progress(t, t1 - ONE, t1 + 0.12, 'out')
            s = k + 0.35 * math.sin(math.pi * k)
            tip = (3, 14) if ok else (11, 14)
            ax = x + REF_W - 26 if ok else x + REF_W - 4
            _paste_scaled(img, bubble_img(ok), (ax, y + 1), tip, max(s, 0.05))


def draw_notebook(d: ImageDraw.ImageDraw, x: float, t: float) -> None:
    """「写下」：掏出小本子举到胸前，铅笔一行行记。TODO 正式素材 hero_write_note。"""
    up = progress(t, XIE - 0.20, XIE, 'out') * (1 - progress(t, XING + 0.20, XING + 0.40, 'inout'))
    nx, ny = round(x + 14), round(lerp(FEET_Y - 14, FEET_Y - 27, up))
    d.rectangle([nx - 1, ny - 1, nx + 16, ny + 18], fill=INK)
    d.rectangle([nx, ny, nx + 15, ny + 17], fill=WHITE)
    d.rectangle([nx, ny, nx + 1, ny + 17], fill=RED)
    n = max(0, min(5, int((t - XIE) / 0.26)))
    for k in range(n):
        d.line([nx + 4, ny + 3 + 3 * k, nx + 13 - (k % 2) * 3, ny + 3 + 3 * k], fill=GREY_MID)
    if XIE <= t < XING + 0.20:
        px, py = nx + 4 + int(t * FPS) % 8, ny + 3 + 3 * min(n, 4)
        d.line([px, py, px + 4, py - 7], fill=INK, width=3)
        d.line([px, py, px + 4, py - 7], fill=GOLD, width=1)
        d.point((px, py), fill=INK)
        draw_hand(d, (px + 4, py - 6))
    draw_hand(d, (nx - 1, ny + 13))


def land_hand() -> tuple[float, float]:
    sh = shoulder32(X32_0)
    rest = (sh[0] + (BRUSH_L + 4) * UP[0], sh[1] + (BRUSH_L + 4) * UP[1])
    return brush_pose(sh, rest)[0]


def draw_flight(img: Image.Image, t: float) -> None:
    """雪山那幅的 ✓ 气泡飞下来，带一串绿点，落到手里一闪，变成画笔。"""
    if not FLY0 <= t < FLY1 + 0.20:
        return
    d = ImageDraw.Draw(img)
    x0, y0, _ = ref_pos(0, t)
    sx, sy = x0 + REF_W - 22, y0 - 6
    hx, hy = land_hand()

    def arc(k: float) -> tuple[float, float]:
        return lerp(sx, hx, k), lerp(sy, hy, k) - 30 * math.sin(math.pi * k)

    if t < FLY1:
        k = progress(t, FLY0, FLY1, 'inout')
        for back in (0.30, 0.20, 0.10):
            px, py = arc(max(0.0, k - back))
            d.rectangle([round(px) - 1, round(py) - 1, round(px) + 1, round(py) + 1], fill=GREEN)
        _paste_scaled(img, bubble_img(True), arc(k), (7, 6), lerp(1.4, 0.7, k))
    else:
        k = progress(t, FLY1, FLY1 + 0.20, 'out')
        r = round(lerp(3, 10, k))
        cx, cy = round(hx), round(hy)
        d.rectangle([cx - r, cy - 1, cx + r, cy], fill=GOLD)
        d.rectangle([cx - 1, cy - r, cx, cy + r], fill=GOLD)


# ---------------------------------------------------------------- 画笔与手臂
def _stamp(d: ImageDraw.ImageDraw, p0: tuple[float, float], p1: tuple[float, float], w: int, col: str) -> None:
    '''沿线段盖 w×w 的方块，画出整像素粗线。'''
    n = max(1, round(math.dist(p0, p1)))
    h = w // 2
    for i in range(n + 1):
        x, y = round(lerp(p0[0], p1[0], i / n)), round(lerp(p0[1], p1[1], i / n))
        d.rectangle([x - h, y - h, x - h + w - 1, y - h + w - 1], fill=col)


def _along(p: tuple[float, float], u: tuple[float, float], s: float) -> tuple[float, float]:
    return p[0] + u[0] * s, p[1] + u[1] * s


def draw_brush(d: ImageDraw.ImageDraw, hand: tuple[float, float], tip: tuple[float, float]) -> None:
    '''木杆 + 银色金属箍 + 蓝色笔头。hand 握在杆尾往上 5 像素处。'''
    dist = math.dist(hand, tip) or 1.0
    u = ((tip[0] - hand[0]) / dist, (tip[1] - hand[1]) / dist)
    butt, fer0, fer1 = _along(hand, u, -5), _along(tip, u, -11), _along(tip, u, -7)
    _stamp(d, butt, fer0, 4, INK)
    _stamp(d, fer0, fer1, 5, INK)
    _stamp(d, fer1, tip, 4, INK)
    _stamp(d, butt, fer0, 2, HANDLE)
    _stamp(d, _along(butt, u, 2), _along(fer0, u, -3), 1, HANDLE_HI)
    _stamp(d, fer0, fer1, 3, GREY_LIGHT)
    _stamp(d, fer1, _along(tip, u, -2), 2, BRISTLE)
    _stamp(d, _along(tip, u, -2), tip, 1, BRISTLE_TIP)


def draw_hand(d: ImageDraw.ImageDraw, p: tuple[float, float]) -> None:
    x, y = round(p[0]), round(p[1])
    d.rectangle([x - 2, y - 2, x + 2, y + 2], fill=INK)
    d.rectangle([x - 1, y - 1, x + 1, y + 1], fill=GOLD)


def draw_arm(d: ImageDraw.ImageDraw, shoulder: tuple[float, float], hand: tuple[float, float]) -> None:
    _stamp(d, shoulder, hand, 6, INK)
    _stamp(d, shoulder, hand, 4, CLOTH)


def rest_tip(hand: tuple[float, float], side: int) -> tuple[float, float]:
    '''笔竖着握在身侧（side=+1 笔头偏右，-1 偏左）。'''
    return hand[0] + BRUSH_L * UP[0] * side, hand[1] + BRUSH_L * UP[1]


def brush_pose(shoulder: tuple[float, float], tip: tuple[float, float]) -> tuple[tuple[float, float], tuple[float, float]]:
    '''笔长固定：手 = 笔尖往肩膀退 BRUSH_L；够不着就让手臂最短 4 像素。'''
    dist = math.dist(shoulder, tip) or 1.0
    u = ((tip[0] - shoulder[0]) / dist, (tip[1] - shoulder[1]) / dist)
    if dist < BRUSH_L + 4:
        hand = _along(shoulder, u, 4)
        return hand, _along(hand, u, BRUSH_L)
    return _along(tip, u, -BRUSH_L), tip


def draw_held_brush(d: ImageDraw.ImageDraw, hand: tuple[float, float], side: int) -> None:
    draw_brush(d, hand, rest_tip(hand, side))
    draw_hand(d, hand)


# ---------------------------------------------------------------- 山脊线
@lru_cache(maxsize=1)
def _ridge_acc() -> tuple[float, ...]:
    acc = [0.0]
    for a, b in zip(RIDGE, RIDGE[1:]):
        acc.append(acc[-1] + math.dist(a, b))
    return tuple(acc)


def ridge_at(s: float) -> tuple[float, float]:
    acc = _ridge_acc()
    s = max(0.0, min(s, acc[-1]))
    for i in range(len(RIDGE) - 1):
        if s <= acc[i + 1]:
            k = (s - acc[i]) / (acc[i + 1] - acc[i])
            (x0, y0), (x1, y1) = RIDGE[i], RIDGE[i + 1]
            return lerp(x0, x1, k), lerp(y0, y1, k)
    return RIDGE[-1]


def drawn_len(t: float) -> float:
    '''笔尖已经走过的长度；还没起笔返回 -1。'''
    return _ridge_acc()[-1] * progress(t, KONG2, DENG, 'inout') if t >= KONG2 else -1.0


def draw_stroke(d: ImageDraw.ImageDraw, t: float) -> None:
    '''笔触只出现在笔尖已经走过的地方；「眼」主峰冒出雪顶。'''
    n = drawn_len(t)
    if n < 0:
        return
    if t >= snap(YAN):  # 「眼」：山体浅蓝从山脊往下铺开，底下一条绿地，白雪顶压在浅蓝上（配色同第一张参考）
        k = progress(t, snap(YAN), snap(YAN) + 0.20, 'out')
        base = RIDGE[0][1] + 2
        d.polygon(list(RIDGE) + [(RIDGE[-1][0], base), (RIDGE[0][0], base)], fill=MOUNTAIN)
        cut = round(lerp(RIDGE[4][1], base + 6, k))
        d.rectangle([RIDGE[0][0] - 2, cut, RIDGE[-1][0] + 2, base + 6], fill=WHITE)
        if k >= 1:
            d.rectangle([RIDGE[0][0] - 8, base, RIDGE[-1][0] + 8, base + 3], fill=GREEN)
            d.rectangle([RIDGE[0][0] - 8, base + 3, RIDGE[-1][0] + 8, base + 3], fill='#2a8f53')
        d.polygon(SNOW, fill=WHITE, outline=PAINT_HI)
    pts = [ridge_at(s) for s in range(0, int(n) + 1)] + [ridge_at(n)]
    for x, y in pts:
        x, y = round(x), round(y)
        d.rectangle([x - 1, y - 1, x + 2, y + 2], fill=PAINT)
    for x, y in pts:
        d.point((round(x), round(y) - 1), fill=PAINT_HI)
    if snap(YAN) <= t < snap(YAN) + 0.24:  # 雪顶一闪
        for sx, sy in ((256, 142), (232, 146)):
            d.rectangle([sx, sy - 2, sx, sy + 2], fill=GOLD)
            d.rectangle([sx - 2, sy, sx + 2, sy], fill=GOLD)


def draw_cursor(d: ImageDraw.ImageDraw, t: float) -> None:
    '''镜头 11 的光标：「的」冒出来闪；「瞪」像镜头 10 那样压成横线、压成点、熄灭。'''
    if t < DE:
        return
    if t < OFF0:
        if int((t - DE) * 2) % 2 == 0:
            d.rectangle([239, 100, 240, 111], fill=INK)
        return
    seq = ((236, 103, 243, 108), (232, 105, 247, 106), (236, 105, 243, 106), (239, 105, 240, 106), (239, 105, 240, 106))
    i = int((t - OFF0) * FPS + 1e-6)
    if i < len(seq):
        d.rectangle(seq[i], fill=INK)


def draw_dust(d: ImageDraw.ImageDraw, t: float) -> None:
    if not DE <= t < KONG2 + 0.3:
        return
    for dx, ph in ((132, 0.0), (196, 0.3), (286, 0.6), (352, 0.15), (250, 0.45)):
        y = 30 + ((t - DE) * 26 + ph * 120) % 170
        d.rectangle([dx, round(y), dx + 1, round(y) + 1], fill=GREY_MID)


# ---------------------------------------------------------------- 房间变冷 / 被一笔推暖
@lru_cache(maxsize=1)
def _grid() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    ys, xs = np.mgrid[0:H, 0:WORLD_W].astype(np.float32)
    x0, y0, x1, y1 = CANVAS
    dx = np.maximum(np.maximum(x0 - xs, xs - x1), 0)
    dy = np.maximum(np.maximum(y0 - ys, ys - y1), 0)
    return np.hypot(dx, dy), xs, ys


def cold_mask(t: float) -> np.ndarray | None:
    '''0 暖、1 冷。冷从四周往画布收拢（画布本身一直是白的），起笔后暖色从笔触往外推。'''
    if t < KE2 or t >= 132.75:
        return None
    d, xs, ys = _grid()
    a = np.clip((d - lerp(460, 0, progress(t, KE2, 131.30, 'inout'))) / 12, 0, 1)
    n = drawn_len(t)
    if n >= 0:
        near = np.full(d.shape, 1e9, np.float32)
        for s in list(np.arange(0, n, 6.0)) + [n]:
            px, py = ridge_at(float(s))
            near = np.minimum(near, np.hypot(xs - px, ys - py))
        a = a * np.clip((near - lerp(0, 760, progress(t, KONG2, 132.75, 'out'))) / 16, 0, 1)
    return a


def apply_cold(img: Image.Image, a: np.ndarray) -> Image.Image:
    arr = np.asarray(img).astype(np.float32)
    lum = arr @ np.array([0.30, 0.59, 0.11], np.float32)
    cold = 0.15 * arr + 0.85 * lum[..., None] * np.array([0.965, 0.962, 0.94], np.float32)
    out = arr + (cold - arr) * a[..., None]
    return Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8))


# ---------------------------------------------------------------- 人物
def one_finger(k: float) -> sp.Sprite:
    '''举起食指（同镜头 11 的占位做法）。TODO 正式素材 hero_one_finger。'''
    spr = sp.action('point', 8 / FPS * k + (1 if k >= 1 else 0) * 2 / FPS, loop=False)
    if max(x for x, _, _ in spr.cells) <= 29:
        return spr
    cells = tuple(((29 + (y - 20), 20 - (x - 27)) if x >= 27 and 20 <= y <= 22 else (x, y)) + (c,)
                  for x, y, c in spr.cells)
    return sp.Sprite(cells, spr.ground, spr.anchor)


def cycle(seq: str, t: float, t0: float, step: float = 0.12) -> sp.Sprite:
    frames = sp.sequence(seq)
    return frames[int(max(0.0, t - t0) / step) % len(frames)][0]


def _play(frames: tuple[tuple[sp.Sprite, float], ...], local: float) -> sp.Sprite:
    acc = 0.0
    for spr, dur in frames:
        acc += dur
        if local < acc:
            return spr
    return frames[-1][0]


def hero30(t: float) -> tuple[sp.Sprite, float, int]:
    '''(精灵, x, 握笔的一侧)。+1：侧身朝右，笔在身前；-1：正面，笔换到另一只手。'''
    jitter = 1 if int(t * FPS) % 2 else -1
    if t < KA:
        return sp.view('view-right'), HERO_X, 1
    if t < BU:  # 「卡在第一步」：原地迈步，脚底不动，左右颤 1 像素
        return cycle('walk-right', t, KA), HERO_X + jitter, 1
    if t < YING:
        return sp.view('view-right'), HERO_X, 1
    if t < LE:  # 「硬憋」：颤动  TODO hero_strain
        return sp.view('view-right'), HERO_X + jitter, 1
    if t < ZHI:
        return sp.view('view-right'), HERO_X, 1
    if t < YI:
        return sp.view('view-front'), HERO_X, -1
    return one_finger(progress(t, YI, YI + 0.48, 'out')), HERO_X, -1


def hand30(x: float, side: int) -> tuple[float, float]:
    return (x + 7, FEET_Y - 15) if side > 0 else (x - 13, FEET_Y - 16)


def draw_fx30(img: Image.Image, t: float) -> None:
    '''尘土、汗滴、呼气、"1"徽章。'''
    d = ImageDraw.Draw(img)
    x, fy = HERO_X, FEET_Y
    if BU - ONE <= t < BU + 0.24:
        k = progress(t, BU - ONE, BU + 0.18, 'out')
        r = round(lerp(2, 6, k))
        for dx in (-12, 12):
            d.ellipse([x + dx - r, fy - 2 - r, x + dx + r, fy - 2 + r // 2], fill=GREY_LIGHT, outline=GREY_MID)
    if YING <= t < LE + 0.25:
        k = progress(t, LE, LE + 0.25, 'out')
        sx, sy = lerp(x + 8, x + 30, k), lerp(fy - 52, fy - 66, k) - 8 * math.sin(math.pi * k)
        sx, sy = round(sx), round(sy)
        d.rectangle([sx - 1, sy - 1, sx + 2, sy + 4], fill=INK)
        d.rectangle([sx, sy, sx + 1, sy + 3], fill=SKY)
    if LE - ONE <= t < LE + 0.34:
        k = progress(t, LE - ONE, LE + 0.20, 'out')
        r = round(lerp(3, 8, k))
        cx = round(x + 24 + 8 * k)
        d.ellipse([cx - r, fy - 42 - r, cx + r, fy - 42 + r], fill=WHITE, outline=GREY_MID)
    if t >= JIAN - ONE:
        k = progress(t, JIAN - ONE, JIAN + 0.12, 'out')
        r = round(10 * k + 3 * math.sin(math.pi * k))
        cx, cy = x + 20, fy - 80
        if r > 0:
            d.ellipse([cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1], fill=INK)
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GOLD)
        if k >= 0.8:
            draw_digits(img, '1', cx - 2, cy - 5, INK, 2)


def hero31(t: float) -> tuple[sp.Sprite, float, int]:
    if t < WALK_IN[0]:
        return sp.view('view-right'), HERO_X, 1
    if t < WALK_IN[1]:
        return cycle('walk-right', t, WALK_IN[0]), lerp(HERO_X, HERO_GALLERY_X, progress(t, *WALK_IN)), 1
    if t < WALK_BACK[0]:
        return sp.view('view-rear-quarter'), HERO_GALLERY_X, 1
    if t < WALK_BACK[1]:
        return cycle('walk-left', t, WALK_BACK[0]), lerp(HERO_GALLERY_X, HERO_X, progress(t, *WALK_BACK)), -1
    return sp.view('view-right'), HERO_X, 1


# 镜头 32：人物站位跟着笔尖挪 0.6 倍（小步），其余靠手臂
def hero_x_for_tip(tx: float) -> float:
    return 236 + 0.6 * (tx - 236) - 6


X32_0, X32_1 = hero_x_for_tip(RIDGE[0][0]), hero_x_for_tip(RIDGE[-1][0])
WALK32 = (T32, T32 + 0.70)
TURN32 = T32 + 0.85


def _lerp_p(a: tuple[float, float], b: tuple[float, float], k: float) -> tuple[float, float]:
    return lerp(a[0], b[0], k), lerp(a[1], b[1], k)


def shoulder32(x: float) -> tuple[float, float]:
    return x + 12, FEET_Y - 18


def tip32(t: float, x: float) -> tuple[float, float]:
    '''笔尖：举起 → 「可」犹豫着缩回一半 → 「着」抬回起笔点 → 画山脊线 → 放下。'''
    sx, sy = shoulder32(x)
    rest = (sx + (BRUSH_L + 4) * UP[0], sy + (BRUSH_L + 4) * UP[1])
    if t < FLY1:  # 笔还没出现
        return None
    if t < KONG2:
        return _lerp_p(rest, RIDGE[0], progress(t, FLY1, KONG2, 'out'))
    if t < DENG:
        return ridge_at(drawn_len(t))
    if t < 132.60:
        return RIDGE[-1]
    return _lerp_p(RIDGE[-1], rest, progress(t, 132.60, 132.90, 'out'))


def hero32(t: float) -> tuple[sp.Sprite, float, tuple[float, float] | None, int]:
    '''(精灵, x, 举臂时的笔尖目标 or None, 握笔一侧)。'''
    if t < WALK32[1]:
        return cycle('walk-right', t, WALK32[0]), lerp(HERO_X, X32_0, progress(t, *WALK32)), None, 1
    if t < TURN32:
        return sp.view('view-rear-quarter'), X32_0, None, 1
    if t < KONG2:
        x = X32_0
    elif t < DENG:
        x = hero_x_for_tip(ridge_at(drawn_len(t))[0])
    else:
        x = X32_1
    if t < TAIL0:
        spr = cycle('walk-back', t, KONG2, 0.09) if KONG2 <= t < DENG else sp.view('view-back')
        return spr, x, tip32(t, x), 1
    lt = t - TAIL0  # 片尾：转正面，点头
    frames = tuple((s, dur * 0.6) for s, dur in sp.sequence('turn-back')[:-1][::-1])
    total = sum(dur for _, dur in frames)
    if lt < total:
        return _play(frames, lt), x, None, 1
    if lt < total + 0.10:
        return sp.view('view-front'), x, None, -1
    return sp.action('nod', lt - total - 0.10, loop=False), x, None, -1


# ---------------------------------------------------------------- 世界
def world(t: float) -> Image.Image:
    img = warm_room().copy()
    d = ImageDraw.Draw(img)
    draw_refs(img, t)
    draw_bubbles(img, t)
    draw_clocks(d, t)
    if t < T31:  # 镜头 30 空手（2026-12-15 用户确认）
        spr, x, _ = hero30(t)
        draw_hero(img, spr, x, FEET_Y)
        draw_fx30(img, t)
    elif t < T32:
        spr, x, _ = hero31(t)
        draw_hero(img, spr, x, FEET_Y)
        if XIE - 0.20 <= t < XING + 0.40:
            draw_notebook(d, x, t)
        draw_viewfinder_track(img, t, VF31, t_end=SHI + 0.30)
    else:
        draw_stroke(d, t)
        draw_cursor(d, t)
        draw_dust(d, t)
        spr, x, tip, side = hero32(t)
        draw_hero(img, spr, x, FEET_Y)
        if tip is not None:
            sh = shoulder32(x)
            hand, tp = brush_pose(sh, tip)
            draw_arm(d, sh, hand)
            draw_brush(d, hand, tp)
            draw_hand(d, hand)
        elif t >= TAIL0:
            hand = (x + 12, FEET_Y - 15) if side > 0 else (x - 13, FEET_Y - 16)
            draw_held_brush(d, hand, side)
        draw_flight(img, t)
    return img


# ---------------------------------------------------------------- 模块接口
def frame(t: float) -> Image.Image:
    if t < T31 - 1e-6:
        return shoot(world(t), CAM30, t)
    if t < T32 - 1e-6:
        return shoot(world(t), CAM31, t)
    img = world(t)
    a = cold_mask(t)
    if a is not None:
        img = apply_cold(img, a)
    return shoot(img, CAM32, t)


def _hit(word_t: float) -> float:
    return round(word_t - ONE, 3)


CUES: list[Cue] = [
    Cue(_hit(BU), 'sfx_land', -20), Cue(YING, 'sfx_strain', -20, dur=0.32), Cue(_hit(LE), 'sfx_puff', -14),
    Cue(_hit(JIAN), 'sfx_pop', -18),
    *[Cue(_hit(x), 'sfx_blip', -20) for x in LIGHT_T],
    *[Cue(_hit(x), 'sfx_pin', -18) for x in PIN_T],
    Cue(_hit(KAN), 'sfx_shutter', -12), Cue(SHI, 'sfx_clock_fast', -18, dur=0.24),
    Cue(XIE, 'sfx_pen', -20, dur=1.40), Cue(_hit(HAO), 'sfx_pop', -18), Cue(_hit(XING), 'sfx_pop', -18),
    Cue(FLY0, 'sfx_whoosh_in', -18), Cue(_hit(FLY1), 'sfx_sparkle', -18), Cue(KE2, 'sfx_whoosh_out', -22),
    Cue(KONG2, 'sfx_brush', -8, dur=0.56), Cue(_hit(DENG), 'sfx_crt_off', -14), Cue(_hit(YAN), 'sfx_sparkle', -16),
]
