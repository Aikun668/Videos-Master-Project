"""镜头 26–29（96.70–117.32）：标杆先低后高（整屏） → 上台演示 → 看完同学再看自己 → 标杆被抬高了。

骨架版：时间点、构图、镜头先跑通。TODO：96.70 推屏接头、正式表情素材（hero_proud/droop/look_up）、
布晃动、同学作品闪一下。
"""

from __future__ import annotations

import importlib
import math
import random
from functools import lru_cache
from types import ModuleType

from PIL import Image, ImageDraw

import audio
import expressions
import sprites as sp
from core import (
    BLUE, CLOTH, DARK_ORANGE, FADED, FADED_LIGHT, FEET_Y, FLOOR_Y, FPS, FRAME_BG, GOLD, GREEN, INK, ORANGE, OUT_H,
    OUT_W, PINK, PURPLE, RED, TEAL, WARM_WALL, WHITE, WOOD, WOOD_LINE, H, W, Key, VFStop, camera, draw_hero,
    draw_viewfinder_track, lerp, progress, shoot,
)

SPAN = (96.70, 117.32)
T26, T27, T28, T29 = 96.70, 103.54, 108.04, 113.20


def snap(t: float) -> float:
    return round(t * FPS) / FPS


@lru_cache(maxsize=None)
def _head_shift(view_id: str, dy: int) -> sp.Sprite:
    """TODO 正式素材：头部（第 4–16 行）整体上/下移 dy 像素，近似 proud(-1) / droop(+2) / look_up(背面 -1)。"""
    spr = sp.view(view_id)
    body = tuple(c for c in spr.cells if c[1] > 16)
    fill = tuple(c for c in spr.cells if c[1] == 16) if dy < 0 else ()
    head = tuple((x, y + dy, col) for x, y, col in spr.cells if y <= 16)
    return sp.Sprite(body + fill + head, spr.ground, spr.anchor)


PROUD, DROOP = expressions.expression("hero_proud"), expressions.expression("hero_droop")
LOOK_UP = _head_shift("view-back", -1)  # 和镜头 25 同一个近似，保证衔接

# ---------------------------------------------------------------- 镜头 26：整屏单房间，按时间先后演（沿用镜头 25 的房间）
BLOCK_W, BLOCK_H, TOWER_X, HERO_X26 = 28, 32, 196, 250
TOWER_TOP = FLOOR_Y - 2 * BLOCK_H  # 150
BAR_LOW, BAR_HIGH = TOWER_TOP - 5, 76  # 低标杆深红下沿正好贴塔顶；高标杆 = 镜头 25 终点
T_FADE, T_DROP, T_RAISE, T_GAP = (0.08, 0.28), (0.28, 0.70), (3.40, 3.90), (5.04, 5.24)


@lru_cache(maxsize=1)
def _prev() -> ModuleType:
    # 唯一一处跨模块引用：96.70 接头 + 房间/best_work 用同一套素材（用户 2026-12-15 同意）
    return importlib.import_module('shots.s23_25')


@lru_cache(maxsize=1)
def _prev_last() -> Image.Image:
    p = _prev()
    return p.frame(p.SPAN[1] - 1 / FPS)


@lru_cache(maxsize=1)
def _room26() -> Image.Image:
    # 镜头 25 的房间收拾干净：天花板在最高处，碎板碎屑拿掉，旧标杆虚线保留
    p = _prev()
    img = p._room_b_static().copy()
    d = ImageDraw.Draw(img)
    by = p.BEAM_Y1
    d.rectangle([40, 0, 440, by - 9], fill=p.SIDE)
    d.rectangle([40, by - 8, 440, by - 1], fill=CLOTH)
    d.rectangle([40, by, 440, by + 1], fill=INK)
    for x in range(58, 440, 8):
        d.rectangle([x, p.OLD_LINE_Y, x + 3, p.OLD_LINE_Y], fill=p.OLD_LINE_COL)
    return img


