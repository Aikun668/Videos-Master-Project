"""共用像素画：世界名画、有内容的小画、三张参考照片的像素重绘，以及画框。

2026-12-16 用户要求：墙上的作品不要色块和简笔符号，要观众一眼认得出的名画或有内容的画；
用户给的照片不能直接贴，只能像素重绘、保留特征、不画水印。

每幅画在固定的设计尺寸上手工摆像素（大多是 38×28，= 混挂墙画框的内画），
别的尺寸用 fit() 缩放再量化回少量颜色，保证还是一格一色的像素画。

用法：
  art(name, ph)            设计尺寸的原画（RGBA），ph 是小动画的帧号
  framed(name, w, h, style, ph)   带框成品，外尺寸 w×h
  wall_pic(w, h, seed)     背景墙上的小画（按种子从画库里挑），和 main_color(seed) 配套
  python paintings.py      导出 8 倍预览图到 视频/输出/渲染/帧/paintings_preview.png
"""

from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw

import photo_pixel
from core import DARK_ORANGE, FADED_LIGHT, FRAME_BG, GOLD, INK, WHITE

DW, DH = 38, 28  # 设计尺寸


def _canvas(bg: str, w: int = DW, h: int = DH) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGBA", (w, h), bg)
    return img, ImageDraw.Draw(img)


def _r(d: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int, c: str) -> None:
    d.rectangle([x0, y0, x1, y1], fill=c)


def _pts(d: ImageDraw.ImageDraw, pts, c: str) -> None:
    for p in pts:
        d.point(p, fill=c)


def _bands(d: ImageDraw.ImageDraw, x0: int, x1: int, y0: int, y1: int, cols: list[str]) -> None:
    """竖直分段渐变（像素画的色带）。"""
    n = len(cols)
    for i, c in enumerate(cols):
        a = y0 + (y1 - y0 + 1) * i // n
        b = y0 + (y1 - y0 + 1) * (i + 1) // n - 1
        if b >= a:
            _r(d, x0, a, x1, b, c)


# ================================================================ 世界名画
def mona(ph: int = 0) -> Image.Image:
    """蒙娜丽莎：雾绿远景、中分黑发、交叠的双手、微笑。ph 0/1/2 = 眼珠居中/偏左/偏右（会看人）。"""
    img, d = _canvas("#5f6e44")
    _bands(d, 0, 37, 0, 12, ["#c3cba2", "#b0bb8f", "#9eab7d", "#8c9a6b"])
    _r(d, 0, 10, 9, 11, "#a9b8ae")
    _r(d, 29, 9, 37, 10, "#a9b8ae")
    d.line([(0, 20), (6, 18)], fill="#7f8c58")
    d.line([(31, 19), (37, 21)], fill="#7f8c58")
    d.polygon([(9, 27), (12, 18), (15, 16), (23, 16), (26, 18), (29, 27)], fill="#2b2418")
    d.ellipse([13, 1, 25, 19], fill="#2e2014")
    d.ellipse([15, 3, 23, 15], fill="#e4bd7e")
    d.polygon([(16, 14), (22, 14), (24, 19), (14, 19)], fill="#ddb375")
    d.line([(13, 19), (25, 19)], fill="#2b2418")
    _r(d, 18, 3, 20, 4, "#2e2014")  # 中分
    s = (0, -1, 1)[ph % 3]
    _r(d, 16, 8, 18, 8, "#f2dcb0")
    _r(d, 19, 8, 21, 8, "#f2dcb0")
    _pts(d, [(17 + s, 8), (20 + s, 8)], INK)
    d.point((19, 10), fill="#b88a50")
    _pts(d, [(18, 12), (19, 12), (20, 12), (21, 11)], "#a8623e")
    _r(d, 12, 22, 15, 27, "#7a5426")
    _r(d, 23, 22, 26, 27, "#7a5426")
    _r(d, 15, 23, 23, 25, "#e4bd7e")
    d.line([(16, 24), (22, 24)], fill="#c79a5c")
    return img


def starry(ph: int = 0) -> Image.Image:
    """星月夜：深蓝漩涡天空、黄星、右上弯月、左边火焰状黑柏树、山下小村。ph 星星闪。"""
    img, d = _canvas("#1d3a86")
    for box, col in (([7, 5, 31, 17], "#4c74c9"), ([10, 7, 28, 15], "#8fb0e6"), ([1, 0, 21, 9], "#3a62b8"),
                     ([20, 9, 37, 19], "#3a62b8"), ([13, 9, 24, 13], "#c8d8f0")):
        d.arc(box, 160, 360, fill=col)
        d.arc(box, 0, 40, fill=col)
    for i, (x, y) in enumerate(((5, 4), (13, 2), (23, 3), (30, 11), (18, 7), (9, 12))):
        big = (i + ph) % 2 == 0
        r = 2 if big else 1
        d.ellipse([x - r - 1, y - r - 1, x + r + 1, y + r + 1], outline="#e8d870")
        d.ellipse([x - r + 1, y - r + 1, x + r - 1, y + r - 1], fill="#fff2a0")
        d.point((x, y), fill="#ffd84a")
    d.ellipse([29, 0, 37, 8], fill="#ffd84a")
    d.ellipse([28, -1, 34, 5], fill="#1d3a86")
    d.polygon([(0, 22), (9, 18), (20, 20), (37, 15), (37, 27), (0, 27)], fill="#25407a")
    d.polygon([(0, 25), (12, 22), (26, 23), (37, 20), (37, 27), (0, 27)], fill="#1a2f63")
    for x, y in ((14, 21), (19, 22), (24, 21), (29, 20), (33, 19)):
        _r(d, x, y, x + 3, y + 2, "#3b4b6a")
        d.point((x + 1, y + 1), fill="#ffd84a")
    d.line([(26, 16), (26, 21)], fill="#3b4b6a")
    d.polygon([(2, 27), (3, 17), (4, 10), (6, 3), (8, 10), (9, 17), (11, 27)], fill="#15201a")
    d.line([(6, 6), (5, 14), (7, 20), (6, 26)], fill="#2f4d2c")
    return img


