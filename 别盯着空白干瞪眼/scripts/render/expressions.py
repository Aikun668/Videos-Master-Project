"""正面表情精灵：hero_proud / hero_droop。

做法：以 view-front 的像素行为底，只改脸部（第 12–17 行、第 13–28 列）里已有的像素。
不平移、不变形、行长不变，外轮廓、地面线、锚点和 view-front 完全一致。
眼睛在第 12–15 行、第 17–19 / 23–25 列，嘴在第 16–17 行。

自查：python expressions.py  → 输出 视频/输出/渲染/帧/expr_check.png（10 倍放大对比）
"""

from __future__ import annotations

from functools import lru_cache

import sprites as sp

FACE_ROWS, FACE_COLS = range(12, 18), range(13, 29)
EYE_COLS = (17, 23)


def _set(c: dict, row: int, col: int, chars: str) -> None:
    for i, ch in enumerate(chars):
        c[(row, col + i)] = ch


def _proud(c: dict) -> None:
    """眼睛眯成弯线 ^ ^，保留脸红和张开的笑嘴。"""
    for col in EYE_COLS:
        for r in range(12, 16):
            _set(c, r, col, "yyy")
        _set(c, 13, col + 1, "#")
        _set(c, 14, col, "#")
        _set(c, 14, col + 2, "#")


def _droop(c: dict) -> None:
    """上眼皮压成黑线（半闭眼），去掉脸红，嘴变一道小横线。"""
    for col in EYE_COLS:
        _set(c, 12, col, "yyy")
        _set(c, 13, col, "###")
    for r in (15, 16):
        _set(c, r, 16, "y")
        _set(c, r, 26, "y")
    _set(c, 16, 19, "yyyyyy")
    _set(c, 17, 19, "y####y")


_EXPRS = {"hero_proud": _proud, "hero_droop": _droop}


def rows(name: str) -> list[str]:
    base = sp.ITEMS["view-front"]["rows"]
    before = {(r, x): ch for r, row in enumerate(base) for x, ch in enumerate(row)}
    cells = dict(before)
    _EXPRS[name](cells)
    for key, ch in cells.items():  # 把关：只能改脸部范围内已有的像素，颜色必须在调色板里
        if ch != before.get(key):
            r, x = key
            assert key in before and r in FACE_ROWS and x in FACE_COLS and ch in sp.PALETTE, (name, r, x, ch)
    out = ["".join(cells[(r, x)] for x in range(len(row))) for r, row in enumerate(base)]
    assert [len(a) for a in out] == [len(b) for b in base]
    return out


@lru_cache(maxsize=None)
def expression(name: str) -> sp.Sprite:
    spr = sp._from_rows(rows(name))
    ref = sp.view("view-front")
    assert (spr.ground, spr.anchor) == (ref.ground, ref.anchor), name
    return spr


if __name__ == "__main__":
    from PIL import Image, ImageDraw

    items = [("view-front", sp.view("view-front"))] + [(n, expression(n)) for n in _EXPRS]
    S = 10
    sheet = Image.new("RGB", (len(items) * (30 * S + 10) + 10, 28 * S + 30), "#f6ecd8")
    d = ImageDraw.Draw(sheet)
    for i, (n, s) in enumerate(items):
        ox = 10 + i * (30 * S + 10)
        for x, y, col in s.cells:
            d.rectangle([ox + x * S, 20 + y * S, ox + x * S + S - 1, 20 + y * S + S - 1], fill=col)
        d.text((ox, 4), n, fill="black")
    for n in _EXPRS:
        print(n)
        for r, row in enumerate(rows(n)):
            if 11 <= r <= 18:
                print(f"{r:2d} {row}")
    p = sp.ROOT / "视频" / "输出" / "渲染" / "帧" / "expr_check.png"
    sheet.save(p)
    print("saved", p)