def _ruler(d: ImageDraw.ImageDraw, bar_y: int) -> None:
    p = _prev()
    for ty in p.RULER_TICKS:
        if bar_y <= ty <= p.OLD_LINE_Y:
            d.rectangle([48, ty, 55, ty], fill=RED)


def _draw_bar(d: ImageDraw.ImageDraw, y: float, x0: int, x1: int, flash: bool = False) -> None:
    y = round(y)
    for i, x in enumerate(range(x0, x1, 10)):
        d.rectangle([x, y, x + 9, y + 3], fill=RED if i % 2 == 0 else (GOLD if flash else WHITE))
    d.rectangle([x0, y + 4, x1 - 1, y + 4], fill='#b8322a')


def _draw_blocks(d: ImageDraw.ImageDraw, lt: float, t0: float, t1: float) -> None:
    mid = (t0 + t1) / 2
    for i, (a, b) in enumerate(((t0, mid), (mid, t1))):
        if lt < a:
            continue
        rest = FLOOR_Y - BLOCK_H * (i + 1)
        y = round(lerp(rest - 16, rest, progress(lt, a, b, 'out')))
        d.rectangle([TOWER_X, y, TOWER_X + BLOCK_W - 1, y + BLOCK_H - 1], fill=INK)
        d.rectangle([TOWER_X + 2, y + 2, TOWER_X + BLOCK_W - 3, y + BLOCK_H - 3], fill=GOLD)


def _hero26(lt: float) -> sp.Sprite:
    if lt < T_DROP[0]:
        return LOOK_UP  # 和镜头 25 最后一帧同一个背面仰头
    if lt < 1.84:
        return sp.action('idle', lt)
    if lt < T_RAISE[0]:
        return PROUD  # 够到了：得意
    if lt < T_GAP[1]:
        return sp.view('view-front')  # 标杆升走：愣住
    return DROOP  # 量出差距：泄气


def _frame26(t: float) -> Image.Image:
    lt = t - T26
    img = _room26().copy()
    d = ImageDraw.Draw(img)
    if lt < T_RAISE[0]:
        dip = 2 * progress(lt, 0.76, 0.86, 'in') * (1 - progress(lt, 0.86, 1.0))
        bar = lerp(BAR_HIGH, BAR_LOW, progress(lt, *T_DROP, 'out')) + dip
    else:
        bar = lerp(BAR_LOW, BAR_HIGH, progress(lt, *T_RAISE, 'out'))
    _ruler(d, round(bar))
    _draw_blocks(d, lt, 1.20, 1.72)
    _draw_bar(d, bar, 58, 438, T_RAISE[1] <= lt < T_RAISE[1] + 0.10)
    draw_hero(img, _hero26(lt), HERO_X26, FEET_Y)
    if 2.64 <= lt < T_RAISE[0] + 0.30:  # 光环：冒出来 → 标杆一升就掉下去消失
        fall = progress(lt, T_RAISE[0], T_RAISE[0] + 0.30, 'in')
        y = round(lerp(184, 170, progress(lt, 2.64, 2.80, 'out')) + 30 * fall)
        if fall < 0.85:
            d.ellipse([HERO_X26 - 8, y, HERO_X26 + 8, y + 3], outline=GOLD)
        for j, dx in enumerate((-14, 4, 16)):
            cy = round(lerp(166, 206, progress(lt, 2.80 + j * 0.05, 3.6 + j * 0.05)))
            d.rectangle([HERO_X26 + dx, cy, HERO_X26 + dx + 1, cy + 1], fill=(PINK, TEAL, ORANGE)[j])
    if lt >= T_GAP[0]:  # 量尺：塔顶 → 标杆下沿
        gx = TOWER_X - 6
        top = round(lerp(TOWER_TOP, BAR_HIGH + 5, progress(lt, *T_GAP, 'out')))
        d.rectangle([gx, top, gx + 1, TOWER_TOP], fill=RED)
        d.rectangle([gx - 2, TOWER_TOP, gx + 3, TOWER_TOP], fill=RED)
        d.rectangle([gx - 2, top, gx + 3, top], fill=RED)
    res = img.resize((OUT_W, OUT_H), Image.NEAREST)
    k = progress(lt, *T_FADE)
    if k < 1:  # 接头：从镜头 25 最后一帧淡到收拾干净的同一个房间
        prev = _prev_last().convert('RGB').resize((OUT_W, OUT_H), Image.NEAREST)
        return Image.blend(prev, res, k)
    return res


