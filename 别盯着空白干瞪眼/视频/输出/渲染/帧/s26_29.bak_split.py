"""镜头 26–29（96.70–117.32）：标杆低/高分屏 → 上台演示 → 看完同学再看自己 → 标杆被抬高了。

骨架版：时间点、构图、镜头先跑通。TODO：96.70 推屏接头、正式表情素材（hero_proud/droop/look_up）、
布晃动、同学作品闪一下。
"""

from __future__ import annotations

import importlib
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

# ---------------------------------------------------------------- 镜头 26：分屏（半屏坐标，宽 240）
HALF, BEAM_Y = 240, 22
BLOCK_W, BLOCK_H, TOWER_X, HERO_X26 = 28, 32, 70, 160
TOWER_TOP = FLOOR_Y - 2 * BLOCK_H  # 150
BAR_LOW, BAR_HIGH = TOWER_TOP - 5, 76  # 低标杆深红下沿正好贴塔顶


@lru_cache(maxsize=1)
def _prev() -> ModuleType:
    """唯一一处跨模块引用：96.70 接头逐像素一致 + best_work 用同一幅素材（用户 2026-12-15 同意）。"""
    return importlib.import_module("shots.s23_25")


@lru_cache(maxsize=1)
def _prev_last() -> Image.Image:
    p = _prev()
    return p.frame(p.SPAN[1] - 1 / FPS)


RULER_X, BAR_X0 = 4, 16
BW_X = (HALF - 95) // 2  # best_work 在右半屏居中，外框 y 25–75，标杆 76 正好在它下面


@lru_cache(maxsize=None)
def _half_room(side: int, bar_y: int, flash: bool) -> Image.Image:
    img = Image.new("RGB", (HALF, H), WARM_WALL)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, HALF, BEAM_Y - 9], fill="#e9dcc0")
    d.rectangle([0, BEAM_Y - 8, HALF, BEAM_Y - 1], fill=CLOTH)
    d.rectangle([0, BEAM_Y, HALF, BEAM_Y + 1], fill=INK)
    d.rectangle([0, FLOOR_Y, HALF, H], fill=WOOD)
    d.line([0, FLOOR_Y, HALF, FLOOR_Y], fill=WOOD_LINE)
    d.rectangle([RULER_X, BEAM_Y + 2, RULER_X + 7, FLOOR_Y - 1], fill=FRAME_BG)  # 身高尺
    d.rectangle([RULER_X - 1, BEAM_Y + 2, RULER_X - 1, FLOOR_Y - 1], fill=INK)
    d.rectangle([RULER_X + 8, BEAM_Y + 2, RULER_X + 8, FLOOR_Y - 1], fill=INK)
    for y in range(FLOOR_Y - 4, BEAM_Y + 2, -8):
        lit = y >= bar_y
        d.rectangle([RULER_X, y, RULER_X + (4 if (FLOOR_Y - y) % 32 else 7), y], fill=RED if lit and y <= 146 else INK)
    if side == 1:
        img.paste(_prev()._best_work(), (BW_X, 25), _prev()._best_work())
        for x in range(BAR_X0, HALF - 8, 8):  # 旧标杆虚线，留作对比
            d.rectangle([x, 146, x + 3, 146], fill="#8f8a7e")
    _draw_bar(d, bar_y, BAR_X0, HALF - 8, flash)
    return img


def _draw_bar(d: ImageDraw.ImageDraw, y: float, x0: int, x1: int, flash: bool = False) -> None:
    y = round(y)
    for i, x in enumerate(range(x0, x1, 10)):
        d.rectangle([x, y, x + 9, y + 3], fill=RED if i % 2 == 0 else (GOLD if flash else WHITE))
    d.rectangle([x0, y + 4, x1 - 1, y + 4], fill="#b8322a")


def _draw_blocks(d: ImageDraw.ImageDraw, lt: float, t0: float, t1: float) -> None:
    mid = (t0 + t1) / 2
    for i, (a, b) in enumerate(((t0, mid), (mid, t1))):
        if lt < a:
            continue
        rest = FLOOR_Y - BLOCK_H * (i + 1)
        y = round(lerp(rest - 16, rest, progress(lt, a, b, "out")))
        d.rectangle([TOWER_X, y, TOWER_X + BLOCK_W - 1, y + BLOCK_H - 1], fill=INK)
        d.rectangle([TOWER_X + 2, y + 2, TOWER_X + BLOCK_W - 3, y + BLOCK_H - 3], fill=GOLD)


