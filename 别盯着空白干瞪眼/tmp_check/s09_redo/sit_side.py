"""镜头 9 重做：侧坐打字精灵 hero_sit_desk 试画（静帧验收，不接进镜头模块）。在 scripts/render 下运行：
    python ../../tmp_check/s09_redo/sit_side.py

做法：view-right 的头和上身（第 0–23 行）原样保留，只改手臂和腿，逐像素按素材的字符调色板画。
- 打字：上臂沿身体垂下，手肘在身体中间，前臂水平往前 5 像素，手落在胸前的键盘上；lift=1 时手抬起 1 像素。
- 泄气：上身往后靠 1 列，头沉 1 行，眼皮压下一半，手臂垂下，手搭在大腿上。
- 腿：大腿水平压在椅面上，膝盖在身体前缘外 4 像素，小腿垂下，Q 版腿短，脚悬在椅面下。
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "scripts" / "render")]

from PIL import Image, ImageDraw  # noqa: E402

import sprites as sp  # noqa: E402

SEAT_ROW = 27  # 臀底边界行：画到椅面 y 时这一行对齐
ANCHOR = 12.0


def _base() -> dict[tuple[int, int], str]:
    rows = sp.ITEMS["view-right"]["rows"]
    g = {(x, y): ch for y, row in enumerate(rows) for x, ch in enumerate(row) if ch in sp.PALETTE}
    x0 = min(x for x, _ in g)
    return {(x - x0, y): ch for (x, y), ch in g.items() if y <= 23}


def _put(g: dict, xs, y: int, ch: str) -> None:
    for x in xs:
        g[(x, y)] = ch


def _legs(g: dict) -> None:
    """大腿水平（第 24–26 行，x 6–22），小腿在膝盖下垂直（x 19–22），鞋第 28 行。"""
    _put(g, range(6, 23), 24, "#")
    g[(6, 25)] = "#"
    _put(g, range(7, 22), 25, "b")
    g[(22, 25)] = "#"
    _put(g, range(6, 23), 26, "#")
    _put(g, (20, 21), 26, "b")
    g[(19, 27)] = "#"
    _put(g, (20, 21), 27, "b")
    g[(22, 27)] = "#"
    _put(g, range(19, 25), 28, "#")


def _arm_type(lift: int) -> dict[tuple[int, int], str]:
    """上臂 x 9–12 垂到第 23 行的手肘，前臂第 21 行水平往前，手在 x 19–20（伸出胸口 1 像素）。"""
    a: dict[tuple[int, int], str] = {}
    for y in (20, 21, 22):
        a[(9, y)] = "#"
        _put(a, (10, 11), y, "b")
    _put(a, range(9, 13), 23, "#")
    _put(a, range(12, 19), 20, "#")
    _put(a, range(12, 19), 21, "b")
    _put(a, range(12, 19), 22, "#")
    _put(a, (19, 20), 20, "#")
    _put(a, (19, 20), 21, "y")
    _put(a, (19, 20), 22, "#")
    a[(21, 21)] = "#"
    if lift:  # 手和前臂末端抬起：x >= 17 的部分整体上移
        a = {(x, y - (lift if x >= 17 else 0)): c for (x, y), c in a.items()}
        _put(a, (17, 18), 22, "#")  # 补上抬起后露出的前臂下沿
    return a


def sit_side(pose: str = "type", lift: int = 0) -> sp.Sprite:
    g = _base()
    for y in range(20, 24):  # 去掉原来垂着的手臂，用衣服色补平
        for x in (9, 10, 11, 12):
            if (x, y) in g:
                g[(x, y)] = "b"
    if pose == "type":
        g.update(_arm_type(lift))
    else:  # slump：往后靠 1 列、头沉 1 行，手臂垂下（用原图手臂），手搭在大腿上
        orig = _base()
        for y in range(20, 24):
            for x in (9, 10, 11, 12):
                if (x, y) in orig:
                    g[(x, y)] = orig[(x, y)]
        eyes_top = min(y for (x, y), c in g.items() if c == "w")
        g = {k: ("#" if c == "w" and k[1] == eyes_top else c) for k, c in g.items()}  # 眼皮压下
        g = {(x - 1, y + (1 if y <= 18 else 0)): c for (x, y), c in sorted(g.items(), key=lambda kv: kv[0][1])}
    _legs(g)
    cells = tuple((x, y, sp.PALETTE[c]) for (x, y), c in sorted(g.items(), key=lambda kv: (kv[0][1], kv[0][0])))
    return sp.Sprite(cells, SEAT_ROW, ANCHOR)


# ---------------------------------------------------------------- 验收图：侧面桌椅 + 精灵，8 倍
WALL, FLOOR, LINE = "#1b2240", "#141a33", "#2b3a66"
DESK, DESK_TOP, KEYS, CHAIR, CHAIR_HI, GLOW = "#2b3a66", "#3b4c80", "#9aa4c4", "#3d4670", "#56619a", "#dfeaff"
INK = "#18181b"
CX, SEAT = 40, 48  # 精灵锚点 x；椅面 y
FLOOR_Y = SEAT + 26


def wx(rx: float) -> int:
    return round(CX + (rx - ANCHOR) * 2)


def wy(row: float) -> int:
    return round(SEAT + (row - SEAT_ROW) * 2)


def scene(spr: sp.Sprite) -> Image.Image:
    img = Image.new("RGB", (104, 84), WALL)
    d = ImageDraw.Draw(img)
    d.rectangle([0, FLOOR_Y, 100, 84], fill=FLOOR)
    d.line([0, FLOOR_Y, 100, FLOOR_Y], fill=LINE)
    d.rectangle([wx(31), wy(4), wx(36), wy(20) - 1], fill=INK)  # 显示器侧面（屏幕朝左）
    d.rectangle([wx(31), wy(5), wx(31) + 1, wy(19)], fill=GLOW)
    d.rectangle([wx(33), wy(20), wx(34), wy(23) - 1], fill=INK)  # 支架
    d.rectangle([wx(31), wy(22), wx(37), wy(23) - 1], fill=INK)  # 底座
    d.rectangle([wx(-4), wy(13), wx(-2), SEAT + 3], fill=CHAIR, outline=INK)  # 椅背（在背包后面）
    d.rectangle([wx(9), SEAT + 6, wx(10), FLOOR_Y - 3], fill=INK)  # 气压杆
    d.rectangle([wx(1), FLOOR_Y - 3, wx(18), FLOOR_Y - 2], fill=INK)  # 椅脚
    d.rectangle([wx(1), FLOOR_Y - 1, wx(2), FLOOR_Y], fill=INK)
    d.rectangle([wx(17), FLOOR_Y - 1, wx(18), FLOOR_Y], fill=INK)
    d.rectangle([wx(18), wy(22), wx(28), wy(23) - 1], fill=KEYS, outline=INK)  # 键盘
    sp.draw(img, spr, CX, SEAT, 2)
    d.rectangle([wx(-3), SEAT, wx(17), SEAT + 5], fill=CHAIR, outline=INK)  # 椅面（在大腿下）
    d.rectangle([wx(-2), SEAT + 1, wx(16), SEAT + 1], fill=CHAIR_HI)
    d.rectangle([wx(16), wy(23), 100, wy(24) - 1], fill=DESK_TOP)  # 桌板：在大腿上方，挡住膝盖以外
    d.rectangle([wx(16), wy(24) - 1, 100, wy(24) - 1], fill=DESK)
    d.rectangle([wx(42), wy(24), wx(43), FLOOR_Y], fill=DESK)  # 桌腿
    return img


def ascii_print(name: str, spr: sp.Sprite) -> None:
    inv = {v: k for k, v in sp.PALETTE.items()}
    g = {(x, y): inv[c] for x, y, c in spr.cells}
    xs = [x for x, _ in g]
    ys = [y for _, y in g]
    print(name)
    for y in range(min(ys), max(ys) + 1):
        print(f"{y:2d}", "".join(g.get((x, y), ".") for x in range(min(xs), max(xs) + 1)))


def main() -> None:
    poses = (("打字 1", sit_side("type", 0)), ("打字 2", sit_side("type", 1)), ("泄气", sit_side("slump")))
    tiles = [scene(s).resize((832, 672), Image.NEAREST) for _, s in poses]
    sheet = Image.new("RGB", (832 * 3 + 20, 672), "#000000")
    for k, t in enumerate(tiles):
        sheet.paste(t, (k * 842, 0))
    out = HERE / "sit_side_check.png"
    sheet.save(out)
    for name, s in poses:
        ascii_print(name, s)
    print(out)


if __name__ == "__main__":
    main()
