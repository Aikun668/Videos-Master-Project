"""画廊共用素材：一百套房子墙（与样片 clip_look.py 同一套生成规则和随机种子）和暖色房间。

后面的镜头甩回这面墙时，每一格都必须是同一套房子，所以房子墙只能用这里的函数画。

长墙的世界坐标约定（逻辑像素，地面线 y=214）：
- x 0–480：房子墙（镜头 16 那一面，10×10 格，左上角 (46, 8)，每格 39×20）
- x 480 起往右：示范卡墙（镜头 17–18，由 s17_19 自己画）
- 更右边：混合作品墙（镜头 21–22，由 s21_23 自己画）
每个镜头模块自己拼世界图；房子墙那一段调用 draw_house_wall(img, ox, oy)。
"""

from __future__ import annotations

import random

from PIL import Image, ImageDraw

from core import FLOOR_Y, FRAME_BG, INK, WARM_WALL, WOOD, WOOD_LINE, Box

COLS, ROWS, GX, GY, CW, CH = 10, 10, 46, 8, 39, 20
HOUSE_W, HOUSE_H = 30, 16
HOME_CELL = (5, 4)  # 镜头 15 的"第一套"
HOUSE_BODY = ("#f04438", "#f4a33e", "#9cd4f5", "#3b6fd8", "#39b36b", "#ffe078", "#ff8fb1", "#2bb3a3", "#ffffff", "#8c6bd9")
HOUSE_ROOF = ("#18181b", "#39393f", "#de813b", "#b8322a", "#2a4fa8")
GRASS = "#7fbf5a"


def make_house(rng: random.Random) -> Image.Image:
    """一套 30×16 的房子画框。随机调用次序和样片完全一致，不要改。"""
    img = Image.new("RGBA", (HOUSE_W, HOUSE_H), INK)
    d = ImageDraw.Draw(img)
    d.rectangle([1, 1, 28, 14], fill=FRAME_BG)
    body, roof, kind = rng.choice(HOUSE_BODY), rng.choice(HOUSE_ROOF), rng.randrange(3)
    bx, bw = 7 + rng.randrange(-2, 3), 14 + rng.randrange(0, 5)
    by = 5 if kind == 2 else 7
    d.rectangle([bx, by, bx + bw, 13], fill=body)
    if kind == 0:
        for i in range(4):
            d.line([bx - 1 + i, by - 1 - i, bx + bw + 1 - i, by - 1 - i], fill=roof)
    else:
        d.rectangle([bx - (kind == 1), by - 2, bx + bw + (kind == 1), by - 1], fill=roof)
    win = "#ffffff" if body == "#9cd4f5" else "#9cd4f5"
    d.rectangle([bx + 2, by + 2, bx + 3, by + 3], fill=win)
    d.rectangle([bx + bw - 3, by + 2, bx + bw - 2, by + 3], fill=win)
    d.rectangle([bx + bw // 2, 10, bx + bw // 2 + 1, 13], fill=INK)
    d.line([1, 14, 28, 14], fill=GRASS)
    return img


def _build_houses() -> dict[tuple[int, int], Image.Image]:
    rng = random.Random(7)
    return {(c, r): make_house(rng) for r in range(ROWS) for c in range(COLS)}


HOUSES = _build_houses()


def cell_xy(c: int, r: int, ox: float = 0, oy: float = 0) -> tuple[int, int]:
    """第 c 列第 r 行画框的左上角（世界坐标）。ox/oy 是这面墙在世界图里的偏移。"""
    return round(ox) + GX + c * CW, round(oy) + GY + r * CH


def house_box(c: int, r: int, ox: float = 0, oy: float = 0) -> Box:
    """给 core.VFStop 用的外接框，和样片取景框的大小一致。"""
    x, y = cell_xy(c, r, ox, oy)
    return (x, y, x + HOUSE_W, y + HOUSE_H)


def house_center(c: int, r: int, ox: float = 0, oy: float = 0) -> tuple[int, int]:
    x, y = cell_xy(c, r, ox, oy)
    return x + HOUSE_W // 2, y + HOUSE_H // 2


def draw_warm_room(img: Image.Image, x0: int = 0, x1: int | None = None) -> None:
    """暖色画廊：暖墙、木地板、地板线（镜头 16 炸开之后的颜色）。"""
    x1 = img.width if x1 is None else x1
    d = ImageDraw.Draw(img)
    d.rectangle([x0, 0, x1, FLOOR_Y], fill=WARM_WALL)
    d.rectangle([x0, FLOOR_Y, x1, img.height], fill=WOOD)
    d.line([x0, FLOOR_Y, x1, FLOOR_Y], fill=WOOD_LINE)


def draw_house_wall(img: Image.Image, ox: float = 0, oy: float = 0) -> None:
    """一百套房子全部挂好的样子（镜头 16 结束时的状态）。"""
    for (c, r), house in HOUSES.items():
        x, y = cell_xy(c, r, ox, oy)
        img.paste(house, (x, y), house)