def wave(ph: int = 0) -> Image.Image:
    """神奈川冲浪里：卷起的巨浪和白色浪爪、远处小小的富士山。ph 浪爪动一下。"""
    img, d = _canvas("#ece0c2")
    _r(d, 0, 0, 37, 3, "#ddd0b0")
    d.polygon([(0, 21), (10, 23), (20, 21), (37, 23), (37, 27), (0, 27)], fill="#1f3f6e")
    d.polygon([(22, 22), (27, 15), (32, 22)], fill="#2c4f86")
    d.polygon([(25, 18), (27, 15), (29, 18)], fill=WHITE)
    d.polygon([(0, 27), (0, 14), (3, 8), (8, 4), (14, 2), (19, 3), (23, 6), (21, 8), (18, 7), (16, 9),
               (17, 12), (20, 14), (14, 16), (10, 21), (8, 27)], fill="#1f3f6e")
    d.polygon([(2, 15), (5, 9), (10, 5), (15, 4), (19, 5), (16, 6), (12, 8), (9, 12), (6, 19)], fill="#4f7fb3")
    d.line([(3, 9), (6, 6), (10, 4), (14, 3), (18, 3), (21, 5), (23, 7)], fill=WHITE)
    o = ph % 2
    _pts(d, [(17, 8 + o), (19, 9 - o), (21, 9), (22, 8 + o), (15, 10), (18, 11 - o), (13, 9)], WHITE)
    d.polygon([(22, 27), (26, 23), (30, 22), (34, 24), (31, 25), (28, 25), (27, 27)], fill="#2c5a92")
    _pts(d, [(26, 23), (28, 22), (30, 22), (32, 23)], WHITE)
    d.line([(5, 22), (13, 20)], fill="#d8c090", width=1)
    d.line([(24, 25), (30, 26)], fill="#d8c090", width=1)
    return img


