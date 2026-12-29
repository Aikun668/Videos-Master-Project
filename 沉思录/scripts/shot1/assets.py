# -*- coding: utf-8 -*-
"""分镜 1 道具像素：积木、积木箱、饼干、省略号气泡，以及影子监工的配色。

尺寸都以逻辑像素计，和 IP 人物同一套网格（成片里 1 逻辑像素 = 12 屏幕像素）。
人物可见高度约 23 格；积木 11×6，10 块叠起约 60 格，是人物的 2.6 倍。
"""
from __future__ import annotations

K = (0x18, 0x18, 0x1B)

# ---------------------------------------------------------------- 积木
BLOCK_W, BLOCK_H = 11, 6
BLOCK_PAL = {
    "#": K, "T": (0xF6, 0xD8, 0x92), "F": (0xE8, 0xB6, 0x5A),
    "S": (0xC2, 0x90, 0x3F), "I": (0x6B, 0x44, 0x24),
}
ICONS = {
    "alarm": (".III.", "I.I.I", ".III."),      # 闹钟
    "dumbbell": ("I...I", "IIIII", "I...I"),   # 哑铃
    "book": ("IIIII", "I.I.I", "IIIII"),       # 摊开的书
}
ICON_ORDER = ("alarm", "dumbbell", "book")    # block_01 = 闹钟，依次循环
CRACK_LINES = (
    ((4, 1), (5, 2), (4, 3), (5, 4)),          # 第一条裂纹
    ((7, 1), (8, 2), (7, 3)),                  # 第二条裂纹
)


def icon_of(index: int) -> str:
    """index 从 0 开始（block_01 → 0）。"""
    return ICON_ORDER[index % 3]


def block_rows(icon: str, crack: int = 0) -> tuple[str, ...]:
    g = [list("#" * 11), list("#" + "T" * 9 + "#")]
    g += [list("#" + "F" * 8 + "S" + "#") for _ in range(3)]
    g.append(list("#" * 11))
    for j, line in enumerate(ICONS[icon]):
        for i, c in enumerate(line):
            if c == "I":
                g[2 + j][3 + i] = "I"
    for line in CRACK_LINES[:crack]:
        for x, y in line:
            g[y][x] = "#"
    return tuple("".join(r) for r in g)


def rotate_cw(rows) -> tuple[str, ...]:
    h, w = len(rows), len(rows[0])
    return tuple("".join(rows[h - 1 - y][x] for y in range(h)) for x in range(w))


# ---------------------------------------------------------------- 积木箱（13×8，开口朝上）
# 先画后半（后沿 + 箱内暗部），再画竖插在箱里的积木，最后画前半（前沿 + 箱板）盖住积木下半截。
CRATE_W, CRATE_H = 13, 8
CRATE_PAL = {
    "#": K, "d": (0x3A, 0x26, 0x20), "L": (0xC0, 0x8A, 0x5A),
    "W": (0xA0, 0x6C, 0x44), "w": (0x86, 0x55, 0x32),
}
CRATE_BACK = ("#############", "#ddddddddddd#")
CRATE_FRONT = ("#############", "#LLLLLLLLLLL#", "#WWWWWWWWWWW#", "#wwwwwwwwwww#",
               "#WWWWWWWWWWW#", "#WWWWWWWWWWW#", "#wwwwwwwwwww#", "#############")


# ---------------------------------------------------------------- 饼干（5×4）
COOKIE_PAL = {"#": K, "c": (0xD8, 0xA0, 0x60), "d": (0x5B, 0x3A, 0x1E)}
COOKIE = (".###.", "#cdc#", "#dcc#", ".###.")
COOKIE_BITTEN = (".##..", "#cd#.", "#dcc#", ".###.")
CRUMB = (0xD8, 0xA0, 0x60)

# ---------------------------------------------------------------- 省略号气泡（11×6）
BUBBLE_PAL = {"#": K, "w": (0xF2, 0xEE, 0xE6)}


def bubble_rows(dots: int) -> tuple[str, ...]:
    mid = list("#wwwwwwwww#")
    for i, x in enumerate((3, 5, 7)):
        if i < dots:
            mid[x] = "#"
    return (".#########.", "#wwwwwwwww#", "".join(mid), "#wwwwwwwww#",
            ".##w######.", ".##........")


# ---------------------------------------------------------------- 影子监工
# 与 IP 同款轮廓，换成深灰紫；眼白稍亮，看得出它在盯着人。
BOSS_PAL = {
    "#": (0x1E, 0x16, 0x28), "h": (0x4B, 0x3C, 0x5E), "s": (0x3E, 0x31, 0x50),
    "y": (0x54, 0x43, 0x6B), "w": (0x9A, 0x86, 0xB8), "r": (0x54, 0x43, 0x6B),
    "o": (0x4A, 0x3A, 0x60), "a": (0x44, 0x35, 0x58), "b": (0x38, 0x2B, 0x48),
    "d": (0x54, 0x43, 0x6B),
}
WHIP_LASH = (0x2A, 0x1F, 0x33)
WHIP_HANDLE = (0x6B, 0x44, 0x24)
WHIP_TRAIL = (0xE8, 0xE0, 0xF0)

DUST = (0xC9, 0xBC, 0xB4)
SHADOW = (0x10, 0x0C, 0x14)
