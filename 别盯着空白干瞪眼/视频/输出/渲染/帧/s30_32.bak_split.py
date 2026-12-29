"""镜头 30–32（117.32–132.94）：暖色空白画布前别硬憋 → 挑三张最好的参考、写下好与不好 → 一笔落下（全片结尾）。

第一版：时间点、构图、镜头先跑通。
TODO 正式素材：hero_hold_brush / hero_strain / hero_write_note（现在用现有视角 + 道具线代替）。

出口（132.94，全片最后一帧）：暖色全景 1.10 倍；画布上一道橙红笔触，左上钉着三张参考，
每张下面一张绿色 ✓ 和一张红色 ✗ 便签；人物背面站在画布前，举着画笔。
"""

from __future__ import annotations

import math
from functools import lru_cache

from PIL import Image, ImageDraw

import sprites as sp
from audio import Cue
from core import (
    BLUE, COLD_FLOOR, COLD_LINE, COLD_WALL, DARK_ORANGE, FEET_Y, FLOOR_Y, FPS, GOLD, GREEN, GREY_MID, H, INK,
    ORANGE, OUT_H, OUT_W, PINK, PURPLE, RED, SKY, W, WARM_WALL, WHITE, WOOD, WOOD_LINE, Key, VFStop, camera,
    draw_digits, draw_hero, draw_viewfinder_track, lerp, progress, shoot,
)

SPAN = (117.32, 132.94)
T30, T31, T32 = 117.32, 122.52, 128.60
ONE = 1 / FPS
SCALE = OUT_W // W


def snap(t: float) -> float:
    return round(t * FPS) / FPS


# 旁白字起点（transcripts/逐字时间.json）
KA, BU, YING, LE, ZHI, YI, JIAN = 118.36, 119.08, 120.00, 120.56, 120.80, 121.12, 121.24
TIAO, LIGHT_T = 122.60, (122.84, 123.12, 123.28)  # 挑；三 这 领：外框依次亮
PIN_T = (124.00, 124.12, 124.24)  # 好 的 作：依次钉住
KAN, SHI, XIE, HAO, XING = 125.16, 125.40, 126.04, 126.76, 127.44
PA, KE2, KONG2, DENG, YAN = 129.80, 130.36, 131.80, 132.36, 132.40

# ---------------------------------------------------------------- 布景（暖色房间，世界 720×270）
WORLD_W = 720
CANVAS = (78, 14, 402, 200)  # 和镜头 11–13 同一块画布
LEGS_X = (150, 330)
CANVAS_SHADOW = "#e6dcc6"
GALLERY_X, GALLERY_WALL = 440, "#f1e2c2"
REF_W, REF_H = 40, 30
WALL_REFS = ((500, 62), (570, 54), (640, 62))
PIN_REFS = ((124, 24), (170, 24), (216, 24))
NOTE_W, NOTE_H = 16, 10
NOTE_Y = PIN_REFS[0][1] + REF_H + 4
HERO_X, HERO_GALLERY_X = 150, 450
WALK_IN, WALK_BACK = (TIAO, 123.30), (123.88, 124.82)
HANDLE = "#8a5a2b"
STROKE_X0, STROKE_X1, STROKE_Y = 236, 340, 160
STROKE_COL, STROKE_EDGE, STROKE_HI = "#e8572e", "#b8322a", "#ff8a5c"
BRUSH_DX = 24  # 镜头 32 举笔后笔尖相对人物的水平偏移
HERO_X32 = STROKE_X0 - BRUSH_DX

CAM30 = camera(Key(T30, 240, 128, 1.0))
CAM31 = camera(Key(TIAO, 240, 128, 1.0), Key(TIAO + 0.60, 480, 128, 1.0),
               Key(WALK_BACK[0], 480, 128, 1.0), Key(PIN_T[2], 240, 128, 1.0))