# ---------------------------------------------------------------- 镜头 27–29：教室讲台（世界 480×270）
EASEL_XS = (24, 82, 146, 216)
# 同学作品一幅比一幅大（x, y, w, h），底边都在 y=155
WORKS = tuple((x, 156 - h, w, h) for x, (w, h) in zip(EASEL_XS, ((46, 38), (52, 42), (58, 46), (66, 52))))
OWN_X, OWN_Y, HERO_X27 = 352, 128, 410
CLOTH_T = tuple(T28 + k for k in (1.20, 1.56, 1.84, 2.16))
VF28 = (VFStop(snap(108.40), (WORKS[0][0], WORKS[0][1], WORKS[0][0] + WORKS[0][2] - 1, WORKS[0][1] + WORKS[0][3] - 1)), VFStop(snap(110.84), (OWN_X, OWN_Y, OWN_X + 28, OWN_Y + 25)))
CAM27 = camera(Key(T27, 240, 135, 1.0))
CAM28 = camera(Key(T28 + 0.12, 240, 135, 1.0), Key(T28 + 0.36, 155, 135, 1.5, "out"),
               Key(T28 + 2.56, 155, 135, 1.5), Key(T28 + 2.80, 370, 150, 1.3, "out"))
CAM29 = camera(Key(T29 + 1.40, OWN_X + 14, OWN_Y - 7, 1.8), Key(T29 + 1.92, 380, 150, 1.4),
               Key(T29 + 2.50, 380, 150, 1.4), Key(T29 + 2.80, 240, 135, 1.0, "out"))


@lru_cache(maxsize=1)
def _class_static() -> Image.Image:
    img = Image.new("RGB", (W, H), WARM_WALL)
    d = ImageDraw.Draw(img)
    d.rectangle([60, 22, 420, 92], fill=WOOD_LINE)
    d.rectangle([63, 25, 417, 89], fill="#2f4a3a")  # 黑板（缩矮，给作品让位）
    for x0, y0, x1 in ((80, 36, 150), (80, 44, 128), (330, 36, 400), (352, 44, 400)):  # 粉笔字迹
        d.line([x0, y0, x1, y0], fill="#8fa898")
    d.rectangle([58, 93, 422, 95], fill=WOOD_LINE)  # 粉笔槽
    for x, c in ((120, WHITE), (128, GOLD), (380, PINK)):
        d.rectangle([x, 91, x + 5, 92], fill=c)
    d.rectangle([300, 90, 311, 92], fill=CLOTH)  # 黑板擦
    d.rectangle([0, FLOOR_Y, W, H], fill=WOOD)
    d.line([0, FLOOR_Y, W, FLOOR_Y], fill=WOOD_LINE)
    for x, w, y, h in [(x, w, y, h) for x, y, w, h in WORKS] + [(OWN_X, 29, OWN_Y, 26)]:
        d.line([x + 4, y + h, x, FLOOR_Y + 6], fill=DARK_ORANGE, width=2)
        d.line([x + w - 5, y + h, x + w - 1, FLOOR_Y + 6], fill=DARK_ORANGE, width=2)
    return img


def _spark(d: ImageDraw.ImageDraw, x: int, y: int) -> None:
    d.rectangle([x, y - 2, x, y + 2], fill=GOLD)
    d.rectangle([x - 2, y, x + 2, y], fill=GOLD)


