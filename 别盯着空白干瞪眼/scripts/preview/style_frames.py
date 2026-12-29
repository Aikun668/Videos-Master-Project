"""风格预览：渲染 3 张关键单帧（1920x1080）。

逻辑画布 480x270，整数 4 倍最近邻放大；字幕在放大后用系统字体叠加。
用法：python scripts/preview/style_frames.py
"""

from __future__ import annotations

import os
import json
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
ASSET_JSON = ROOT.parent / "素材库" / "IP" / "通用动作" / "视角与动作.json"
OUT_DIR = ROOT / "视频" / "输出" / "风格预览"

W, H, SCALE = 480, 270, 4
FONT_PATH = os.environ.get("VIDEO_FONT_SANS_BOLD", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc")

INK = "#18181b"

_DATA = json.loads(ASSET_JSON.read_text(encoding="utf-8"))
PALETTE: dict[str, str] = _DATA["palette"]
ITEMS = {it["id"]: it for it in _DATA["items"]}


# ---------------------------------------------------------------- 基础工具
def sprite_cells(view_id: str) -> tuple[list[tuple[int, int, str]], int, int, int]:
    """返回 (cells, 宽, 脚底行, 左边界)，cells 为 (x, y, 颜色)。"""
    rows = ITEMS[view_id]["rows"]
    cells = [
        (x, y, PALETTE[ch])
        for y, row in enumerate(rows)
        for x, ch in enumerate(row)
        if ch in PALETTE
    ]
    xs = [c[0] for c in cells]
    ys = [c[1] for c in cells]
    return cells, max(xs) - min(xs) + 1, max(ys), min(xs)


def draw_hero(img: Image.Image, view_id: str, cx: int, feet_y: int, scale: int = 1) -> None:
    """把人物按水平中心 cx、脚底 feet_y 画到逻辑画布上。"""
    cells, width, bottom, left = sprite_cells(view_id)
    ox = cx - (width * scale) // 2 - left * scale
    oy = feet_y - (bottom + 1) * scale
    d = ImageDraw.Draw(img)
    for x, y, col in cells:
        px, py = ox + x * scale, oy + y * scale
        d.rectangle([px, py, px + scale - 1, py + scale - 1], fill=col)


def shadow(d: ImageDraw.ImageDraw, cx: int, y: int, half: int, col: str) -> None:
    d.rectangle([cx - half, y, cx + half, y + 1], fill=col)
    d.rectangle([cx - half + 2, y + 2, cx + half - 2, y + 2], fill=col)


def vgrad(d: ImageDraw.ImageDraw, box: tuple[int, int, int, int], top: str, bot: str, steps: int = 8) -> None:
    """分段色带渐变（像素风，不做平滑）。"""
    x0, y0, x1, y1 = box
    t = tuple(int(top[i : i + 2], 16) for i in (1, 3, 5))
    b = tuple(int(bot[i : i + 2], 16) for i in (1, 3, 5))
    h = y1 - y0 + 1
    for s in range(steps):
        k = s / (steps - 1)
        col = tuple(round(t[i] + (b[i] - t[i]) * k) for i in range(3))
        ya = y0 + h * s // steps
        yb = y0 + h * (s + 1) // steps - 1
        d.rectangle([x0, ya, x1, yb], fill=col)


DIGITS = {
    "0": ["111", "101", "101", "101", "111"],
    "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"],
    "3": ["111", "001", "111", "001", "111"],
    "4": ["101", "101", "111", "001", "001"],
    "5": ["111", "100", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"],
    "7": ["111", "001", "010", "010", "010"],
    "8": ["111", "101", "111", "101", "111"],
    "9": ["111", "101", "111", "001", "111"],
    "/": ["001", "001", "010", "100", "100"],
    " ": ["000", "000", "000", "000", "000"],
}


def pixel_text(d: ImageDraw.ImageDraw, x: int, y: int, text: str, col: str, s: int = 1) -> None:
    for ch in text:
        for ry, row in enumerate(DIGITS[ch]):
            for rx, bit in enumerate(row):
                if bit == "1":
                    d.rectangle([x + rx * s, y + ry * s, x + rx * s + s - 1, y + ry * s + s - 1], fill=col)
        x += 4 * s


def finish(img: Image.Image, subtitle: str, name: str, sub_col: str = "#ffffff", stroke: str = INK) -> Path:
    big = img.resize((W * SCALE, H * SCALE), Image.NEAREST)
    d = ImageDraw.Draw(big)
    font = ImageFont.truetype(FONT_PATH, 46)
    tw = d.textlength(subtitle, font=font)
    d.text(((W * SCALE - tw) / 2, H * SCALE - 112), subtitle, font=font,
           fill=sub_col, stroke_width=4, stroke_fill=stroke)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{name}.png"
    big.save(path)
    return path


# ---------------------------------------------------------------- 帧 A：空白
def frame_blank() -> Path:
    img = Image.new("RGB", (W, H), "#e9e7e1")
    d = ImageDraw.Draw(img)
    floor_y = 214
    d.rectangle([0, floor_y, W, H], fill="#dcd9d1")
    d.line([0, floor_y, W, floor_y], fill="#c9c5bb")

    # 巨大的空画布（几乎占满画面），带投影
    x0, y0, x1, y1 = 78, 14, 402, 200
    d.rectangle([x0 + 4, y0 + 4, x1 + 4, y1 + 4], fill="#d3d0c7")
    d.rectangle([x0 - 2, y0 - 2, x1 + 2, y1 + 2], fill=INK)
    d.rectangle([x0, y0, x1, y1], fill="#ffffff")
    # 画架腿
    for lx in (150, 330):
        d.rectangle([lx, y1 + 3, lx + 2, floor_y + 6], fill=INK)

    # 画布正中一个闪烁光标：唯一的"内容"
    d.rectangle([239, 100, 240, 111], fill=INK)

    # 地上散落几张被揉掉的草稿纸团
    for px, py in ((120, 226), (352, 232), (380, 222)):
        d.rectangle([px, py, px + 5, py + 4], fill="#ffffff")
        d.rectangle([px + 1, py + 1, px + 2, py + 2], fill="#c9c5bb")
        d.point([(px + 4, py + 3)], fill="#c9c5bb")

    # 小小的背影，正对空白
    shadow(d, 240, 233, 9, "#c9c5bb")
    draw_hero(img, "view-back", 240, 234, scale=1)
    return finish(img, "不是我不行，是我在对着一片空白做设计。", "A_空白_40s")


# ---------------------------------------------------------------- 帧 B：看个一百套
HOUSE_BODY = ["#f04438", "#f4a33e", "#9cd4f5", "#3b6fd8", "#39b36b", "#ffe078", "#ff8fb1", "#2bb3a3", "#ffffff", "#8c6bd9"]
HOUSE_ROOF = ["#18181b", "#39393f", "#de813b", "#b8322a", "#2a4fa8"]


def draw_house(d: ImageDraw.ImageDraw, x: int, y: int, rng: random.Random, highlight: bool = False) -> None:
    """在 30x16 的画框内画一栋随机小房子。"""
    d.rectangle([x, y, x + 29, y + 15], fill=INK)
    d.rectangle([x + 1, y + 1, x + 28, y + 14], fill="#fff8ea" if not highlight else "#fffbe0")
    body = rng.choice(HOUSE_BODY)
    roof = rng.choice(HOUSE_ROOF)
    kind = rng.randrange(3)
    bx = x + 7 + rng.randrange(-2, 3)
    bw = 14 + rng.randrange(0, 5)
    by = y + 7 if kind != 2 else y + 5
    d.rectangle([bx, by, bx + bw, y + 13], fill=body)
    if kind == 0:  # 尖顶
        for i in range(4):
            d.line([bx - 1 + i, by - 1 - i, bx + bw + 1 - i, by - 1 - i], fill=roof)
    elif kind == 1:  # 平顶 + 檐
        d.rectangle([bx - 1, by - 2, bx + bw + 1, by - 1], fill=roof)
    else:  # 高楼
        d.rectangle([bx, by - 2, bx + bw, by - 1], fill=roof)
    d.rectangle([bx + 2, by + 2, bx + 3, by + 3], fill="#9cd4f5" if body != "#9cd4f5" else "#ffffff")
    d.rectangle([bx + bw - 3, by + 2, bx + bw - 2, by + 3], fill="#9cd4f5" if body != "#9cd4f5" else "#ffffff")
    d.rectangle([bx + bw // 2, y + 10, bx + bw // 2 + 1, y + 13], fill=INK)
    d.line([x + 1, y + 14, x + 28, y + 14], fill="#7fbf5a")  # 草地


def frame_look() -> Path:
    rng = random.Random(7)
    img = Image.new("RGB", (W, H), "#f6eedb")
    d = ImageDraw.Draw(img)
    vgrad(d, (0, 0, W - 1, 209), "#fbf4e4", "#efe2c4")
    floor_y = 210
    d.rectangle([0, floor_y, W, H], fill="#d9c49a")
    d.line([0, floor_y, W, floor_y], fill="#b89f70")
    for fx in range(0, W, 24):
        d.line([fx, floor_y + 1, fx - 10, H], fill="#cfb88a")

    # 10 x 10 = 100 套房子，铺满整面墙
    cols, rows = 10, 10
    gx, gy, cw, ch = 46, 8, 39, 20
    target = (7, 6)
    for r in range(rows):
        for c in range(cols):
            draw_house(d, gx + c * cw, gy + r * ch, rng, highlight=(c, r) == target)

    # 取景框：人物此刻"看"的那一套
    tx = gx + target[0] * cw
    ty = gy + target[1] * ch
    for (ax, ay, sx, sy) in ((tx - 3, ty - 3, 1, 1), (tx + 32, ty - 3, -1, 1),
                             (tx - 3, ty + 18, 1, -1), (tx + 32, ty + 18, -1, -1)):
        d.line([ax, ay, ax + 5 * sx, ay], fill="#f04438", width=2)
        d.line([ax, ay, ax, ay + 5 * sy], fill="#f04438", width=2)

    # 视线：从人物头部到取景框的点线
    hx, hy = 380, 200
    ex, ey = tx + 15, ty + 18
    n = 14
    for i in range(2, n):
        px = hx + (ex - hx) * i // n
        py = hy + (ey - hy) * i // n
        d.rectangle([px, py, px + 1, py + 1], fill="#f04438")

    # 计数
    d.rectangle([10, 222, 52, 236], fill=INK)
    pixel_text(d, 16, 227, "098/100", "#ffe078")

    # 人物：右斜背，2 倍，抬头看墙
    shadow(d, 380, 254, 22, "#b89f70")
    draw_hero(img, "view-rear-quarter", 380, 256, scale=2)
    return finish(img, "看个一百套，", "B_看个一百套_53.9s")


# ---------------------------------------------------------------- 帧 C：天花板与标杆（v2）
def frame_bar() -> Path:
    """房间的天花板被顶上去：旧天花板压在头顶、裂开下坠；新天花板高处挂着最好的作品。"""
    img = Image.new("RGB", (W, H), "#f8efdb")
    d = ImageDraw.Draw(img)
    floor_y = 222
    old_y, new_y = 150, 22
    # 新的高墙面：上暖下浅，表示被"撑开"的空间
    vgrad(d, (40, new_y, 440, floor_y - 1), "#ffe9b8", "#f8efdb", steps=8)
    d.rectangle([0, 0, 39, floor_y], fill="#e9dcc0")
    d.rectangle([441, 0, W, floor_y], fill="#e9dcc0")
    d.rectangle([0, floor_y, W, H], fill="#d9c49a")
    d.line([0, floor_y, W, floor_y], fill="#b89f70")
    # 新天花板：高处一道厚实的梁
    d.rectangle([40, new_y - 8, 440, new_y - 1], fill="#39393f")
    d.rectangle([40, new_y, 440, new_y + 1], fill="#18181b")
    # 墙上的身高尺
    d.rectangle([48, new_y + 2, 55, floor_y - 1], fill="#fff8ea")
    d.rectangle([47, new_y + 2, 47, floor_y - 1], fill=INK)
    d.rectangle([56, new_y + 2, 56, floor_y - 1], fill=INK)
    for y in range(floor_y - 4, new_y + 2, -8):
        d.rectangle([48, y, 52 if (floor_y - y) % 32 else 55, y], fill=INK)
    # 旧天花板：低处，正在裂开下坠的板子
    for i, (x0, x1, dy, tilt) in enumerate(((60, 150, 0, 0), (152, 236, 10, 1), (238, 330, 3, -1), (332, 438, 16, 1))):
        y = old_y + dy
        d.polygon([(x0, y + (3 if tilt < 0 else 0)), (x1, y + (3 if tilt > 0 else 0)),
                   (x1, y + 5 + (3 if tilt > 0 else 0)), (x0, y + 5 + (3 if tilt < 0 else 0))], fill="#a6a5ae")
        d.line([(x0, y + 5 + (3 if tilt < 0 else 0)), (x1, y + 5 + (3 if tilt > 0 else 0))], fill="#6b6b73")
    for x, y in ((200, 172), (290, 168), (380, 182), (110, 165)):  # 碎屑
        d.rectangle([x, y, x + 2, y + 1], fill="#a6a5ae")
    # 低标杆虚线（以前见过的天花板）
    for x in range(58, 440, 8):
        d.rectangle([x, old_y - 4, x + 3, old_y - 4], fill="#8f8a7e")
    # 新标杆：高处红白横杆
    bar_y = new_y + 54
    for i, x in enumerate(range(58, 438, 10)):
        d.rectangle([x, bar_y, x + 9, bar_y + 3], fill="#f04438" if i % 2 == 0 else "#ffffff")
    d.rectangle([58, bar_y + 4, 437, bar_y + 4], fill="#b8322a")
    # 最好的作品：金框大画，挂在新天花板下
    gx0, gy0, gx1, gy1 = 196, new_y + 6, 284, bar_y - 4
    d.rectangle([gx0 - 3, gy0 - 3, gx1 + 3, gy1 + 3], fill="#de813b")
    d.rectangle([gx0 - 1, gy0 - 1, gx1 + 1, gy1 + 1], fill="#ffe078")
    d.rectangle([gx0, gy0, gx1, gy1], fill="#3b6fd8")
    d.rectangle([gx0, gy1 - 12, gx1, gy1], fill="#39b36b")
    d.rectangle([gx0 + 52, gy0 + 6, gx0 + 64, gy0 + 18], fill="#ffe078")
    d.polygon([(gx0 + 8, gy1 - 12), (gx0 + 30, gy0 + 14), (gx0 + 50, gy1 - 12)], fill="#2a4fa8")
    d.polygon([(gx0 + 34, gy1 - 12), (gx0 + 58, gy0 + 22), (gx0 + 84, gy1 - 12)], fill="#ffffff")
    for sx, sy in ((gx0 - 12, gy0 + 4), (gx1 + 10, gy0 + 10), (gx1 + 6, gy1 - 4), (gx0 - 8, gy1 - 2)):
        d.rectangle([sx, sy - 2, sx, sy + 2], fill="#f4a33e")
        d.rectangle([sx - 2, sy, sx + 2, sy], fill="#f4a33e")
    # 自己的小作品：靠在地上，矮矮一张
    d.rectangle([302, floor_y - 26, 330, floor_y - 1], fill=INK)
    d.rectangle([304, floor_y - 24, 328, floor_y - 3], fill="#fffaf0")
    d.rectangle([307, floor_y - 21, 325, floor_y - 6], fill="#c9c6be")
    # 从旧标杆到新标杆的上升箭头（贴着身高尺）
    for y in range(old_y - 10, bar_y + 10, -6):
        d.rectangle([66, y - 3, 67, y], fill=INK)
    d.polygon([(62, bar_y + 12), (71, bar_y + 12), (66, bar_y + 7)], fill=INK)
    # 人物：站在自己作品旁，仰头看向高处
    shadow(d, 250, floor_y + 14, 16, "#b89f70")
    draw_hero(img, "view-back", 250, floor_y + 15, scale=2)
    return finish(img, "你见过的天花板有多高，你心里的标杆就在哪。", "C_天花板与标杆_94s")


if __name__ == "__main__":
    for fn in (frame_blank, frame_look, frame_bar):
        print(fn())