CAM32 = camera(Key(T32 + 0.08, 240, 128, 1.0), Key(T32 + 1.76, 240, 128, 1.10))
VF31 = (VFStop(snap(KAN), (PIN_REFS[0][0], PIN_REFS[0][1], PIN_REFS[0][0] + REF_W - 1, PIN_REFS[0][1] + REF_H - 1)),)


@lru_cache(maxsize=None)
def ref_art(i: int) -> Image.Image:
    """三张参考：雪山 / 海边日落 / 花，金框。和画廊墙上挂的是同一张，飞过来外观不变。"""
    img = Image.new("RGB", (REF_W, REF_H), GOLD)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, REF_W - 1, REF_H - 1], outline=DARK_ORANGE)
    x0, y0, x1, y1 = 3, 3, REF_W - 4, REF_H - 4
    cx = (x0 + x1) // 2
    if i == 0:
        d.rectangle([x0, y0, x1, y1], fill=SKY)
        d.rectangle([x0, y1 - 6, x1, y1], fill=GREEN)
        d.polygon([(x0 + 2, y1 - 6), (x0 + 14, y0 + 5), (x0 + 26, y1 - 6)], fill="#2a4fa8")
        d.polygon([(x0 + 10, y0 + 9), (x0 + 14, y0 + 5), (x0 + 18, y0 + 9)], fill=WHITE)
        d.rectangle([x1 - 6, y0 + 2, x1 - 3, y0 + 5], fill=GOLD)
    elif i == 1:
        hz = y0 + (y1 - y0) * 3 // 5
        d.rectangle([x0, y0, x1, hz], fill="#ffb36b")
        d.rectangle([x0, y0, x1, y0 + 4], fill="#7a5cc9")
        d.ellipse([cx - 5, hz - 5, cx + 5, hz + 5], fill=GOLD)
        d.rectangle([x0, hz + 1, x1, y1], fill=BLUE)
        for k, yy in enumerate(range(hz + 3, y1, 3)):
            hw = max(1, 4 - k)
            d.line([cx - hw, yy, cx + hw, yy], fill=GOLD)
    else:
        d.rectangle([x0, y0, x1, y1], fill="#e2f4ff")
        d.rectangle([x0, y1 - 7, x1, y1], fill=GREEN)
        for j, (fx, fy) in enumerate(((x0 + 7, y0 + 10), (x0 + 17, y0 + 7), (x0 + 27, y0 + 11))):
            d.line([fx, fy, fx, y1 - 1], fill="#2a8f53")
            d.ellipse([fx - 3, fy - 3, fx + 3, fy + 3], fill=(PINK, PURPLE, ORANGE)[j])
            d.point((fx, fy), fill=GOLD)
    return img


@lru_cache(maxsize=2)
def note_img(ok: bool) -> Image.Image:
    img = Image.new("RGB", (NOTE_W, NOTE_H), GREEN if ok else RED)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, NOTE_W - 1, NOTE_H - 1], outline=INK)
    if ok:
        d.line([(5, 5), (7, 7), (11, 2)], fill=WHITE)
    else:
        d.line([(5, 2), (10, 7)], fill=WHITE)
        d.line([(10, 2), (5, 7)], fill=WHITE)
    return img


@lru_cache(maxsize=1)
def warm_room() -> Image.Image:
    img = Image.new("RGB", (WORLD_W, H), WARM_WALL)
    d = ImageDraw.Draw(img)
    d.rectangle([GALLERY_X, 0, WORLD_W, FLOOR_Y], fill=GALLERY_WALL)  # 画廊墙
    d.rectangle([GALLERY_X, 0, GALLERY_X + 1, FLOOR_Y], fill=WOOD_LINE)
    d.rectangle([GALLERY_X, 36, WORLD_W, 37], fill=WOOD_LINE)  # 挂画线
    d.rectangle([0, FLOOR_Y, WORLD_W, H], fill=WOOD)
    d.line([0, FLOOR_Y, WORLD_W, FLOOR_Y], fill=WOOD_LINE)
    x0, y0, x1, y1 = CANVAS
    d.rectangle([x0 + 4, y0 + 4, x1 + 4, y1 + 4], fill=CANVAS_SHADOW)
    for lx in LEGS_X:
        d.rectangle([lx, y1 + 3, lx + 2, 220], fill=INK)
    d.rectangle([x0 - 2, y0 - 2, x1 + 2, y1 + 2], fill=INK)
    d.rectangle(CANVAS, fill=WHITE)
    return img