def _star_dots(d: ImageDraw.ImageDraw, w: int, h: int, seed: int, n: int, col: str) -> None:
    rng = random.Random(seed)
    for _ in range(n):
        d.point((rng.randrange(1, w - 1), rng.randrange(1, max(2, h))), fill=col)


@lru_cache(maxsize=None)
def _art(i: int, w: int, h: int) -> Image.Image:
    # 同学作品：0 海边日落 / 1 向日葵 / 2 城市夜景 / 3 极光湖景，一幅比一幅精致
    img = Image.new('RGB', (w, h), WHITE)
    d = ImageDraw.Draw(img)
    g = _prev()._vgrad
    if i == 0:
        hz = h * 3 // 5
        g(d, (0, 0, w - 1, hz - 1), '#7a5cc9', '#ffb36b', 6)
        cx, r = w // 2, h // 5
        d.ellipse([cx - r, hz - r, cx + r, hz + r], fill=GOLD)
        g(d, (0, hz, w - 1, h - 1), '#3b6fd8', '#1f3f8a', 4)
        for k, yy in enumerate(range(hz + 2, h - 1, 3)):  # 水面倒影
            hw = max(1, r - 2 * k)
            d.rectangle([cx - hw, yy, cx + hw, yy], fill=GOLD)
        d.rectangle([3, 4, 9, 5], fill='#ffd9e6')  # 云
    elif i == 1:
        g(d, (0, 0, w - 1, h - 1), '#8cc8f2', '#e2f4ff', 5)
        gy = h * 2 // 3
        d.rectangle([0, gy, w - 1, h - 1], fill=GREEN)
        d.rectangle([0, gy, w - 1, gy], fill='#2a8f53')
        d.rectangle([w - 14, 4, w - 6, 6], fill=WHITE)
        d.rectangle([w - 12, 3, w - 8, 3], fill=WHITE)
        for fx, fy, r in ((w // 5, h // 2, 4), (w // 2, h * 2 // 5, 5), (w * 4 // 5, h // 2 + 2, 4)):
            d.line([fx, fy, fx, h - 1], fill='#2a8f53', width=2)
            d.rectangle([fx + 2, fy + r + 4, fx + 4, fy + r + 5], fill='#2a8f53')
            d.ellipse([fx - r - 2, fy - r - 2, fx + r + 2, fy + r + 2], fill='#ffc928')
            d.ellipse([fx - r + 1, fy - r + 1, fx + r - 1, fy + r - 1], fill='#7a4a1f')
    elif i == 2:
        g(d, (0, 0, w - 1, h - 1), '#141a3a', '#4a3a7a', 6)
        _star_dots(d, w, h // 2, 22, 14, WHITE)
        d.ellipse([w - 13, 3, w - 6, 10], fill='#fff4c4')
        d.ellipse([w - 11, 2, w - 4, 9], fill='#1a2044')  # 月牙
        rng, x = random.Random(5), 0
        while x < w:
            bw, bh = rng.randint(5, 9), rng.randint(h // 3, h * 3 // 4)
            d.rectangle([x, h - bh, x + bw - 1, h - 1], fill='#0d0f22')
            for wy in range(h - bh + 2, h - 2, 3):
                for wx in range(x + 1, x + bw - 1, 2):
                    if rng.random() < 0.45:
                        d.point((wx, wy), fill=GOLD)
            x += bw + 1
    else:
        hz = h * 3 // 5
        g(d, (0, 0, w - 1, hz - 1), '#081228', '#1d3b5a', 6)
        _star_dots(d, w, hz // 2, 33, 18, WHITE)
        for x in range(w):  # 两条极光带
            y1 = h // 6 + round(3 * math.sin(x / 5))
            d.line([x, y1, x, y1 + 5], fill='#39d98a')
            d.point((x, y1), fill='#b6ffd6')
            y2 = h // 6 + 8 + round(2 * math.sin(x / 4 + 1.5))
            d.line([x, y2, x, y2 + 3], fill=TEAL if x % 3 else PURPLE)
        d.polygon([(0, hz), (w // 4, hz - 12), (w // 2, hz), (w * 3 // 4, hz - 16), (w - 1, hz)], fill='#16243f')
        d.polygon([(w // 4 - 3, hz - 9), (w // 4, hz - 12), (w // 4 + 3, hz - 9)], fill=WHITE)
        d.polygon([(w * 3 // 4 - 4, hz - 12), (w * 3 // 4, hz - 16), (w * 3 // 4 + 4, hz - 12)], fill=WHITE)
        g(d, (0, hz, w - 1, h - 1), '#1d3b5a', '#081228', 4)
        for x in range(0, w, 2):  # 湖面倒影
            y1 = hz + 4 + round(math.sin(x / 5))
            d.point((x, y1), fill='#39d98a')
            d.point((x + 1, y1 + 3), fill=TEAL)
    return img


# 画框：(层颜色从外到内)。细墨框 → 木框 → 金框 → 双层金框
FRAMES = ((INK,), (INK, WOOD_LINE, WOOD_LINE), (INK, GOLD, GOLD, DARK_ORANGE), (INK, DARK_ORANGE, GOLD, GOLD, ORANGE))


def _classmate_work(d: ImageDraw.ImageDraw, i: int, img: Image.Image | None = None) -> None:
    x, y, w, h = WORKS[i]
    for k, c in enumerate(FRAMES[i]):
        d.rectangle([x + k, y + k, x + w - 1 - k, y + h - 1 - k], fill=c)
    b = len(FRAMES[i])
    if img is not None:
        img.paste(_art(i, w - 2 * b, h - 2 * b), (x + b, y + b))
    if i == 3:  # 名牌
        d.rectangle([x + w // 2 - 8, y + h + 1, x + w // 2 + 7, y + h + 3], fill=GOLD)


def _own_work(d: ImageDraw.ImageDraw, x0: int, y0: int, grey: bool) -> None:
    """和 s23_25 地上那张同一幅（29×26）；grey 只换颜色不换形状。"""
    dk = (lambda c: FADED) if grey else (lambda c: c)
    x1, y1 = x0 + 28, y0 + 25
    d.rectangle([x0, y0, x1, y1], fill=dk(INK))
    d.rectangle([x0 + 2, y0 + 2, x1 - 2, y1 - 2], fill=FADED_LIGHT if grey else "#fffaf0")
    d.rectangle([x0 + 4, y0 + 4, x0 + 6, y0 + 6], fill=dk(ORANGE))
    d.rectangle([x0 + 10, y0 + 13, x0 + 20, y1 - 4], fill=dk(DARK_ORANGE))
    d.rectangle([x0 + 9, y0 + 10, x0 + 21, y0 + 12], fill=dk(CLOTH))
    d.rectangle([x0 + 14, y0 + 17, x0 + 16, y1 - 4], fill=dk(INK))
    d.line([x0 + 3, y1 - 3, x1 - 3, y1 - 3], fill=dk(GREEN))


def _cloth(d: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, k: float) -> None:
    top = round(lerp(y - 3, y + h + 4, k))
    if top < y + h + 4:
        d.rectangle([x - 2, top, x + w + 1, y + h + 3], fill=CLOTH)


def _hero_class(t: float) -> tuple[sp.Sprite, float]:
    if t < T28:
        lt = t - T27
        if lt < 0.68:
            frames = sp.sequence("walk-left")
            return frames[int(lt / 0.18) % len(frames)][0], lerp(520, HERO_X27, progress(lt, 0.08, 0.68))
        return (PROUD if lt >= 3.40 else sp.view("view-left-quarter")), HERO_X27
    if t < T29:
        lt = t - T28
        if lt >= 4.08:
            return DROOP, HERO_X27
        return (PROUD if lt < 1.20 else sp.view("view-left") if lt < 2.80 else sp.view("view-left-quarter")), HERO_X27
    lt = t - T29
    if lt < 2.80:
        return DROOP, HERO_X27
    return (_head_shift("view-back", 1) if 3.40 <= lt < 3.80 else LOOK_UP), HERO_X27


def _frame_class(t: float) -> Image.Image:
    img = _class_static().copy()
    d = ImageDraw.Draw(img)
    sway = 1 if T28 + 0.76 <= t < T28 + 1.08 and int((t - T28) * 12) % 2 else 0  # 「同学们」：布轻轻晃
    for i, (x, y, w, h) in enumerate(WORKS):
        _classmate_work(d, i, img)
        _cloth(d, x + (sway if i % 2 else -sway), y, w, h, progress(t, CLOTH_T[i], CLOTH_T[i] + 0.2, "in"))
    if t >= CLOTH_T[3] + 0.2:  # 最后一幅带闪光，两颗交替亮
        x, y, w, h = WORKS[3]
        on = int((t - CLOTH_T[3]) / 0.15) % 2
        _spark(d, *(((x - 4, y + 4), (x + w + 3, y + h - 6))[on]))
    if 2.80 <= t - T29 < 3.20:  # 标杆冲顶：同学作品一起闪一下
        for x, y, w, h in WORKS:
            _spark(d, x + w - 2, y - 4)
    grey = progress(t, T28 + 4.08, T28 + 4.24) * (1 - progress(t, T29 + 0.60, T29 + 0.76))
    _own_work(d, OWN_X, OWN_Y, grey >= 0.5)
    _cloth(d, OWN_X, OWN_Y, 29, 26, progress(t, T27 + 0.96, T27 + 1.20, "in"))
    spr, x = _hero_class(t)
    draw_hero(img, spr, x, FEET_Y)
    if T27 + 3.40 <= t < T28 + 1.20:  # 不错：头顶 2 颗闪光
        for dx, dy in ((-10, 172), (10, 168)):
            d.rectangle([HERO_X27 + dx, dy - 2, HERO_X27 + dx, dy + 2], fill=GOLD)
            d.rectangle([HERO_X27 + dx - 2, dy, HERO_X27 + dx + 2, dy], fill=GOLD)
    lt = t - T29
    if lt >= 1.92:
        _draw_bar(d, lerp(120 + 2 * progress(lt, 2.36, 2.50, "in"), 30, progress(lt, 2.50, 2.80, "out")), 40, 440)
    draw_viewfinder_track(img, t, VF28, t_end=T29)
    return shoot(img, CAM27 if t < T28 else CAM28 if t < T29 else CAM29, t)


# ---------------------------------------------------------------- 模块接口
def frame(t: float) -> Image.Image:
    return _frame26(t) if t < T27 - 1e-6 else _frame_class(t)


def _hit(word_t: float) -> float:
    return round(word_t - 1 / FPS, 3)


CUES: list[audio.Cue] = [
    audio.Cue(_hit(98.42), "sfx_flip", -18), audio.Cue(_hit(99.50), "sfx_halo", -14),
    audio.Cue(T26 + T_RAISE[0], "sfx_bar_rise", -18, dur=0.30), audio.Cue(_hit(101.94), "sfx_measure", -12), audio.Cue(_hit(104.50), "sfx_cloth", -18),
    audio.Cue(_hit(106.94), "sfx_sparkle", -18), audio.Cue(_hit(108.40), "sfx_shutter", -12),
    *[audio.Cue(c, s, -18) for c in (109.21, 109.57, 109.85, 110.17) for s in ("sfx_cloth", "sfx_sparkle")],
    audio.Cue(_hit(110.84), "sfx_shutter", -14), audio.Cue(_hit(112.12), "sfx_deflate", -12),
    audio.Cue(_hit(113.80), "sfx_sparkle", -18), audio.Cue(115.70, "sfx_bar_rise", -18, dur=0.30),
    audio.Cue(_hit(116.00), "sfx_ceiling_hit", -9),
]
