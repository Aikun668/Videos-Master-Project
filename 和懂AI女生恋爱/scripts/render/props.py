# -*- coding: utf-8 -*-
"""道具与特效的像素图（字符网格）和画法。ID 与分镜文档的素材总表一致。"""
from __future__ import annotations

from canvas import View, blit_rows, hex_rgb

OUTLINE = hex_rgb("#18181b")
WHITE = hex_rgb("#ffffff")
PINK = hex_rgb("#ff8fb1")
YELLOW = hex_rgb("#ffe078")
SCREEN = hex_rgb("#9cd4f5")
GRAY_D, GRAY_L = hex_rgb("#6b6b73"), hex_rgb("#c4c4ca")

# ---------------------------------------------------------------- fx_heart
HEART = (
    ".##.##.",
    "#qp#pp#",
    "#ppppp#",
    ".#ppp#.",
    "..#p#..",
    "...#...",
)
HEART_PAL = {"#": OUTLINE, "p": PINK, "q": WHITE}


def draw_heart(v: View, cx: float, cy: float, scale: float, alpha: float = 1.0) -> None:
    if scale > 0.05:
        blit_rows(v, HEART, HEART_PAL, cx, cy, alpha, scale, "c")


# ---------------------------------------------------------------- laptop
LAPTOP_FRONT = (       # 屏幕朝镜头
    ".#########.",
    ".#ddddddd#.",
    ".#dwddddd#.",
    ".#ddddddd#.",
    ".#ddddddd#.",
    ".#########.",
    "###########",
    "#sssssssss#",
    "###########",
)
LAPTOP_BACK = (        # 屏幕背向镜头（看到机盖）
    ".#########.",
    ".#sssssss#.",
    ".#sssssss#.",
    ".#sssqsss#.",
    ".#sssssss#.",
    ".#########.",
    "###########",
    "#sssssssss#",
    "###########",
)
LAPTOP_PAL = {"#": OUTLINE, "d": SCREEN, "w": WHITE, "s": hex_rgb("#a6a5ae"), "q": WHITE}


def draw_laptop(v: View, x: float, y: float, side: str = "front", glow: float = 0.0,
                pal: dict | None = None) -> None:
    rows = LAPTOP_FRONT if side == "front" else LAPTOP_BACK
    if glow > 0 and side == "front":
        v.rect(x - 1, y - 1, 13, 8, SCREEN, 0.18 * glow)
    blit_rows(v, rows, pal or LAPTOP_PAL, x, y)


# ---------------------------------------------------------------- 徽章
_ICONS = {
    "llm": (".w.w.w.", "wwwwwww", ".w...w.", "ww.w.ww", ".w...w.", "wwwwwww", ".w.w.w."),
    "git": ("ww...ww", "ww...ww", ".w..w..", ".w.w...", ".ww....", "ww.....", "ww....."),
    "agent": ("...w...", "..www..", "...w...", "..w.w..", ".w...w.", "www.www", ".w...w."),
    "cc": (".......", "w......", ".w.....", "..w....", ".w.....", "w..www.", "......."),
}
_BADGE_BG = {"llm": "#6c7bff", "git": "#26a641", "agent": "#2f9fd8", "cc": "#de813b"}
BADGE_ORDER = ("llm", "git", "agent", "cc")


def _badge_rows(icon: str, lit: bool) -> tuple[str, ...]:
    ic = _ICONS[icon]
    rows = [".#########.", "#ggggggggg#"]
    for r in ic:
        rows.append("#g" + (r.replace(".", "g") if lit else "g" * 7) + "g#")
    rows += ["#ggggggggg#", ".#########."]
    return tuple(rows)


def draw_badge(v: View, icon: str, cx: float, cy: float, lit: bool, scale: float = 1.0) -> None:
    if lit:
        pal = {"#": OUTLINE, "g": hex_rgb(_BADGE_BG[icon]), "w": WHITE}
    else:
        pal = {"#": hex_rgb("#4a4a52"), "g": hex_rgb("#8a8a92")}
    blit_rows(v, _badge_rows(icon, lit), pal, cx, cy, 1.0 if lit else 0.75, scale, "c")


# ---------------------------------------------------------------- 惊叹号、星星
BANG = ("###", "#r#", "#r#", "#r#", "###", "#r#", "###")
BANG_PAL = {"#": OUTLINE, "r": hex_rgb("#f04438")}

STAR = ("..#..", ".#y#.", "#yyy#", ".#y#.", "#.#.#")
STAR = (
    "...#...",
    "..#y#..",
    "##yyy##",
    "#yyyyy#",
    ".#yyy#.",
    "#y#.#y#",
    "##...##",
)
STAR_PAL = {"#": OUTLINE, "y": YELLOW}


def draw_bang(v: View, cx: float, cy: float, scale: float = 1.0) -> None:
    if scale > 0.05:
        blit_rows(v, BANG, BANG_PAL, cx, cy, 1.0, scale, "c")


def draw_star(v: View, cx: float, cy: float, scale: float = 1.0, alpha: float = 1.0) -> None:
    if scale > 0.05:
        blit_rows(v, STAR, STAR_PAL, cx, cy, alpha, scale, "c")


def draw_sparkle(v: View, x: float, y: float, alpha: float, color=WHITE) -> None:
    """十字形 2 像素闪点。"""
    v.rect(x - 0.5, y - 1.5, 1, 3, color, alpha)
    v.rect(x - 1.5, y - 0.5, 3, 1, color, alpha)