# ---------------------------------------------------------------- 道具层
def ref_pos(i: int, t: float) -> tuple[float, float, bool]:
    """第 i 张参考当前左上角，是否已钉在画布上。"""
    t1 = PIN_T[i]
    t0 = t1 - 0.24
    (wx, wy), (px, py) = WALL_REFS[i], PIN_REFS[i]
    if t < t0:
        return wx, wy, False
    k = progress(t, t0, t1, "out")
    return lerp(wx, px, k), lerp(wy, py, k) - 24 * math.sin(math.pi * k), t >= t1


def draw_refs(img: Image.Image, t: float) -> None:
    d = ImageDraw.Draw(img)
    for i in range(3):
        x, y, pinned = ref_pos(i, t)
        x, y = round(x), round(y)
        if LIGHT_T[i] - ONE <= t < PIN_T[i] - 0.24:  # 外框亮起
            d.rectangle([x - 3, y - 3, x + REF_W + 2, y + REF_H + 2], outline=ORANGE)
            d.rectangle([x - 2, y - 2, x + REF_W + 1, y + REF_H + 1], outline=GOLD)
        img.paste(ref_art(i), (x, y))
        if pinned:
            d.rectangle([x + REF_W // 2 - 1, y - 2, x + REF_W // 2, y - 1], fill=RED)


def draw_clocks(d: ImageDraw.ImageDraw, t: float) -> None:
    """「十分钟」：三个小钟同时转满一圈。"""
    if not SHI - 0.12 <= t < XIE:
        return
    a = 2 * math.pi * progress(t, SHI, SHI + 0.24)
    for px, py in PIN_REFS:
        cx, cy = px + REF_W - 2, py - 1
        d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=WHITE, outline=INK)
        d.line([cx, cy, cx + round(3 * math.sin(a)), cy - round(3 * math.cos(a))], fill=RED)


def draw_notes(img: Image.Image, t: float) -> None:
    """便签从人物手里的本子飞出，间隔 2 帧依次贴到参考下面。"""
    hx, hy = HERO_X + 14, FEET_Y - 30
    for j, (word_t, ok) in enumerate(((HAO, True), (XING, False))):
        for i, (px, _) in enumerate(PIN_REFS):
            t1 = snap(word_t) + 2 * i * ONE
            t0 = t1 - 0.12
            if t < t0:
                continue
            k = progress(t, t0, t1, "out")
            x = lerp(hx, px + 3 + j * (NOTE_W + 2), k)
            y = lerp(hy, NOTE_Y, k) - 14 * math.sin(math.pi * k)
            img.paste(note_img(ok), (round(x), round(y)))


def stroke_tip(t: float) -> float:
    return lerp(STROKE_X0, STROKE_X1, progress(t, KONG2, DENG, "inout"))


def stroke_y(x: int) -> int:
    return STROKE_Y + round(2 * math.sin((x - STROKE_X0) / 9))


def draw_stroke(d: ImageDraw.ImageDraw, t: float) -> None:
    """笔触只出现在笔尖已经走过的地方。"""
    if t < KONG2:
        return
    for x in range(STROKE_X0, round(stroke_tip(t)) + 1):
        y = stroke_y(x)
        d.rectangle([x, y - 3, x, y + 3], fill=STROKE_EDGE)
        d.rectangle([x, y - 2, x, y + 2], fill=STROKE_COL)
        d.point((x, y - 1), fill=STROKE_HI)


def draw_brush(d: ImageDraw.ImageDraw, hand: tuple[float, float], tip: tuple[float, float]) -> None:
    """画笔（临时道具）：笔杆 + 橙红笔头。"""
    d.line([round(hand[0]), round(hand[1]), round(tip[0]), round(tip[1])], fill=HANDLE, width=2)
    d.rectangle([round(tip[0]) - 1, round(tip[1]) - 1, round(tip[0]) + 2, round(tip[1]) + 2], fill=STROKE_COL)


# ---------------------------------------------------------------- 人物
def one_finger(k: float) -> sp.Sprite:
    """举起食指（同镜头 11 的占位做法）。TODO 正式素材 hero_one_finger。"""
    spr = sp.action("point", 8 / FPS * k + (1 if k >= 1 else 0) * 2 / FPS, loop=False)
    if max(x for x, _, _ in spr.cells) <= 29:
        return spr
    cells = tuple(((29 + (y - 20), 20 - (x - 27)) if x >= 27 and 20 <= y <= 22 else (x, y)) + (c,)
                  for x, y, c in spr.cells)
    return sp.Sprite(cells, spr.ground, spr.anchor)


def cycle(seq: str, t: float, t0: float, step: float = 0.12) -> sp.Sprite:
    frames = sp.sequence(seq)
    return frames[int(max(0.0, t - t0) / step) % len(frames)][0]


def hero30(t: float) -> tuple[sp.Sprite, float, bool]:
    """(精灵, x, 是否拿着画笔)。"""
    jitter = 1 if int(t * FPS) % 2 else -1
    if t < KA:
        return sp.view("view-right"), HERO_X, True
    if t < BU:  # 「卡在第一步」：原地迈步，脚底不动，左右颤 1 像素
        return cycle("walk-right", t, KA), HERO_X + jitter, True
    if t < YING:
        return sp.view("view-right"), HERO_X, True
    if t < LE:  # 「硬憋」：颤动  TODO hero_strain
        return sp.view("view-right"), HERO_X + jitter, True
    if t < ZHI:
        return sp.view("view-right"), HERO_X, True
    if t < YI:  # 「只做」：转成正面
        return sp.view("view-front"), HERO_X, False
    return one_finger(progress(t, YI, YI + 0.48, "out")), HERO_X, False


def hero31(t: float) -> tuple[sp.Sprite, float]:
    if t < WALK_IN[0]:
        return sp.view("view-right"), HERO_X
    if t < WALK_IN[1]:
        return cycle("walk-right", t, WALK_IN[0]), lerp(HERO_X, HERO_GALLERY_X, progress(t, *WALK_IN))
    if t < WALK_BACK[0]:
        return sp.view("view-rear-quarter"), HERO_GALLERY_X
    if t < WALK_BACK[1]:
        return cycle("walk-left", t, WALK_BACK[0]), lerp(HERO_GALLERY_X, HERO_X, progress(t, *WALK_BACK))
    return sp.view("view-right"), HERO_X


def hero32(t: float) -> tuple[sp.Sprite, float, tuple[float, float]]:
    """背面站在画布前：举笔 → 跟着笔尖横扫一笔。返回 (精灵, x, 笔尖)。"""
    if t < KONG2:
        x = HERO_X32
        k = progress(t, PA - 0.24, PA, "out")
        tip = (lerp(x + 16, x + BRUSH_DX, k), lerp(FEET_Y - 34, STROKE_Y, k))
        return sp.view("view-back"), x, tip
    tx = stroke_tip(t)
    return sp.view("view-back"), tx - BRUSH_DX, (tx, stroke_y(round(tx)))


def draw_fx30(img: Image.Image, t: float) -> None:
    """尘土、汗滴、呼气、"1"徽章。"""
    d = ImageDraw.Draw(img)
    x, fy = HERO_X, FEET_Y
    if BU - ONE <= t < BU + 0.20:  # 「步」：脚底一团小尘土
        k = progress(t, BU - ONE, BU + 0.14, "out")
        r = round(lerp(1, 4, k))
        for dx in (-10, 10):
            d.ellipse([x + dx - r, fy - 2 - r, x + dx + r, fy - 2 + r // 2], fill=GREY_MID)
    if YING <= t < LE + 0.25:  # 汗滴，「了」弹飞
        k = progress(t, LE, LE + 0.25, "out")
        sx, sy = lerp(x + 8, x + 30, k), lerp(fy - 52, fy - 64, k) - 8 * math.sin(math.pi * k)
        d.rectangle([round(sx), round(sy), round(sx) + 1, round(sy) + 2], fill=SKY)
        d.point((round(sx), round(sy) + 2), fill=BLUE)
    if LE - ONE <= t < LE + 0.30:  # 呼一口气
        k = progress(t, LE - ONE, LE + 0.16, "out")
        r = round(lerp(2, 5, k))
        cx = round(x + 22 + 6 * k)
        d.ellipse([cx - r, fy - 40 - r, cx + r, fy - 40 + r], fill=WHITE, outline=GREY_MID)
    if t >= JIAN - ONE:  # 「件」："1"徽章弹出
        k = progress(t, JIAN - ONE, JIAN + 0.12, "out")
        r = round(7 * k + 2 * math.sin(math.pi * k))
        cx, cy = x + 18, fy - 76
        if r > 0:
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GOLD, outline=INK)
        if k >= 0.8:
            draw_digits(img, "1", cx - 1, cy - 2, INK)


# ---------------------------------------------------------------- 世界
def world(t: float) -> Image.Image:
    img = warm_room().copy()
    d = ImageDraw.Draw(img)
    draw_refs(img, t)
    draw_notes(img, t)
    draw_clocks(d, t)
    draw_stroke(d, t)
    if t < T31:
        spr, x, brush = hero30(t)
        draw_hero(img, spr, x, FEET_Y)
        if brush:
            draw_brush(d, (x + 10, FEET_Y - 22), (x + 16, FEET_Y - 36))
        draw_fx30(img, t)
    elif t < T32:
        spr, x = hero31(t)
        draw_hero(img, spr, x, FEET_Y)
        if XIE - 0.20 <= t < XING + 0.30:  # 「写下」：手里的本子 + 笔尖来回  TODO hero_write_note
            nx, ny = HERO_X + 12, FEET_Y - 32
            d.rectangle([nx, ny, nx + 7, ny + 5], fill=WHITE, outline=INK)
            d.point((nx + 2 + int(t * 12) % 4, ny + 2 + int(t * 6) % 2), fill=INK)
        draw_viewfinder_track(img, t, VF31, t_end=SHI + 0.30)
    else:
        spr, x, tip = hero32(t)
        draw_hero(img, spr, x, FEET_Y)
        draw_brush(d, (x + 12, FEET_Y - 26), tip)
    return img


# ---------------------------------------------------------------- 镜头 32 左半边：冷灰的过去
PAST_W = W // 2
PAST_CANVAS = (40, 26, 200, 150)
PAST_FLOOR = 190
OFF0 = snap(DENG)  # 「瞪」：上下压成横线
OFF_LINE = OFF0 + 2 * ONE
OFF_DONE = OFF_LINE + 3 * ONE  # 压成白点
PAST_DOT = (119, 134, 120, 135)


def past_panel(t: float) -> Image.Image:
    img = Image.new("RGB", (PAST_W, H), COLD_WALL)
    d = ImageDraw.Draw(img)
    if t >= OFF0:  # 关机：和镜头 10 同一种
        img.paste(INK, (0, 0, PAST_W, H))
        ky = progress(t, OFF0, OFF_LINE, "in")
        kx = progress(t, OFF_LINE, OFF_DONE, "in")
        x0, y0, x1, y1 = 0, 0, PAST_W - 1, H - 1
        d.rectangle([round(lerp(x0, PAST_DOT[0], kx)), round(lerp(y0, PAST_DOT[1], ky)),
                     round(lerp(x1, PAST_DOT[2], kx)), round(lerp(y1, PAST_DOT[3], ky))], fill=WHITE)
        return img
    d.rectangle([0, PAST_FLOOR, PAST_W, H], fill=COLD_FLOOR)
    d.line([0, PAST_FLOOR, PAST_W, PAST_FLOOR], fill=COLD_LINE)
    x0, y0, x1, y1 = PAST_CANVAS
    d.rectangle([x0 + 3, y0 + 3, x1 + 3, y1 + 3], fill="#d3d0c7")
    for lx in (80, 160):
        d.rectangle([lx, y1 + 2, lx + 1, PAST_FLOOR + 4], fill=INK)
    d.rectangle([x0 - 1, y0 - 1, x1 + 1, y1 + 1], fill=INK)
    d.rectangle(PAST_CANVAS, fill=WHITE)
    if int(t * 2) % 2 == 0:  # 光标
        d.rectangle([119, 82, 120, 92], fill=INK)
    for dx, ph in ((60, 0.0), (130, 0.5), (176, 1.0), (96, 1.5)):  # 几粒灰尘慢慢落下
        y = 20 + ((t - KE2) * 22 + ph * 40) % 170
        d.rectangle([dx, round(y), dx + 1, round(y) + 1], fill=GREY_MID)
    d.rectangle([110, 200, 130, 200], fill=COLD_LINE)
    sp.draw(img, sp.view("view-back"), 120, 200, 1)  # 小小的背影，一动不动
    return img


def split_x(t: float) -> float:
    if t < YAN:
        return PAST_W * progress(t, KE2, KE2 + 0.24, "out")  # 「可」：竖线从左擦到中间
    return PAST_W * (1 - progress(t, YAN, YAN + 0.24, "out"))  # 「眼」：暖色从中间铺满


def frame32(t: float) -> Image.Image:
    warm = shoot(world(t), CAM32, t)
    sx = split_x(t)
    if round(sx) <= 0:
        return warm
    w = round(sx) * SCALE
    out = Image.new("RGB", (OUT_W, OUT_H), INK)
    out.paste(warm, (round(sx / 2) * SCALE, 0))  # 暖色画面中心跟着右半边中心走
    panel = past_panel(t).resize((PAST_W * SCALE, OUT_H), Image.NEAREST)
    out.paste(panel.crop((0, 0, w, OUT_H)), (0, 0))
    ImageDraw.Draw(out).rectangle([max(0, w - SCALE), 0, w - 1, OUT_H], fill=INK)
    return out


# ---------------------------------------------------------------- 模块接口
def frame(t: float) -> Image.Image:
    if t < T31 - 1e-6:
        return shoot(world(t), CAM30, t)
    if t < T32 - 1e-6:
        return shoot(world(t), CAM31, t)
    return frame32(t)


def _hit(word_t: float) -> float:
    return round(word_t - ONE, 3)


CUES: list[Cue] = [
    Cue(_hit(BU), "sfx_land", -20), Cue(YING, "sfx_strain", -20, dur=0.32), Cue(_hit(LE), "sfx_puff", -14),
    Cue(_hit(JIAN), "sfx_pop", -18),
    *[Cue(_hit(x), "sfx_blip", -20) for x in LIGHT_T],
    *[Cue(_hit(x), "sfx_pin", -18) for x in PIN_T],
    Cue(_hit(KAN), "sfx_shutter", -12), Cue(SHI, "sfx_clock_fast", -18, dur=0.24),
    Cue(XIE, "sfx_pen", -20, dur=1.40), Cue(_hit(HAO), "sfx_pop", -18), Cue(_hit(XING), "sfx_pop", -18),
    Cue(_hit(PA), "sfx_whoosh_in", -20), Cue(KONG2, "sfx_brush", -8, dur=0.56), Cue(_hit(DENG), "sfx_crt_off", -12),
]
