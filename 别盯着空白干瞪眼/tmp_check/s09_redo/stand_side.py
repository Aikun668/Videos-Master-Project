"""镜头 9 重做：侧面站姿打字精灵试画（静帧验收，不接进镜头模块）。在 scripts/render 下运行：
    python ../../tmp_check/s09_redo/stand_side.py

用户定：坐姿的腿比例太牵强，改成站姿，其他不变。
- view-right 整张原样保留（含原来的腿，脚踩地），只把手臂换成 sit_side 里验收过的打字手臂。
- 泄气：头沉 1 行、眼皮压下一半、手臂垂下（用原图手臂），站着不往后靠。
- 场景：撤掉椅子；站立桌，桌面高度对齐手（键盘在第 22 行、桌板在第 23 行）。
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "scripts" / "render")]

from PIL import Image, ImageDraw  # noqa: E402

import sprites as sp  # noqa: E402
from sit_side import _arm_type, ascii_print  # noqa: E402

GROUND_ROW = 27
ANCHOR = 12.0
ARM_BOX = ((9, 10, 11, 12), range(20, 24))  # 原图垂着的手臂所在位置


def _full() -> dict[tuple[int, int], str]:
    rows = sp.ITEMS["view-right"]["rows"]
    g = {(x, y): ch for y, row in enumerate(rows) for x, ch in enumerate(row) if ch in sp.PALETTE}
    x0 = min(x for x, _ in g)
    return {(x - x0, y): ch for (x, y), ch in g.items()}


def stand_side(pose: str = "type", lift: int = 0) -> sp.Sprite:
    g = _full()
    if pose == "type":
        xs, ys = ARM_BOX
        for y in ys:  # 去掉垂着的手臂，用衣服色补平
            for x in xs:
                if (x, y) in g:
                    g[(x, y)] = "b"
        g.update(_arm_type(lift))
    else:  # slump：头沉 1 行、眼皮压下，手臂保持原图垂着
        eyes_top = min(y for (x, y), c in g.items() if c == "w")
        g = {k: ("#" if c == "w" and k[1] == eyes_top else c) for k, c in g.items()}
        g = {(x, y + (1 if y <= 18 else 0)): c for (x, y), c in sorted(g.items(), key=lambda kv: kv[0][1])}
    cells = tuple((x, y, sp.PALETTE[c]) for (x, y), c in sorted(g.items(), key=lambda kv: (kv[0][1], kv[0][0])))
    return sp.Sprite(cells, GROUND_ROW, ANCHOR)


# ---------------------------------------------------------------- 验收图：侧面站立桌 + 精灵，8 倍
WALL, FLOOR, LINE = "#1b2240", "#141a33", "#2b3a66"
DESK, DESK_TOP, KEYS, KEYCAP, GLOW = "#2b3a66", "#3b4c80", "#9aa4c4", "#dfe6f7", "#dfeaff"
INK = "#18181b"
CX, FLOOR_Y = 34, 66


def wx(rx: float) -> int:
    return round(CX + (rx - ANCHOR) * 2)


def wy(row: float) -> int:
    return round(FLOOR_Y + (row - GROUND_ROW) * 2)


def scene(spr: sp.Sprite) -> Image.Image:
    img = Image.new("RGB", (104, 76), WALL)
    d = ImageDraw.Draw(img)
    d.rectangle([0, FLOOR_Y, 104, 76], fill=FLOOR)
    d.line([0, FLOOR_Y, 104, FLOOR_Y], fill=LINE)
    d.rectangle([wx(31), wy(5), wx(36), wy(20) - 1], fill=INK)  # 显示器侧面（屏幕朝左）
    d.rectangle([wx(31), wy(6), wx(31) + 1, wy(19)], fill=GLOW)
    d.rectangle([wx(33), wy(20), wx(34), wy(22) - 1], fill=INK)  # 支架
    d.rectangle([wx(31), wy(22) - 1, wx(37), wy(22)], fill=INK)  # 底座
    sp.draw(img, spr, CX, FLOOR_Y, 2)
    d.rectangle([wx(19), wy(22), wx(29), wy(23) - 1], fill=KEYS, outline=INK)  # 键盘（浅色键帽）
    for kx in range(wx(19) + 2, wx(29) - 1, 3):
        d.point((kx, wy(22)), fill=KEYCAP)
    d.rectangle([wx(19), wy(23), 104, wy(24) - 1], fill=DESK_TOP)  # 站立桌桌板
    d.rectangle([wx(19), wy(24) - 1, 104, wy(24) - 1], fill=DESK)
    d.rectangle([wx(20), wy(24), 104, FLOOR_Y - 1], fill=DESK, outline=INK)  # 实心桌柜（不像栏杆）
    d.rectangle([wx(20) + 1, wy(24), 104, wy(24)], fill="#34467a")  # 桌沿下的一道亮线
    d.line([wx(20) + 3, wy(25) + 1, wx(30), wy(25) + 1], fill=INK)  # 抽屉缝
    d.rectangle([wx(25) - 1, wy(25) + 3, wx(25) + 1, wy(25) + 3], fill="#56619a")  # 抽屉把手
    return img


def main() -> None:
    poses = (("打字 1", stand_side("type", 0)), ("打字 2", stand_side("type", 1)), ("泄气", stand_side("slump")))
    tiles = [scene(s).resize((832, 608), Image.NEAREST) for _, s in poses]
    sheet = Image.new("RGB", (832 * 3 + 20, 608), "#000000")
    for k, t in enumerate(tiles):
        sheet.paste(t, (k * 842, 0))
    out = HERE / "stand_side_check.png"
    sheet.save(out)
    for name, s in poses:
        ascii_print(name, s)
    print(out)


if __name__ == "__main__":
    main()