# ---------------------------------------------------------------- 3×5 像素字
FONT = {
    "0": ("###", "#.#", "#.#", "#.#", "###"), "1": (".#.", "##.", ".#.", ".#.", "###"),
    "2": ("###", "..#", "###", "#..", "###"), "3": ("###", "..#", "###", "..#", "###"),
    "4": ("#.#", "#.#", "###", "..#", "..#"), "5": ("###", "#..", "###", "..#", "###"),
    "6": ("###", "#..", "###", "#.#", "###"), "7": ("###", "..#", ".#.", ".#.", ".#."),
    "8": ("###", "#.#", "###", "#.#", "###"), "9": ("###", "#.#", "###", "..#", "###"),
    "$": (".##", "##.", ".#.", ".##", "##."), "?": ("###", "..#", ".##", "...", ".#."),
    ">": ("#..", ".#.", "..#", ".#.", "#.."), "_": ("...", "...", "...", "...", "###"),
    " ": ("..", "..", "..", "..", ".."),
    "A": (".#.", "#.#", "###", "#.#", "#.#"), "B": ("##.", "#.#", "##.", "#.#", "##."),
    "E": ("###", "#..", "##.", "#..", "###"), "O": (".#.", "#.#", "#.#", "#.#", ".#."),
    "P": ("##.", "#.#", "##.", "#..", "#.."), "R": ("##.", "#.#", "##.", "#.#", "#.#"),
    "N": ("#..#", "##.#", "#.##", "#..#", "#..#"),
    "W": ("#...#", "#...#", "#.#.#", "##.##", "#...#"),
    "H": ("#.#", "#.#", "###", "#.#", "#.#"), "C": (".##", "#..", "#..", "#..", ".##"),
}


def text_rows(s: str) -> tuple[str, ...]:
    rows = [""] * 5
    for i, ch in enumerate(s):
        g = FONT[ch]
        for k in range(5):
            rows[k] += ("." if i else "") + g[k]
    return tuple(rows)


def draw_text(v: View, s: str, x: float, y: float, color, scale: float = 1.0) -> None:
    blit_rows(v, text_rows(s), {"#": color}, x, y, 1.0, scale)


# ---------------------------------------------------------------- star_counter
def draw_star_counter(v: View, cx: float, y: float, value: int, pop: float = 1.0) -> None:
    """计数牌：深色底板，左边一颗星，右边两位数字。pop 是数字的放大倍数。"""
    w, h = 22, 11
    x = cx - w / 2
    v.rect(x - 1, y - 1, w + 2, h + 2, OUTLINE)
    v.rect(x, y, w, h, hex_rgb("#2b2340"))
    draw_star(v, x + 5.5, y + 5.5, 1.0)
    s = f"{value:d}"
    tw = len(s) * 4 - 1
    blit_rows(v, text_rows(s), {"#": YELLOW}, x + 15.5, y + 5.5, 1.0, pop, "c") if pop != 1.0 else \
        draw_text(v, s, x + 15.5 - tw / 2, y + 3, YELLOW)


# ---------------------------------------------------------------- 影院（灰色世界）
def draw_cinema_screen(v: View, x: float, y: float, w: float, h: float, flicker: float) -> None:
    v.rect(x - 1, y - 1, w + 2, h + 2, hex_rgb("#2e2e33"))
    base = 150 + 40 * flicker
    v.rect(x, y, w, h, (base, base, base + 4))
    # 银幕里的模糊人影（灰块），亮度跟着闪
    v.rect(x + w * 0.30, y + h * 0.35, w * 0.12, h * 0.55, (base - 45,) * 3)
    v.rect(x + w * 0.58, y + h * 0.42, w * 0.10, h * 0.48, (base - 45,) * 3)


SEAT_PAL = {"#": hex_rgb("#2e2e33"), "g": hex_rgb("#55555c"), "l": hex_rgb("#6b6b73")}
SEAT = (
    ".##############.",
    "#llllllllllllll#",
    "#gggggggggggggg#",
    "#gggggggggggggg#",
    "#gggggggggggggg#",
    "#gggggggggggggg#",
    "################",
)


def draw_seat(v: View, cx: float, top: float) -> None:
    blit_rows(v, SEAT, SEAT_PAL, cx - 8, top)


POPCORN = (
    ".w.ww.w.",
    "wwwwwwww",
    "#l#d#l##",
    ".#d#l#d#",
    ".#l#d#l#",
    ".#d#l#d#",
    "..######",
)
POPCORN_PAL = {"#": hex_rgb("#2e2e33"), "w": hex_rgb("#e4e4e8"), "l": GRAY_L, "d": GRAY_D}


def draw_popcorn(v: View, x: float, y: float) -> None:
    blit_rows(v, POPCORN, POPCORN_PAL, x, y)


# ---------------------------------------------------------------- 书桌（彩色世界）
def draw_desk(v: View, x0: float, x1: float, top: float, bottom: float) -> None:
    v.rect(x0 - 1, top - 1, x1 - x0 + 2, bottom - top + 2, OUTLINE)
    v.rect(x0, top, x1 - x0, 2, hex_rgb("#e0b07a"))
    v.rect(x0, top + 2, x1 - x0, bottom - top - 2, hex_rgb("#b9824f"))
    for x in range(int(x0) + 6, int(x1) - 2, 12):
        v.rect(x, top + 4, 7, 1, hex_rgb("#a06c3e"))