def _hero26(side: int, lt: float) -> sp.Sprite:
    if side == 0:
        return sp.action("idle", lt) if lt < 1.84 else PROUD
    if lt < 5.24:
        return sp.action("idle", lt)
    return _head_shift("view-front", -1) if lt < 6.0 else sp.action("think", lt - 6.0)


def _frame26(t: float) -> Image.Image:
    lt, out = t - T26, Image.new("RGB", (W, H), INK)
    swap = progress(lt, 3.28, 3.48)
    for side in (0, 1):
        dip = 2 * progress(lt, 0.76, 0.86, "in") * (1 - progress(lt, 0.86, 1.0))
        img = _half_room(side, BAR_LOW + round(dip) if side == 0 else BAR_HIGH, side == 1 and 4.04 <= lt < 4.14).copy()
        d = ImageDraw.Draw(img)
        _draw_blocks(d, lt, *((1.20, 1.72) if side == 0 else (4.40, 4.96)))
        draw_hero(img, _hero26(side, lt), HERO_X26, FEET_Y)
        if side == 0 and lt >= 2.64:  # 光环 + 纸屑
            y = round(lerp(184, 170, progress(lt, 2.64, 2.80, "out")))
            d.ellipse([HERO_X26 - 8, y, HERO_X26 + 8, y + 3], outline=GOLD)
            for j, dx in enumerate((-14, 4, 16)):
                cy = round(lerp(166, 206, progress(lt, 2.80 + j * 0.05, 3.6 + j * 0.05)))
                d.rectangle([HERO_X26 + dx, cy, HERO_X26 + dx + 1, cy + 1], fill=(PINK, TEAL, ORANGE)[j])
        if side == 1 and lt >= 5.04:  # gap_bracket：塔顶 → 标杆下沿
            gx, top = TOWER_X + BLOCK_W + 5, round(lerp(TOWER_TOP, BAR_HIGH + 5, progress(lt, 5.04, 5.24, "out")))
            d.rectangle([gx, top, gx + 1, TOWER_TOP], fill=RED)
            d.rectangle([gx - 2, TOWER_TOP, gx + 3, TOWER_TOP], fill=RED)
            d.rectangle([gx - 2, top, gx + 3, top], fill=RED)
        dim = 0.5 * (swap if side == 0 else 1 - swap)
        if dim > 0:
            img = Image.blend(img, Image.new("RGB", img.size, INK), dim)
        out.paste(img, (side * HALF, 0))
    ImageDraw.Draw(out).rectangle([HALF - 1, 0, HALF, round(H * progress(lt, 0.08, 0.28, "out"))], fill=INK)
    res = out.resize((OUT_W, OUT_H), Image.NEAREST)
    k = progress(lt, 0.08, 0.28, "out")  # 接头：先停在 s23_25 最后一帧，再从左往右擦出分屏
    if k < 1:
        prev = _prev_last().convert("RGB").resize((OUT_W, OUT_H), Image.NEAREST)
        cut = round(OUT_W * k)
        if cut > 0:
            prev.paste(res.crop((0, 0, cut, OUT_H)), (0, 0))
        return prev
    return res


# ---------------------------------------------------------------- 镜头 27–29：教室讲台（世界 480×270）
EASEL_XS = (40, 110, 180, 250)
# 同学作品一幅比一幅大（x, y, w, h），底边都在 y=155
WORKS = tuple((x, 156 - h, w, h) for x, (w, h) in zip(EASEL_XS, ((36, 30), (40, 33), (46, 37), (54, 42))))
OWN_X, OWN_Y, HERO_X27 = 352, 128, 410
CLOTH_T = tuple(T28 + k for k in (1.20, 1.56, 1.84, 2.16))
WORK_COLS = ((BLUE, GREEN), (PINK, TEAL, GREEN), (PURPLE, ORANGE, TEAL), (BLUE, PINK, ORANGE, GREEN))
VF28 = (VFStop(snap(108.40), (40, 126, 75, 155)), VFStop(snap(110.84), (OWN_X, OWN_Y, OWN_X + 28, OWN_Y + 25)))
CAM27 = camera(Key(T27, 240, 135, 1.0))
CAM28 = camera(Key(T28 + 0.12, 240, 135, 1.0), Key(T28 + 0.36, 160, 140, 1.3, "out"),
               Key(T28 + 2.56, 160, 140, 1.3), Key(T28 + 2.80, 370, 150, 1.3, "out"))
