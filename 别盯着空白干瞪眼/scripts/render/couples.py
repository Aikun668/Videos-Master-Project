"""情侣画 couple_frames（镜头 22 被取景框扫视，镜头 23 起作为墙面背景）。

两个模块共用，所以放在这里：
- s20_22 镜头 22：3×2 六幅，被取景框框住时才播自己的 2 帧循环，框走后停在 REST 那一帧。
- s23_25 镜头 23：同一面墙，只剩合伞那幅，停在 REST。

2026-12-18 用户要求：之前手画的迷你小人太粗糙，直接用现成素材——主角 IP（通用动作/视角与动作.json）
和女朋友 IP（素材库/Character/girlfriend/girlfriend动作.json，《和懂AI女生恋爱》那套），1 倍原尺寸放进画里；
画再放大一点，留出空间。六幅连起来是一段小故事：
约会（dance）→ 看电影（laugh）→ 吃火锅（cook）→ 吵架（fight）→ 冷战（backs）→ 和好、合撑一把伞（umbrella）。

GRID 是 s23_25 入口画面（镜头 1.0）里的屏幕坐标；合伞那幅中心仍在 (240, 132)。
"""

from __future__ import annotations

import json
from functools import lru_cache

from PIL import Image, ImageDraw

import sprites as sp
from core import BLUE, FRAME_BG, GOLD, INK, RED, WHITE

COUPLE_W, COUPLE_H = 64, 48
BORDER = 3
IN_W, IN_H = COUPLE_W - 2 * BORDER, COUPLE_H - 2 * BORDER  # 58×42
KINDS = ("fight", "backs", "laugh", "umbrella", "cook", "dance")
_GAP = 4
_X0, _Y0 = 240 - COUPLE_W // 2 - (COUPLE_W + _GAP), 132 - COUPLE_H // 2 - (COUPLE_H + _GAP)  # 合伞在第 2 行中间
GRID: dict[str, tuple[int, int]] = {
    "fight": (_X0, _Y0), "backs": (_X0 + COUPLE_W + _GAP, _Y0), "laugh": (_X0 + 2 * (COUPLE_W + _GAP), _Y0),
    "cook": (_X0, _Y0 + COUPLE_H + _GAP), "umbrella": (_X0 + COUPLE_W + _GAP, _Y0 + COUPLE_H + _GAP),
    "dance": (_X0 + 2 * (COUPLE_W + _GAP), _Y0 + COUPLE_H + _GAP),
}
REST: dict[str, int] = {"fight": 1, "backs": 0, "laugh": 1, "umbrella": 0, "cook": 0, "dance": 0}
PHASES = 2
STEP = 0.2  # 循环每帧时长（秒）

FLOOR = IN_H - 2  # 站着时脚底（精灵最下一行在 FLOOR - 1）
LX, RX = 19, 39  # 左边（主角）、右边（女朋友）的中线
GF_JSON = sp.ASSET_JSON.parents[1] / "girlfriend" / "girlfriend动作.json"


# ---------------------------------------------------------------- 素材里的两个 IP
@lru_cache(maxsize=1)
def _gf() -> tuple[dict[str, str], dict[str, dict]]:
    d = json.loads(GF_JSON.read_text(encoding="utf-8"))
    return d["palette"], {it["id"]: it for it in d["items"]}


@lru_cache(maxsize=None)
def she(view_id: str) -> sp.Sprite:
    """女朋友的静态视角，按她自己的调色板解析（格子和主角完全一致）。"""
    pal, items = _gf()
    rows = items[view_id]["rows"]
    cells = tuple((x, y, pal[ch]) for y, row in enumerate(rows) for x, ch in enumerate(row) if ch in pal)
    xs = [c[0] for c in cells]
    return sp.Sprite(cells, max(c[1] for c in cells) + 1, (min(xs) + max(xs) + 1) / 2)


def hero(view_id: str) -> sp.Sprite:
    return sp.view(view_id)


def _put(img: Image.Image, spr: sp.Sprite, cx: float, feet: float = FLOOR) -> None:
    """1 倍画精灵。侧面视角 anchor 是半格（19.5），sp.draw 的 round() 会把 .5 舍入到偶数，
    相邻两列落到同一像素、隔列空出竖条纹；所以先把 cx 对齐到 anchor 的小数部分，每格都落在整数像素上。"""
    sp.draw(img, spr, round(cx) + spr.anchor % 1, feet)


# ---------------------------------------------------------------- 小道具
def _heart(d: ImageDraw.ImageDraw, x: int, y: int, c: str = RED) -> None:
    """5×4 小红心，左上角 (x, y)。"""
    for dx, dy in ((0, 0), (1, 0), (3, 0), (4, 0), (0, 1), (1, 1), (2, 1), (3, 1), (4, 1),
                   (1, 2), (2, 2), (3, 2), (2, 3)):
        d.point((x + dx, y + dy), fill=c)


