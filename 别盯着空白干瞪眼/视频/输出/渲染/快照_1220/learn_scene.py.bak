"""「照着学」那一套道具：墙上的示范卡、bot 的扫描光、画板上一行行打印出来的临摹、两根水位表和虚线。

s17_19（镜头 18 的扫描打印、镜头 19 整段）和 s20_22（镜头 20 开场的静止现场）共用，接头逐像素一致。

2026-12-18 用户要求：
- 去掉左右分屏对比（以后都不用），镜头 19 改成一个画面：主角在左边看，bot 在右边学。
- 去掉 bot 伸长手臂拿笔画画。改成 bot 眼睛射出扫描光扫过卡片，画板上同步一行一行打印出临摹。
- 卡片内容是红围巾男生的原图像素版（不要星星）。

坐标：局部坐标（宽 240），在世界里整体偏移 ox。镜头 19 / 20 的世界里 ox = 240，bot 在世界 x = 360。
"""
from __future__ import annotations

import math

from PIL import Image, ImageDraw

import paintings
from core import BLUE, DARK_ORANGE, FEET_Y, INK, WHITE, lerp

CARD = (40, 54, 44, 34)  # 示范卡 x, y, w, h
CARD_ART = "scarf_boy"
BOT_X = 120
EASEL = (144, 178)
EASEL_W, EASEL_H = 34, 26
EASEL_LIFT = 18  # 画板从地上弹起的行程
G_IN_X, G_OUT_X, G_W, G_TOP, G_BOT = 8, 222, 8, 30, 150
LEVEL = 0.90
SCAN_FILL = (156, 212, 245, 70)  # 扫描光：天蓝半透明
SCAN_LINE = (255, 255, 255, 230)
SCAN_EDGE = (156, 212, 245, 200)


# ---------------------------------------------------------------- 卡片
def card_box(ox: int, x: int | None = None, y: int | None = None) -> tuple[int, int, int, int]:
    cx, cy, w, h = CARD
    x = ox + cx if x is None else x
    y = cy if y is None else y
    return x, y, x + w - 1, y + h - 1


def draw_card(img: Image.Image, ox: int) -> None:
    x, y, w, h = CARD
    pic = paintings.framed(CARD_ART, w, h, "gold")
    img.paste(pic, (ox + x, y), pic)


# ---------------------------------------------------------------- 水位表和虚线
def gauge_y(level: float) -> float:
    return G_BOT - level * (G_BOT - G_TOP)


def draw_gauge(d: ImageDraw.ImageDraw, x0: int, level: float) -> None:
    """level_gauge：竖条水位表，左侧 3 根刻度。"""
    d.rectangle([x0, G_TOP - 1, x0 + G_W, G_BOT + 1], fill=INK)
    d.rectangle([x0 + 1, G_TOP, x0 + G_W - 1, G_BOT], fill=WHITE)
    if level > 0:
        d.rectangle([x0 + 1, round(gauge_y(level)), x0 + G_W - 1, G_BOT], fill=BLUE)
    for q in (0.25, 0.5, 0.75):
        y = round(gauge_y(q))
        d.line([x0 + 1, y, x0 + 3, y], fill=INK)


def partial_path(pts: list[tuple[float, float]], p: float) -> list[tuple[float, float]]:
    """按长度截取折线的前 p 部分。"""
    segs = list(zip(pts, pts[1:]))
    lens = [math.dist(a, b) for a, b in segs]
    left = max(0.0, min(1.0, p)) * sum(lens)
    out = [pts[0]]
    for (a, b), n in zip(segs, lens):
        if left >= n:
            out.append(b)
            left -= n
            continue
        k = left / n if n else 0
        out.append((lerp(a[0], b[0], k), lerp(a[1], b[1], k)))
        break
    return out


def dashed(d: ImageDraw.ImageDraw, pts: list[tuple[float, float]], color: str) -> None:
    """沿折线画 3 实 2 空的虚线。"""
    acc = 0.0
    for a, b in zip(pts, pts[1:]):
        n = max(1, round(math.dist(a, b)))
        for s in range(n + 1):
            if (acc + s) % 5 < 3:
                d.point((round(lerp(a[0], b[0], s / n)), round(lerp(a[1], b[1], s / n))), fill=color)
        acc += n