CAM29 = camera(Key(T29 + 1.40, OWN_X + 14, OWN_Y - 7, 1.8), Key(T29 + 1.92, 380, 150, 1.4),
               Key(T29 + 2.50, 380, 150, 1.4), Key(T29 + 2.80, 240, 135, 1.0, "out"))


@lru_cache(maxsize=1)
def _class_static() -> Image.Image:
    img = Image.new("RGB", (W, H), WARM_WALL)
    d = ImageDraw.Draw(img)
    d.rectangle([60, 30, 420, 110], fill=WOOD_LINE)
    d.rectangle([63, 33, 417, 107], fill="#2f4a3a")  # blackboard
    d.rectangle([0, FLOOR_Y, W, H], fill=WOOD)
    d.line([0, FLOOR_Y, W, FLOOR_Y], fill=WOOD_LINE)
    for x, w, y, h in [(x, w, y, h) for x, y, w, h in WORKS] + [(OWN_X, 29, OWN_Y, 26)]:
        d.line([x + 4, y + h, x, FLOOR_Y + 6], fill=DARK_ORANGE, width=2)
        d.line([x + w - 5, y + h, x + w - 1, FLOOR_Y + 6], fill=DARK_ORANGE, width=2)
    return img


def _spark(d: ImageDraw.ImageDraw, x: int, y: int) -> None:
    d.rectangle([x, y - 2, x, y + 2], fill=GOLD)
    d.rectangle([x - 2, y, x + 2, y], fill=GOLD)


def _classmate_work(d: ImageDraw.ImageDraw, i: int) -> None:
    """一幅比一幅惊艳：更大、颜色更多（2→4 色）、后两幅金框、最后一幅双层框；但都不如 best_work。"""
    x, y, w, h = WORKS[i]
    m = 1 if i == 3 else 0
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=GOLD if i >= 2 else INK)
    if m:
        d.rectangle([x + 1, y + 1, x + w - 2, y + h - 2], fill=ORANGE)
    d.rectangle([x + 2 + m, y + 2 + m, x + w - 3 - m, y + h - 3 - m], fill=FRAME_BG)
    ix0, iy0, ix1, iy1 = x + 3 + m, y + 3 + m, x + w - 4 - m, y + h - 4 - m
    cols = WORK_COLS[i]
    for k, c in enumerate(cols):
        a = iy0 + (iy1 - iy0 + 1) * k // len(cols)
        b = iy0 + (iy1 - iy0 + 1) * (k + 1) // len(cols) - 1
        d.rectangle([ix0, a, ix1, b], fill=c)
    if i >= 2:  # 太阳
        d.rectangle([ix1 - 8, iy0 + 2, ix1 - 4, iy0 + 6], fill=GOLD if i == 3 else WHITE)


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
        _classmate_work(d, i)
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
    audio.Cue(_hit(101.94), "sfx_measure", -12), audio.Cue(_hit(104.50), "sfx_cloth", -18),
    audio.Cue(_hit(106.94), "sfx_sparkle", -18), audio.Cue(_hit(108.40), "sfx_shutter", -12),
    *[audio.Cue(c, s, -18) for c in (109.21, 109.57, 109.85, 110.17) for s in ("sfx_cloth", "sfx_sparkle")],
    audio.Cue(_hit(110.84), "sfx_shutter", -14), audio.Cue(_hit(112.12), "sfx_deflate", -12),
    audio.Cue(_hit(113.80), "sfx_sparkle", -18), audio.Cue(115.70, "sfx_bar_rise", -18, dur=0.30),
    audio.Cue(_hit(116.00), "sfx_ceiling_hit", -9),
]