def _bands(d: ImageDraw.ImageDraw, cols: list[str]) -> None:
    n = len(cols)
    for i, c in enumerate(cols):
        d.rectangle([0, IN_H * i // n, IN_W, IN_H * (i + 1) // n - 1], fill=c)


def _anger(d: ImageDraw.ImageDraw, x: int, y: int) -> None:
    """头上的青筋：红色十字纹。"""
    for dx, dy in ((0, 0), (2, 0), (1, 1), (0, 2), (2, 2), (4, 1), (3, 2), (4, 3)):
        d.point((x + dx, y + dy), fill="#e02020")


# ---------------------------------------------------------------- 六个场景（内画 58×42）
def _dance(img: Image.Image, d: ImageDraw.ImageDraw, ph: int) -> None:
    """约会：夜里的串灯下面对面，女朋友开心得一跳一跳，中间冒小红心。"""
    _bands(d, ["#3a2a6a", "#4a3480", "#5c4294", "#7050a4"])
    d.ellipse([46, 2, 52, 8], fill="#fff2c0")
    d.ellipse([44, 1, 49, 6], fill="#3a2a6a")
    bulbs = ("#ffe078", "#ff8fb1", "#9cd4f5")
    for i, x in enumerate(range(1, 42, 4)):
        y = 3 + round(3 * (1 - ((x - 21) / 21) ** 2))
        d.point((x, y - 1), fill="#2a2050")
        d.rectangle([x, y, x + 1, y + 1], fill=bulbs[(i + ph) % 3])
    d.rectangle([0, FLOOR, IN_W, IN_H], fill="#2e2258")
    hop = ph % 2
    _put(img, hero("view-right"), LX - 2)  # 两人中间留 1 像素缝，红心在正中
    _put(img, she("view-left"), RX + 2, FLOOR - hop)
    _heart(d, 27, 11 - 2 * hop)


def _laugh(img: Image.Image, d: ImageDraw.ImageDraw, ph: int) -> None:
    """看电影：影厅里坐在一起看大银幕（背影），中间一桶爆米花，笑得肩膀一抖一抖。"""
    d.rectangle([0, 0, IN_W, IN_H], fill="#221c34")
    d.polygon([(0, 0), (IN_W, 0), (40, 15), (18, 15)], fill="#3a3458")
    d.rectangle([9, 2, 48, 13], fill="#cfe8ff")
    d.rectangle([9, 10, 48, 13], fill="#9ccf7a")
    d.ellipse([38, 3, 42, 7], fill="#ffe078")
    up = ph % 2
    _put(img, hero("view-back"), LX, IN_H + 4 - up)
    _put(img, she("view-back"), RX, IN_H + 3 + up)
    for x in range(0, IN_W, 9):  # 前面一排座椅靠背挡住下半身
        d.rectangle([x, 33, x + 7, IN_H], fill="#9a2a3a")
        d.rectangle([x, 33, x + 7, 33], fill="#c8465a")
    d.rectangle([26, 29, 32, IN_H - 1], fill=WHITE)
    for x in (27, 29, 31):
        d.line([(x, 29), (x, IN_H - 1)], fill=RED)
    d.rectangle([26, 27, 32, 28], fill="#ffe9a0")
    for x, y in ((27, 24), (30, 22)) if ph else ((28, 25), (31, 24)):
        d.point((x, y), fill="#ffe9a0")


def _cook(img: Image.Image, d: ImageDraw.ImageDraw, ph: int) -> None:
    """吃火锅：红灯笼、木桌、红白鸳鸯锅冒热气，两个人隔着锅对坐。"""
    d.rectangle([0, 0, IN_W, IN_H], fill="#f6e2c0")
    for lx in (5, 52):
        d.line([(lx, 0), (lx, 2)], fill=INK)
        d.ellipse([lx - 3, 2, lx + 3, 9], fill=RED)
        d.line([(lx - 2, 5), (lx + 2, 5)], fill=GOLD)
        d.line([(lx, 9), (lx, 11)], fill=GOLD)
    _put(img, hero("view-right-quarter"), LX - 5, IN_H)  # 抬高：脸露在桌面以上
    _put(img, she("view-left-quarter"), RX + 5, IN_H)
    d.rectangle([0, 33, IN_W, IN_H], fill="#a8743c")
    d.line([(0, 33), (IN_W, 33)], fill="#7a5028")
    d.ellipse([20, 27, 38, 35], fill=INK)
    d.pieslice([21, 28, 37, 34], 90, 270, fill="#e0402a")
    d.pieslice([21, 28, 37, 34], 270, 90, fill="#f2c440")
    d.line([(29, 28), (29, 34)], fill=INK)
    d.line([(17, 26), (23, 30)], fill="#7a5028")
    d.line([(41, 26), (35, 30)], fill="#7a5028")
    for x, y in ((24, 19), (29, 15), (34, 19)) if ph else ((25, 16), (29, 20), (33, 16)):
        d.rectangle([x, y, x, y + 3], fill=WHITE)
        d.point((x + 1, y + 1), fill=WHITE)


def _fight(img: Image.Image, d: ImageDraw.ImageDraw, ph: int) -> None:
    """吵架：面对面往前顶，头上冒青筋，中间一道闪电。"""
    _bands(d, ["#f6d0c8", "#f2c0b6", "#eeb0a4"])
    lean = ph % 2
    _put(img, hero("view-right"), LX - 1 + lean)
    _put(img, she("view-left"), RX + 1 - lean)
    bolt = ((31, 2), (27, 9), (30, 10), (27, 17), (33, 8), (30, 7), (32, 2))
    d.polygon(bolt, fill=WHITE if ph else GOLD, outline=INK)
    _anger(d, 6, 12)
    _anger(d, 48, 12)


def _backs(img: Image.Image, d: ImageDraw.ImageDraw, ph: int) -> None:
    """冷战：背对背各看一边，头顶一朵乌云在下雨。"""
    _bands(d, ["#c8c8d0", "#d4d4da", "#dedde1"])
    d.rectangle([0, FLOOR, IN_W, IN_H], fill="#b8b8c0")
    _put(img, hero("view-left"), LX - 2)
    _put(img, she("view-right"), RX + 2)
    cx = 29 + (1 if ph else -1)
    d.ellipse([cx - 11, 3, cx + 1, 10], fill="#7a7a84")
    d.ellipse([cx - 4, 1, cx + 10, 10], fill="#7a7a84")
    d.rectangle([cx - 10, 8, cx + 9, 10], fill="#6b6b73")
    for i, x in enumerate(range(cx - 8, cx + 9, 3)):
        y = 12 + (i + ph) % 2 * 2
        d.line([(x, y), (x, y + 1)], fill=BLUE)


def _umbrella(img: Image.Image, d: ImageDraw.ImageDraw, ph: int) -> None:
    """和好：雨里合撑一把红伞，靠在一起，伞面上一颗小白心。"""
    _bands(d, ["#9cc0dc", "#a8c8e0", "#b6d2e6"])
    drops = ((3, 5), (54, 7), (4, 20), (55, 22), (2, 31), (54, 33)) if ph == 0 else \
            ((3, 10), (54, 2), (4, 26), (55, 16), (2, 36), (54, 28))
    for x, y in drops:
        d.line([(x, y), (x, y + 2)], fill=BLUE)
    d.rectangle([0, FLOOR, IN_W, IN_H], fill="#8aa8c4")
    d.line([(3, FLOOR), (16, FLOOR)], fill="#c8dcec")
    d.line([(29, 15), (29, 30)], fill=INK)  # 伞柄（被两个人挡住大半）
    _put(img, hero("view-right-quarter"), LX)  # 靠在一起但不挡脸
    _put(img, she("view-left-quarter"), RX)
    d.pieslice([7, 1, 51, 31], 180, 360, fill=RED, outline=INK)
    for x in (18, 29, 40):
        d.line([(x, 3), (x + (x - 29) // 4, 15)], fill="#b8322a")
    d.line([(29, 0), (29, 1)], fill=INK)
    _heart(d, 27, 7 - (ph % 2), WHITE)


_DRAW = {"fight": _fight, "backs": _backs, "laugh": _laugh, "umbrella": _umbrella, "cook": _cook, "dance": _dance}


@lru_cache(maxsize=None)
def couple_pic(kind: str, phase: int = 0) -> Image.Image:
    """一幅 64×48 的情侣画（RGBA，墨框 + 暖木框 + 米色内衬）。"""
    img = Image.new("RGBA", (COUPLE_W, COUPLE_H), INK)
    d = ImageDraw.Draw(img)
    d.rectangle([1, 1, COUPLE_W - 2, COUPLE_H - 2], fill="#c8945a")
    d.rectangle([2, 2, COUPLE_W - 3, COUPLE_H - 3], fill=FRAME_BG)
    inner = Image.new("RGBA", (IN_W, IN_H), FRAME_BG)
    _DRAW[kind](inner, ImageDraw.Draw(inner), phase % PHASES)
    img.paste(inner, (BORDER, BORDER))
    return img


if __name__ == "__main__":
    from core import ROOT

    order = ("dance", "laugh", "cook", "fight", "backs", "umbrella")
    sheet = Image.new("RGB", (6 * (COUPLE_W + 4), 2 * (COUPLE_H + 4)), "#f8efdb")
    for i, k in enumerate(order):
        for ph in range(2):
            sheet.paste(couple_pic(k, ph), (i * (COUPLE_W + 4) + 2, ph * (COUPLE_H + 4) + 2))
    sheet = sheet.resize((sheet.width * 5, sheet.height * 5), Image.NEAREST)
    out = ROOT / "视频" / "输出" / "渲染" / "帧" / "couples_preview.png"
    sheet.save(out)
    print(out)
