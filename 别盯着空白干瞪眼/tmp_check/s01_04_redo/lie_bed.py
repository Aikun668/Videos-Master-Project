"""镜头 1 试画（静帧验收，不接进镜头模块）：仰躺床上 hero_lie_bed。在 scripts/render 下运行：
    python ../../tmp_check/s01_04_redo/lie_bed.py

做法：view-right 的头部（枕头上，发型 + 侧脸，原第 4-15 行，只到下巴）原样保留；
身体改成被子盖住的圆角长条，被子左端盖到下巴（和头部重叠几像素，像盖到脖子）。
闭眼：眼白整体换成肤色，眼影行压成描边色，做一条闭眼缝。
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "scripts" / "render")]

from PIL import Image, ImageDraw  # noqa: E402

import sprites as sp  # noqa: E402

ANCHOR = 6.0  # 水平锚点：头部中心附近（枕头那端）


def _head() -> dict[tuple[int, int], str]:
    """view-right 的头部（发型 + 侧脸），只取到下巴（原第 4-15 行）。"""
    rows = sp.ITEMS["view-right"]["rows"]
    g = {(x, y): ch for y, row in enumerate(rows) for x, ch in enumerate(row) if ch in sp.PALETTE}
    head = {(x, y): ch for (x, y), ch in g.items() if y <= 15}
    x0 = min(x for x, _ in head)
    y0 = min(y for _, y in head)
    return {(x - x0, y - y0): ch for (x, y), ch in head.items()}


def _put(g: dict, xs, y: int, ch: str) -> None:
    for x in xs:
        g[(x, y)] = ch


def _blanket(g: dict, x0: int, y0: int, w: int, h: int, r: int = 3) -> None:
    """圆角被子长条：四角用 r 级阶梯切角近似圆角，中段满宽，顶部两行用高光色。"""
    def inset(row: int) -> int:
        if row < r:
            return r - row
        if row >= h - r:
            return row - (h - r) + 1
        return 0

    for row in range(h):
        y = y0 + row
        cut = inset(row)
        left, right = x0 + cut, x0 + w - 1 - cut
        if right < left:
            continue
        fill = "o" if row <= 1 else "a"
        _put(g, range(left, right + 1), y, fill)
    for row in range(h):
        y = y0 + row
        cut = inset(row)
        left, right = x0 + cut, x0 + w - 1 - cut
        if right < left:
            continue
        above = inset(row - 1) if row > 0 else r + 1
        below = inset(row + 1) if row < h - 1 else r + 1
        g[(left, y)] = "#"
        g[(right, y)] = "#"
        if above > cut:  # 上面一行更窄（阶梯转角），这一段露出的顶边也要描边
            _put(g, range(left, x0 + above), y, "#")
            _put(g, range(x0 + w - above, right + 1), y, "#")
        if below > cut:
            _put(g, range(left, x0 + below), y, "#")
            _put(g, range(x0 + w - below, right + 1), y, "#")


def lie_bed(eyes_open: bool = True) -> sp.Sprite:
    g = _head()
    if not eyes_open:
        eye_ys = sorted({y for (x, y), c in g.items() if c == "w"})
        g = {k: ("y" if c == "w" else c) for k, c in g.items()}  # 眼白填肤色（闭眼）
        if eye_ys:
            mid = eye_ys[len(eye_ys) // 2]
            for x, y in list(g):
                if y == mid and g.get((x, y)) in ("y", "s"):
                    g[(x, y)] = "#"  # 闭眼缝
    head_right = max(x for x, _ in g)
    head_bottom = max(y for _, y in g)
    _blanket(g, head_right - 6, head_bottom - 3, 30, 13)
    cells = tuple((x, y, sp.PALETTE[c]) for (x, y), c in sorted(g.items(), key=lambda kv: (kv[0][1], kv[0][0])))
    xs = [c[0] for c in cells]
    ys = [c[1] for c in cells]
    return sp.Sprite(cells, max(ys) + 1, ANCHOR)


# ---------------------------------------------------------------- 验收图：床侧视 + 精灵，8 倍
WALL, FLOOR, LINE = "#1b2240", "#141a33", "#2b3a66"
BED, BED_TOP, PILLOW = "#3b4c80", "#4a5d96", "#e9e9ef"
NIGHTSTAND, GLASS, MOON = "#2b3a66", "#0f1530", "#cfe3ff"
INK = "#18181b"
CX, BED_Y = 50, 46  # 精灵锚点 x；床面 y（头部贴枕头的行）


def scene(spr: sp.Sprite) -> Image.Image:
    img = Image.new("RGB", (140, 72), WALL)
    d = ImageDraw.Draw(img)
    floor_y = 64
    d.rectangle([0, floor_y, 140, 72], fill=FLOOR)
    d.line([0, floor_y, 140, floor_y], fill=LINE)
    d.rectangle([4, 20, 24, 36], fill="#1b2240", outline=INK)  # 窗框
    d.rectangle([6, 22, 22, 34], fill=GLASS)
    d.ellipse([10, 25, 18, 33], fill=MOON)
    d.rectangle([8, 36, 26, 42], fill=NIGHTSTAND, outline=INK)  # 床头柜
    d.rectangle([10, 32, 18, 36], fill="#0b0e1a", outline=INK)  # 钟
    d.rectangle([30, BED_Y - 4, 134, BED_Y + 2], fill=PILLOW, outline=INK)  # 枕头+床面基座
    d.rectangle([30, BED_Y + 2, 134, floor_y - 1], fill=BED, outline=INK)  # 床身
    d.line([30, BED_Y + 3, 134, BED_Y + 3], fill=BED_TOP)
    for lx in (34, 130):
        d.rectangle([lx, floor_y - 1, lx + 3, floor_y + 3], fill=INK)  # 床腿
    sp.draw(img, spr, CX, BED_Y, 2)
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
    poses = (("睁眼", lie_bed(True)), ("闭眼", lie_bed(False)))
    tiles = [scene(s).resize((1120, 576), Image.NEAREST) for _, s in poses]
    sheet = Image.new("RGB", (1120 * 2 + 20, 576), "#000000")
    for k, t in enumerate(tiles):
        sheet.paste(t, (k * 1140, 0))
    out = HERE / "lie_bed_check.png"
    sheet.save(out)
    for name, s in poses:
        ascii_print(name, s)
    print(out)


if __name__ == "__main__":
    main()