def scream(ph: int = 0) -> Image.Image:
    """呐喊：橙红漩涡天空、蓝色峡湾、斜桥栏杆、双手捂脸的骷髅脸人。ph 嘴张大。"""
    img, d = _canvas("#e86a2a")
    for y0, col in ((0, "#f0a040"), (3, "#e86a2a"), (6, "#d8482a"), (9, "#f0b04a"), (11, "#e07a3a")):
        for x in range(DW):
            yy = y0 + round(math.sin(x / 4 + y0))
            d.line([(x, yy), (x, yy + 2)], fill=col)
    d.polygon([(8, 13), (20, 12), (37, 13), (37, 20), (24, 19), (13, 17)], fill="#2b3d72")
    d.polygon([(0, 13), (8, 13), (13, 17), (6, 27), (0, 27)], fill="#4f6a3a")
    d.polygon([(0, 15), (4, 14), (37, 23), (37, 27), (28, 27)], fill="#9a6a3a")
    d.line([(0, 13), (37, 21)], fill="#5a3a1a")
    for x in range(2, 38, 5):
        d.line([(x, 13 + x * 8 // 37), (x, 15 + x * 8 // 37)], fill="#5a3a1a")
    _r(d, 3, 9, 4, 13, "#2a2430")
    _r(d, 6, 10, 7, 13, "#2a2430")
    d.polygon([(13, 27), (14, 22), (16, 19), (22, 19), (24, 22), (26, 27)], fill="#2c2a3a")
    d.ellipse([14, 8, 23, 20], fill="#e6d6a6")
    for x in (14, 22):
        _r(d, x, 12, x + 1, 18, "#d4c08a")
        d.line([(x - 1 if x == 14 else x + 2, 12), (x - 1 if x == 14 else x + 2, 18)], fill="#2c2a3a")
    _r(d, 16, 11, 17, 12, "#3a3020")
    _r(d, 20, 11, 21, 12, "#3a3020")
    d.ellipse([17, 14, 20, 18 + (ph % 2)], fill="#3a3020")
    return img


def pearl(ph: int = 0) -> Image.Image:
    """戴珍珠耳环的少女：黑底、蓝头巾 + 垂下的黄布、回眸、白珍珠。"""
    img, d = _canvas("#16140e")
    d.polygon([(8, 27), (12, 21), (18, 19), (26, 21), (30, 27)], fill="#b88f45")
    d.line([(12, 22), (18, 23)], fill="#f2ead8")
    d.ellipse([12, 6, 23, 21], fill="#f1d2a2")
    d.chord([18, 7, 25, 21], 270, 90, fill="#c99a68")
    _r(d, 16, 18, 21, 21, "#e2b884")
    d.ellipse([11, 2, 24, 11], fill="#2c5bb0")
    _r(d, 11, 7, 13, 11, "#2c5bb0")
    d.line([(13, 4), (19, 3)], fill="#6a96dc")
    d.ellipse([16, 0, 22, 4], fill="#e2c05a")
    d.polygon([(22, 6), (25, 7), (27, 17), (25, 19), (22, 12)], fill="#e2c05a")
    d.line([(24, 9), (25, 17)], fill="#b89838")
    _pts(d, [(14, 12), (18, 12)], INK)
    _pts(d, [(14, 11), (18, 11)], "#7a5a40")
    _r(d, 15, 17, 16, 17, "#c8564a")
    _r(d, 20, 18, 21, 19, "#dcdce6")
    d.point((20, 18), fill=WHITE)
    return img


def sunflowers(ph: int = 0) -> Image.Image:
    """向日葵：黄底、黄陶罐、一捧向日葵。"""
    img, d = _canvas("#e9c650")
    _r(d, 0, 22, 37, 27, "#cf9a34")
    d.line([(0, 22), (37, 22)], fill="#a87420")
    for x0, y0 in ((10, 8), (19, 5), (28, 8), (14, 13), (24, 13), (7, 15), (31, 15)):
        d.line([(x0, y0), (19, 18)], fill="#5a8a2a")
    d.polygon([(14, 26), (13, 20), (15, 17), (23, 17), (25, 20), (24, 26)], fill="#e4a832")
    d.line([(13, 21), (25, 21)], fill="#2a5aa8")
    for cx, cy, r in ((10, 8, 4), (19, 5, 4), (28, 8, 4), (14, 13, 3), (24, 13, 3), (7, 15, 3), (31, 15, 3)):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="#f5a81a", outline="#c8740e")
        q = max(1, r // 2)
        d.ellipse([cx - q, cy - q, cx + q, cy + q], fill="#6e4216")
    return img


def adam(ph: int = 0) -> Image.Image:
    """创造亚当：右上红袍里伸出的手、左下伸出的手，两根手指之间差一点点。"""
    img, d = _canvas("#cfd9e3")
    d.ellipse([2, 1, 14, 7], fill="#e4eaf0")
    d.ellipse([27, -2, 46, 22], fill="#b8463a")
    d.ellipse([31, 2, 44, 16], fill="#d0685a")
    d.polygon([(37, 7), (29, 9), (23, 11), (21, 12), (29, 13), (37, 13)], fill="#e9bd8f")
    d.line([(23, 13), (30, 13)], fill="#c48c5c")
    _r(d, 33, 6, 37, 14, "#ece6da")
    d.polygon([(0, 26), (0, 18), (6, 16), (12, 16), (16, 15), (17, 16), (12, 18), (6, 20), (2, 27)], fill="#e2b083")
    d.line([(3, 19), (11, 17)], fill="#b88458")
    d.polygon([(0, 27), (0, 22), (8, 21), (16, 24), (20, 27)], fill="#7c8a5a")
    d.point((19, 13 - (ph % 2) * 0), fill="#fff8e0")
    return img


def lilies(ph: int = 0) -> Image.Image:
    """睡莲·日本桥：绿荫、拱桥、池塘里的睡莲叶和粉白花。"""
    img, d = _canvas("#3b7a86")
    _r(d, 0, 0, 37, 9, "#4f8f4a")
    for x in range(0, 38, 3):
        _pts(d, [(x, (x * 7) % 9), (x + 1, (x * 5 + 3) % 9)], "#7ab85a")
        d.point((x + 2, (x * 3 + 5) % 9), fill="#2f6a3a")
    for x in range(1, 38, 4):
        d.line([(x, 10), (x, 27)], fill="#4f93a0" if x % 8 == 1 else "#5a6aa0")
    d.arc([1, 3, 36, 21], 195, 345, fill="#a8e07a")
    d.arc([1, 4, 36, 22], 195, 345, fill="#6aa84a")
    for x in range(6, 33, 4):
        yy = 12 - round(6 * math.sin(math.pi * (x - 1) / 35))
        d.line([(x, yy - 3), (x, yy)], fill="#8ccf6a")
    for cx, cy, w in ((5, 16, 4), (14, 19, 5), (26, 17, 4), (8, 23, 6), (21, 24, 6), (32, 22, 5)):
        d.ellipse([cx - w, cy - 1, cx + w, cy + 1], fill="#5aa84a")
        d.point((cx + 1, cy - 1), fill="#f2a0c4" if cx % 2 else WHITE)
    return img


# ================================================================ 有内容的小画
def cat(ph: int = 0) -> Image.Image:
    """窗台上晒太阳的橘猫。"""
    img, d = _canvas("#f3dcb0")
    _r(d, 3, 2, 18, 14, "#8a5a32")
    _r(d, 4, 3, 17, 13, "#9cd4f5")
    d.line([(10, 3), (10, 13)], fill="#8a5a32")
    d.line([(4, 8), (17, 8)], fill="#8a5a32")
    d.ellipse([13, 4, 16, 7], fill="#ffe078")
    d.polygon([(4, 14), (17, 14), (30, 27), (14, 27)], fill="#fbeacc")
    _r(d, 0, 22, 37, 27, "#b87c4a")
    d.ellipse([10, 15, 30, 25], fill="#f09a3a")
    for x in (14, 18, 22):
        d.line([(x, 16), (x + 1, 19)], fill="#c86a1a")
    d.ellipse([24, 13, 33, 22], fill="#f09a3a")
    d.polygon([(25, 15), (26, 11), (28, 14)], fill="#f09a3a")
    d.polygon([(30, 14), (32, 11), (33, 15)], fill="#f09a3a")
    _pts(d, [(27, 17), (28, 17), (30, 17), (31, 17)], INK)
    d.point((29, 19), fill="#e2607a")
    d.arc([5, 19, 14, 26], 90, 270, fill="#c86a1a")
    return img


def lighthouse(ph: int = 0) -> Image.Image:
    """夜里的灯塔：红白条纹塔身、黄色光束、礁石和浪。"""
    img, d = _canvas("#1c2a4e")
    _bands(d, 0, 37, 0, 18, ["#16224a", "#1c2a4e", "#26386a", "#34487e"])
    _pts(d, [(3, 3), (9, 1), (30, 4), (35, 2), (24, 1)], WHITE)
    side = ph % 2
    beam = [(17, 6), (0, 1 + 4 * side), (0, 9 + 4 * side)] if side else [(20, 6), (37, 2), (37, 10)]
    d.polygon(beam, fill="#f5e08a")
    _r(d, 0, 19, 37, 27, "#2b5a8e")
    for x in range(0, 38, 6):
        d.line([(x, 21 + (x // 6) % 2), (x + 3, 21 + (x // 6) % 2)], fill="#9cd4f5")
    d.polygon([(8, 27), (11, 20), (16, 18), (24, 18), (29, 21), (31, 27)], fill="#4a4a52")
    d.polygon([(15, 18), (16, 8), (21, 8), (22, 18)], fill=WHITE)
    for y in (10, 14):
        _r(d, 15, y, 22, y + 1, "#f04438")
    _r(d, 15, 4, 22, 7, INK)
    _r(d, 16, 5, 21, 7, "#ffe078")
    d.polygon([(15, 4), (18, 1), (22, 4)], fill="#f04438")
    return img


def sailboat(ph: int = 0) -> Image.Image:
    """夕阳下的帆船。"""
    img, d = _canvas("#f6a65a")
    _bands(d, 0, 37, 0, 17, ["#e86a8a", "#f08a6a", "#f6a65a", "#fbc66a"])
    d.pieslice([20, 10, 32, 22], 180, 360, fill="#ffe078")
    _bands(d, 0, 37, 17, 27, ["#3a5aa8", "#2f4a90", "#26407e"])
    for x in range(20, 33, 3):
        d.line([(x, 18 + (x % 2)), (x + 1, 18 + (x % 2))], fill="#ffe078")
    d.polygon([(6, 21), (20, 21), (17, 24), (9, 24)], fill="#3a2418")
    d.line([(13, 5), (13, 21)], fill=INK)
    d.polygon([(14, 5), (14, 20), (21, 20)], fill=WHITE)
    d.polygon([(12, 8), (12, 20), (6, 20)], fill="#f2ead8")
    _pts(d, [(4, 6), (6, 5), (8, 6), (27, 4), (29, 3), (31, 4)], "#5a3a4a")
    return img


def sakura(ph: int = 0) -> Image.Image:
    """樱花树和五重塔。"""
    img, d = _canvas("#cfe6f4")
    _r(d, 0, 22, 37, 27, "#9ccf7a")
    for i, y in enumerate(range(6, 22, 4)):
        w = 6 - i
        _r(d, 27 - w, y, 29 + w, y + 1, "#5a3a3a")
        _r(d, 26 - w + 2, y + 2, 30 + w - 2, y + 3, "#c8463a")
    d.line([(28, 2), (28, 6)], fill="#5a3a3a")
    d.line([(10, 27), (11, 18), (8, 12)], fill="#6a4232", width=2)
    d.line([(11, 18), (16, 13)], fill="#6a4232")
    for cx, cy, r in ((8, 9, 6), (15, 10, 5), (4, 15, 4), (17, 16, 4), (11, 5, 4)):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="#f6b6cc")
    _pts(d, [(6, 7), (12, 9), (15, 13), (3, 14), (10, 4), (18, 15)], "#fde2ec")
    _pts(d, [(9, 11), (14, 7), (5, 17), (16, 18)], "#e888a8")
    _pts(d, [(20, 24), (24, 21), (5, 25)], "#f6b6cc")
    return img


def city(ph: int = 0) -> Image.Image:
    """城市夜景：一排高楼的灯窗和月亮。"""
    img, d = _canvas("#24204a")
    _bands(d, 0, 37, 0, 27, ["#1a1838", "#24204a", "#3a2a5e", "#5a3a6e"])
    d.ellipse([28, 2, 34, 8], fill="#fff2c0")
    for x0, w, h in ((0, 6, 14), (6, 5, 20), (11, 7, 11), (18, 5, 23), (23, 7, 16), (30, 8, 12)):
        _r(d, x0, 27 - h, x0 + w - 1, 27, "#14122a")
        for yy in range(29 - h, 27, 3):
            for xx in range(x0 + 1, x0 + w - 1, 2):
                if (xx * 3 + yy * 5 + ph) % 4:
                    d.point((xx, yy), fill="#ffd84a")
    d.line([(20, 27 - 23), (20, 1)], fill="#14122a")
    d.point((20, 1), fill="#f04438")
    return img


def balloons(ph: int = 0) -> Image.Image:
    """蓝天里的热气球。"""
    img, d = _canvas("#8cc8f0")
    _bands(d, 0, 37, 0, 27, ["#6ab4ec", "#8cc8f0", "#aad8f4"])
    d.ellipse([22, 20, 37, 27], fill=WHITE)
    d.ellipse([0, 22, 12, 28], fill=WHITE)
    for cx, cy, r, a, b in ((12, 9, 7, "#f04438", "#ffe078"), (27, 7, 5, "#3b6fd8", WHITE), (31, 17, 3, "#39b36b", "#ffe078")):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=a)
        d.ellipse([cx - r // 3, cy - r, cx + r // 3, cy + r], fill=b)
        d.line([(cx - r + 2, cy + r - 1), (cx - 1, cy + r + 3)], fill=INK)
        d.line([(cx + r - 2, cy + r - 1), (cx + 1, cy + r + 3)], fill=INK)
        _r(d, cx - 1, cy + r + 3, cx + 1, cy + r + 4, "#8a5a32")
    return img


def whale(ph: int = 0) -> Image.Image:
    """大海里跃出水面的鲸鱼尾巴，溅起浪花。"""
    img, d = _canvas("#5aa8e0")
    _bands(d, 0, 37, 0, 13, ["#8ccff4", "#a8dcf6"])
    d.ellipse([3, 2, 12, 6], fill=WHITE)
    _bands(d, 0, 37, 14, 27, ["#2f6ab0", "#265a9a", "#1e4a84"])
    d.polygon([(17, 22), (19, 13), (16, 8), (11, 6), (15, 5), (20, 9), (22, 5), (27, 4), (23, 9), (22, 14), (24, 22)], fill="#26364e")
    d.line([(19, 13), (20, 21)], fill="#3c5272")
    _pts(d, [(14, 13), (13, 11), (26, 12), (27, 10), (12, 16), (28, 15), (16, 18), (25, 18)], WHITE)
    for x in range(0, 38, 5):
        d.line([(x, 16), (x + 2, 16)], fill="#8ccff4")
    d.ellipse([12, 20, 29, 24], outline=WHITE)
    return img


def astronaut(ph: int = 0) -> Image.Image:
    """太空里飘着的宇航员和一颗带环的行星。"""
    img, d = _canvas("#141432")
    _pts(d, [(2, 3), (9, 8), (16, 2), (33, 4), (36, 16), (4, 22), (12, 25), (30, 25), (24, 12)], WHITE)
    d.ellipse([24, 15, 36, 27], fill="#f4a33e")
    d.line([(24, 21), (36, 21)], fill="#de813b")
    d.arc([19, 18, 41, 25], 180, 360, fill="#ffe078")
    d.arc([19, 18, 41, 25], 0, 30, fill="#ffe078")
    d.ellipse([8, 6, 18, 15], fill=WHITE)
    d.ellipse([10, 8, 16, 13], fill="#3b6fd8")
    d.point((11, 9), fill="#9cd4f5")
    _r(d, 9, 14, 17, 21, WHITE)
    _r(d, 6, 14, 8, 18, WHITE)
    _r(d, 18, 13, 20, 16, WHITE)
    _r(d, 10, 22, 12, 24, WHITE)
    _r(d, 14, 22, 16, 25, WHITE)
    _r(d, 11, 16, 15, 18, "#c4c4ca")
    d.point((12, 17), fill="#f04438")
    return img


def fruit(ph: int = 0) -> Image.Image:
    """静物：桌布上一盘苹果、橙子和梨，旁边一只水罐。"""
    img, d = _canvas("#5a6a5e")
    _r(d, 0, 0, 37, 14, "#6e7e6a")
    d.polygon([(0, 16), (37, 15), (37, 27), (0, 27)], fill="#c9a46a")
    d.polygon([(4, 18), (14, 16), (24, 27), (2, 27)], fill="#f2ead8")
    d.polygon([(27, 16), (26, 8), (28, 5), (32, 5), (33, 8), (32, 16)], fill="#e8e0cc")
    d.line([(32, 7), (35, 9), (33, 12)], fill="#e8e0cc")
    d.line([(31, 6), (31, 15)], fill="#b8ae98")
    d.ellipse([8, 19, 26, 24], fill="#e8e0cc")
    for cx, cy, c in ((12, 18, "#d8382a"), (17, 17, "#f4a33e"), (22, 18, "#c8302a"), (15, 14, "#b8c84a"), (20, 14, "#d8382a")):
        d.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=c)
        d.point((cx - 1, cy - 1), fill="#fff2c0")
    d.line([(15, 12), (15, 11)], fill="#5a3a1a")
    return img


# ================================================================ 三张参考照片的像素重绘
def rocket(ph: int = 0) -> Image.Image:
    """火箭助推器被发射塔的机械臂夹住：银色箭体、侧面和底部的火、长长的尾焰、黑色塔架。
    ph 0 平常，1 尾焰更亮更长（金星贴上那一下），2 火苗抖一格。"""
    img, d = _canvas("#c9d3dc")
    _bands(d, 0, 37, 0, 27, ["#a9b8c8", "#b9c5d2", "#c9d3dc", "#d9d9d2", "#e6dcc8"])
    d.polygon([(9, 6), (7, 12), (5, 19), (6, 25), (9, 21), (10, 14)], fill="#8f8478")
    d.polygon([(8, 9), (6, 15), (6, 20), (8, 17)], fill="#a59a8c")
    long = ph == 1
    tail = 27 if long else 26
    d.polygon([(10, 20), (15, 20), (14, tail), (11, tail)], fill="#f6a23a")
    d.polygon([(11, 20), (14, 20), (13, tail), (12, tail)], fill="#fff2c0" if long else "#ffe7a0")
    d.line([(12, 21), (12, tail)], fill=WHITE)
    _r(d, 10, 2, 14, 18, "#c7c9cc")
    _r(d, 13, 2, 14, 18, "#96989e")
    _r(d, 10, 1, 14, 1, "#96989e")
    for x in (8, 15):
        _r(d, x, 2, x + 1, 3, INK)
    _r(d, 9, 18, 15, 19, "#5a5a62")
    j = 1 if ph == 2 else 0
    flame = "#ffd24a" if long else "#f08a24"
    d.polygon([(10, 13), (9, 10), (11, 11), (11, 7 - j), (13, 10), (14, 6 - j), (15, 10), (16, 9), (15, 13)], fill=flame)
    d.polygon([(11, 13), (12, 10), (13, 12), (14, 9), (14, 13)], fill="#ffe7a0")
    _r(d, 9, 19 - j, 15, 20, "#f6a23a")
    _r(d, 23, 4, 29, 27, "#26282c")
    for y in range(5, 27, 4):
        d.line([(23, y), (29, y + 4)], fill="#4a4e56")
        d.line([(29, y), (23, y + 4)], fill="#4a4e56")
    d.line([(26, 0), (26, 4)], fill="#26282c")
    _r(d, 25, 1, 27, 1, "#26282c")
    _r(d, 14, 12, 23, 14, "#26282c")
    for x in range(16, 23, 3):
        d.point((x, 13), fill="#4a4e56")
    _r(d, 8, 12, 10, 14, "#26282c")
    _r(d, 29, 18, 33, 21, "#26282c")
    return img


BB_W, BB_H = 89, 45  # 打篮球那张的设计尺寸 = s23_25 best_work 的内画


def basketball(ph: int = 0) -> Image.Image:
    """打篮球的男生：灰棕蘑菇头、黑高领毛衣、两条白背带、银项链、灰格纹裤，右手运一只橙色篮球。
    浅白墙，左下角一道浅蓝斜条。ph 1 = 球拍到低处（运球动画）。"""
    img, d = _canvas("#eceaf2", BB_W, BB_H)
    d.polygon([(0, 26), (0, 33), (19, 45), (30, 45)], fill="#9ed6ea")
    d.polygon([(0, 29), (0, 31), (24, 45), (27, 45)], fill="#b8e2f0")
    # 裤子
    d.polygon([(30, 33), (58, 33), (63, 45), (49, 45), (44, 38), (39, 45), (25, 45)], fill="#8e8a86")
    for x in range(28, 62, 4):
        d.line([(x, 34), (x - 1, 45)], fill="#7c7874")
    d.line([(29, 39), (61, 39)], fill="#7c7874")
    # 左臂（画面左）往左下甩
    d.polygon([(31, 20), (35, 22), (24, 33), (19, 36), (17, 34), (22, 29)], fill="#1c1c22")
    d.ellipse([14, 34, 19, 39], fill="#f0d2bc")
    # 毛衣
    d.polygon([(32, 19), (56, 19), (60, 33), (28, 33)], fill="#1c1c22")
    d.line([(34, 24), (34, 32)], fill="#2e2e38")
    d.line([(55, 24), (56, 32)], fill="#2e2e38")
    # 右臂（画面右）往右下运球
    by = 3 if ph % 2 else 0
    d.polygon([(54, 19), (58, 20), (69, 26 + by // 2), (72, 29 + by), (70, 31 + by), (64, 28), (55, 25)], fill="#1c1c22")
    d.ellipse([69, 27 + by, 74, 32 + by], fill="#f0d2bc")
    # 背带和项链
    d.line([(37, 19), (38, 33)], fill="#ecebdc", width=2)
    d.line([(51, 19), (50, 33)], fill="#ecebdc", width=2)
    d.line([(41, 18), (44, 25), (47, 18)], fill="#b8bcc4")
    # 高领和头
    _r(d, 40, 15, 48, 19, "#1c1c22")
    d.ellipse([38, 4, 50, 17], fill="#f2d6c0")
    _r(d, 37, 9, 38, 12, "#f2d6c0")
    _r(d, 50, 9, 51, 12, "#f2d6c0")
    d.ellipse([35, -2, 53, 12], fill="#5e5854")
    d.ellipse([36, -1, 52, 10], fill="#77716c")
    d.polygon([(36, 5), (37, 10), (39, 9), (41, 10), (43, 9), (45, 10), (47, 9), (49, 10), (51, 9), (52, 5)], fill="#77716c")
    _r(d, 35, 6, 37, 12, "#5e5854")
    _r(d, 51, 6, 53, 12, "#5e5854")
    d.line([(39, 1), (47, 0)], fill="#958f89")
    d.line([(38, 4), (42, 2)], fill="#958f89")
    d.line([(40, 11), (42, 11)], fill="#3a2a2a")
    d.line([(46, 11), (48, 11)], fill="#3a2a2a")
    d.point((44, 13), fill="#d8b4a0")
    d.line([(43, 15), (45, 15)], fill="#c07070")
    # 球
    cy = 34 + by * 2
    d.ellipse([67, cy - 6, 79, cy + 6], fill="#d8692e")
    d.arc([67, cy - 6, 79, cy + 6], 200, 260, fill="#f09050")
    d.line([(68, cy - 1), (78, cy + 1)], fill="#8a3a1a")
    d.arc([64, cy - 9, 76, cy + 3], 10, 80, fill="#8a3a1a")
    d.arc([70, cy - 3, 82, cy + 9], 190, 260, fill="#8a3a1a")
    # 运球的速度线
    for i in range(3):
        d.line([(81 + i * 2, cy - 4 + i * 3), (83 + i * 2, cy - 4 + i * 3)], fill="#c4c2cc")
    return img


SCARF_W, SCARF_H = 30, 22  # 红围巾男生的设计尺寸 = 镜头 18 举的卡片内画


def scarf_boy(ph: int = 0) -> Image.Image:
    """红围巾男生：灰砖墙、棕色蓬松刘海、大红围巾、深色外套、竖着一根食指。"""
    img, d = _canvas("#7d8a92", SCARF_W, SCARF_H)
    _r(d, 0, 0, 6, 21, "#4e5a62")
    for y in range(1, 22, 3):
        d.line([(20, y), (29, y)], fill="#6a7780")
    for y in range(2, 22, 6):
        d.point((25, y + 1), fill="#6a7780")
    d.polygon([(2, 21), (6, 17), (25, 17), (29, 21)], fill="#1f3a3a")
    d.ellipse([11, 2, 23, 15], fill="#f2d2b4")
    d.ellipse([8, -1, 26, 9], fill="#5e3e28")
    d.ellipse([9, 0, 25, 8], fill="#6b4a32")
    d.polygon([(10, 5), (12, 8), (14, 6), (17, 8), (20, 6), (23, 8), (25, 5)], fill="#6b4a32")
    _r(d, 9, 4, 10, 10, "#5e3e28")
    _r(d, 24, 4, 25, 10, "#5e3e28")
    d.line([(12, 2), (19, 1)], fill="#8c6a4a")
    _r(d, 15, 9, 16, 9, INK)
    _r(d, 20, 9, 21, 9, INK)
    _r(d, 17, 12, 19, 13, "#b05050")
    d.ellipse([7, 13, 27, 19], fill="#d8262a")
    d.line([(9, 16), (25, 16)], fill="#a81c20")
    d.polygon([(21, 16), (26, 16), (27, 21), (22, 21)], fill="#d8262a")
    d.line([(23, 17), (24, 21)], fill="#a81c20")
    _r(d, 10, 18, 14, 21, "#c02024")
    _r(d, 10, 14, 14, 17, "#f0c8a8")
    d.line([(11, 16), (13, 16)], fill="#d0a080")
    _r(d, 12, 7, 13, 13, "#f0c8a8")
    d.point((12, 7), fill="#e0b898")
    d.line([(14, 8), (14, 13)], fill="#d0a080")
    return img


ARTS = {
    "mona": mona, "starry": starry, "wave": wave, "scream": scream, "pearl": pearl, "sunflowers": sunflowers,
    "adam": adam, "lilies": lilies, "cat": cat, "lighthouse": lighthouse, "sailboat": sailboat, "sakura": sakura,
    "city": city, "balloons": balloons, "whale": whale, "astronaut": astronaut, "fruit": fruit, "rocket": rocket, "basketball": basketball, "scarf_boy": scarf_boy,
}
MASTERPIECES = ("mona", "starry", "wave", "scream", "pearl", "sunflowers", "adam", "lilies")
CONTENT = ("cat", "lighthouse", "sailboat", "sakura", "city", "balloons", "whale", "astronaut", "fruit")
# 背景墙上随机挑的画库（不含三张参考，它们只在指定位置出现）
POOL = MASTERPIECES + CONTENT


@lru_cache(maxsize=None)
def art(name: str, ph: int = 0) -> Image.Image:
    return ARTS[name](ph)


FOCUS = {"basketball": 0.64}  # 横向裁切的位置（0 左、0.5 居中、1 右）：篮球那张要把球留在画里


# 2026-12-18 用户要求：凡是有原图的都直接用原图转像素（photo_pixel），不再手画。
# 键是画库里的名字，值是 photo_pixel.SRC 里的名字。手画的 rocket/basketball/scarf_boy 留着备查，不再出画。
PHOTO = {
    "rocket": "rocket_launch", "basketball": "basketball_boy", "scarf_boy": "scarf_boy",
    "musk": "musk", "jensen": "jensen", "cook": "cook", "altman": "altman",
    "iphone18": "iphone18", "yellow_cartoon": "yellow_cartoon", "rocket_launch": "rocket_launch",
}
GPU_DIR = Path(__file__).parents[3] / "素材库" / "其他素材" / "摆件道具" / "H100显卡" / "风扇帧"
GPU_BG = "#26262c"


@lru_cache(maxsize=None)
def gpu(w: int, h: int, ph: int = 0) -> Image.Image:
    """显卡：素材库 H100 的风扇帧（22×16，6 帧一圈），按整数倍放大居中，深色底。ph 是风扇帧号。"""
    fan = Image.open(GPU_DIR / f"fan_{ph % 6}.png").convert("RGBA")
    s = max(1, min(w // fan.width, h // fan.height))
    fan = fan.resize((fan.width * s, fan.height * s), Image.NEAREST)
    img = Image.new("RGBA", (w, h), GPU_BG)
    img.alpha_composite(fan, ((w - fan.width) // 2, (h - fan.height) // 2))
    return img


@lru_cache(maxsize=None)
def fit(name: str, w: int, h: int, ph: int = 0) -> Image.Image:
    """缩放到 w×h：先居中裁成同样的长宽比，再缩放并量化回 20 色，保持一格一色。"""
    if name in PHOTO:  # 直接从原图按目标尺寸裁切转像素，不走两次缩放
        return photo_pixel.pixelate(PHOTO[name], w, h)
    if name == "gpu":
        return gpu(w, h, ph)
    src = art(name, ph)
    if src.size == (w, h):
        return src
    sw, sh = src.size
    if sw * h > sh * w:  # 原图更宽：左右裁
        cw = round(sh * w / h)
        x0 = round((sw - cw) * FOCUS.get(name, 0.5))
        box = (x0, 0, x0 + cw, sh)
    else:
        ch = round(sw * h / w)
        box = (0, (sh - ch) // 2, sw, (sh - ch) // 2 + ch)
    out = src.crop(box).convert("RGB").resize((w, h), Image.LANCZOS)
    out = out.quantize(colors=20, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    return out.convert("RGBA")


FRAME_STYLES = {
    # 由外到内每圈的颜色
    "gold": (INK, GOLD, DARK_ORANGE),
    "wood": (INK, "#a8743c", "#7a5028"),
    "dark": (INK, "#4a3a2e", "#2e241c"),
    "thin": (INK, FADED_LIGHT, FRAME_BG),
    "plain": (INK, FRAME_BG, FRAME_BG),
}


@lru_cache(maxsize=None)
def framed(name: str, w: int, h: int, style: str = "wood", ph: int = 0, rings: int = 3) -> Image.Image:
    """带框成品，外尺寸 w×h。gold 框的中间一圈加暗橙小点，像雕花。"""
    cols = FRAME_STYLES[style][:rings]
    img = Image.new("RGBA", (w, h), cols[0])
    d = ImageDraw.Draw(img)
    for i, c in enumerate(cols):
        d.rectangle([i, i, w - 1 - i, h - 1 - i], fill=c)
    if style == "gold" and rings >= 2:
        for x in range(2, w - 2, 3):
            d.point((x, 1), fill=DARK_ORANGE)
            d.point((x, h - 2), fill=DARK_ORANGE)
        for y in range(2, h - 2, 3):
            d.point((1, y), fill=DARK_ORANGE)
            d.point((w - 2, y), fill=DARK_ORANGE)
    n = len(cols)
    img.paste(fit(name, w - 2 * n, h - 2 * n, ph), (n, n))
    return img


def _pool_pick(seed: int) -> tuple[str, str]:
    name = POOL[(seed * 5 + 3) % len(POOL)]
    style = ("wood", "gold", "dark", "wood", "plain")[seed % 5]
    return name, style


@lru_cache(maxsize=None)
def wall_pic(w: int, h: int, seed: int) -> Image.Image:
    """背景墙上的一幅小画（2 圈框）。同一个种子永远是同一幅，跨镜头保持一致。"""
    name, style = _pool_pick(seed)
    return framed(name, w, h, style, 0, 2)


@lru_cache(maxsize=None)
def main_color(seed: int) -> str:
    """这幅画里最鲜艳的那种颜色（粒子用）。"""
    name, _ = _pool_pick(seed)
    q = art(name).convert("RGB").quantize(colors=6, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[:18]
    cols = [tuple(pal[i:i + 3]) for i in range(0, 18, 3)]
    r, g, b = max(cols, key=lambda c: max(c) - min(c))
    return f"#{r:02x}{g:02x}{b:02x}"


if __name__ == "__main__":
    from core import ROOT

    names = list(ARTS)
    cell_w, cell_h = 96, 80
    sheet = Image.new("RGB", (cell_w * 6, cell_h * 3), "#f8efdb")
    for i, n in enumerate(names):
        a = art(n)
        s = min((cell_w - 4) // a.width, (cell_h - 4) // a.height) or 1
        big = a.resize((a.width * s, a.height * s), Image.NEAREST)
        x, y = (i % 6) * cell_w, (i // 6) * cell_h
        sheet.paste(big, (x + (cell_w - big.width) // 2, y + (cell_h - big.height) // 2), big)
    sheet = sheet.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST)
    out = ROOT / "视频" / "输出" / "渲染" / "帧" / "paintings_preview.png"
    sheet.save(out)
    print(out)