def draw_link(d: ImageDraw.ImageDraw, ox: int, y_in: float, y_out: float, bend: float = 0.0,
              grow: float = 1.0, gold: bool = False) -> None:
    """level_link：输入表到输出表的虚线；bend 是弯折量（拉直后为 0），grow 是长出来的比例。"""
    if grow <= 0:
        return
    x0, x1 = ox + G_IN_X + G_W + 1, ox + G_OUT_X - 1
    pts = [(x0, y_in), (lerp(x0, x1, 1 / 3), y_in + bend), (lerp(x0, x1, 2 / 3), y_out - bend), (x1, y_out)]
    dashed(d, partial_path(pts, grow), DARK_ORANGE if gold else INK)


# ---------------------------------------------------------------- 画板和打印出来的临摹
def easel_xy(ox: int, rise: float = 1.0, base: tuple[int, int] | None = None) -> tuple[int, int]:
    x0, y0 = base if base is not None else (ox + EASEL[0], EASEL[1])
    return x0, y0 + round(EASEL_LIFT * (1 - rise))


def draw_easel(img: Image.Image, x0: int, y0: int) -> None:
    """bot_easel：小画板 + 两条腿（腿一直落到地上）。"""
    d = ImageDraw.Draw(img)
    by1 = y0 + EASEL_H - 1
    for lx in (x0 + 4, x0 + EASEL_W - 6):
        d.rectangle([lx, by1, lx + 1, FEET_Y - 1], fill=INK)
    d.rectangle([x0, y0, x0 + EASEL_W - 1, by1], fill=INK)
    d.rectangle([x0 + 1, y0 + 1, x0 + EASEL_W - 2, by1 - 1], fill=WHITE)


def draw_copy(img: Image.Image, x0: int, y0: int, p: float) -> float:
    """画板上从上往下一行一行打印出临摹（和扫描线同步），返回正在打印那一行的 y。"""
    if p <= 0:
        return float(y0 + 2)
    src = paintings.fit(CARD_ART, EASEL_W - 4, EASEL_H - 4)
    rows = min(src.height, math.ceil(p * src.height))
    part = src.crop((0, 0, src.width, rows))
    img.paste(part, (x0 + 2, y0 + 2), part)
    return y0 + 2 + p * (src.height - 1)


# ---------------------------------------------------------------- 扫描光
def eye_xy(bot_x: float, look: int, feet_y: float = FEET_Y) -> tuple[float, float]:
    """bot 两眼中间（props.draw_bot：18×22 网格 2 倍，眼睛在第 7–8 行，look 时整体偏 1 格）。"""
    return bot_x + 2 * look, feet_y - 28


def draw_scan(img: Image.Image, eye: tuple[float, float], box: tuple[int, int, int, int], p: float,
              print_row: tuple[int, int, float] | None = None) -> None:
    """从眼睛射到卡片上的一道扇形光，卡片上一条白色扫描线从上往下走；print_row=(x0, x1, y) 时画板上同一行也亮。"""
    x0, y0, x1, y1 = box
    sy = lerp(y0 + 3, y1 - 3, max(0.0, min(1.0, p)))
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    ex, ey = round(eye[0]), round(eye[1])
    d.polygon([(ex, ey), (x0 + 2, round(sy) - 2), (x1 - 2, round(sy) - 2), (x1 - 2, round(sy) + 2), (x0 + 2, round(sy) + 2)],
              fill=SCAN_FILL)
    d.line([(ex, ey), (x0 + 2, round(sy))], fill=SCAN_EDGE)
    d.line([(ex, ey), (x1 - 2, round(sy))], fill=SCAN_EDGE)
    d.line([(x0 + 2, round(sy)), (x1 - 2, round(sy))], fill=SCAN_LINE)
    if print_row is not None:
        px0, px1, py = print_row
        d.line([(px0, round(py)), (px1, round(py))], fill=SCAN_LINE)
    base = img.convert("RGBA")
    base.alpha_composite(layer)
    img.paste(base.convert("RGB"))


# ---------------------------------------------------------------- 整套（镜头 19 每帧画 / 镜头 20 静止）
def draw_props(img: Image.Image, ox: int, copy_p: float = 1.0, lv_in: float = LEVEL, lv_out: float = LEVEL,
               bend: float = 0.0, grow: float = 1.0, gold: bool = False) -> tuple[int, int]:
    """卡片、两根水位表、虚线、画板和打印出来的临摹（不含 bot 和扫描光）。返回画板左上角。"""
    d = ImageDraw.Draw(img)
    draw_card(img, ox)
    draw_gauge(d, ox + G_IN_X, lv_in)
    draw_gauge(d, ox + G_OUT_X, lv_out)
    draw_link(d, ox, gauge_y(lv_in), gauge_y(lv_out), bend, grow, gold)
    ex, ey = easel_xy(ox)
    draw_easel(img, ex, ey)
    draw_copy(img, ex, ey, copy_p)
    return ex, ey
