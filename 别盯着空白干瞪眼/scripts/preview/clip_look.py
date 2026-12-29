"""动态样片：42.00–57.24 秒（空白 → 访谈 → 买房 → 看个一百套 → 自然就懂了）。

验证三件事：人物跟着稿子动起来；"看"字卡点（取景框砸下 + 镜头推近）；
53.21 秒"看个一百套"的冲击（镜头猛拉开，一百套房子从中心炸开铺满整面墙）。

用法：python scripts/preview/clip_look.py
"""

from __future__ import annotations

import os
import math
import random
import subprocess
import sys
import wave
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guests  # noqa: E402
import sprites as sp  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
NARRATION = ROOT / "audio" / "别盯着空白干瞪眼.wav"
OUT = ROOT / "视频" / "输出" / "风格预览" / "样片_看个一百套_42-57s.mp4"
FONT_PATH = os.environ.get("VIDEO_FONT_SANS_BOLD", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc")

T0, T1, FPS = 42.00, 57.24, 30
W, H, OUT_W, OUT_H = 480, 270, 1920, 1080
INK = "#18181b"
RED = "#f04438"
GOLD = "#ffe078"

# 关键字时刻（逐字时间.json）
T_LOOK1 = 52.29  # 就先去「看」
T_LOOK2 = 53.21  # 「看」个一百套 —— 全段重拍
T_TAO = 53.97  # 一百「套」
T_LOOK3 = 55.00  # 「看」够了
T_DONG = 56.20  # 自然就「懂」了

SUBS = [
    (42.00, 46.90, "空白里没有任何参照，每个决定都没有依据，所以哪一步都不敢迈。"),
    (47.60, 50.18, "孙哥和邵艾伦的访谈聊到，"),
    (50.53, 52.83, "如果你想买房，就先去看，"),
    (53.13, 54.47, "看个一百套，"),
    (54.92, 56.74, "看够了，自然就懂了。"),
]

# ---------------------------------------------------------------- 缓动与插值
def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def ease_out(x: float) -> float:
    return 1 - (1 - clamp01(x)) ** 3


def ease_out_expo(x: float) -> float:
    x = clamp01(x)
    return 1.0 if x >= 1 else 1 - 2 ** (-10 * x)


def ease_in_out(x: float) -> float:
    x = clamp01(x)
    return 3 * x * x - 2 * x * x * x


def lerp(a: float, b: float, k: float) -> float:
    return a + (b - a) * k


# ---------------------------------------------------------------- 墙面网格
COLS, ROWS, GX, GY, CW, CH = 10, 10, 46, 8, 39, 20
HOME_CELL = (5, 4)  # 镜头里"第一套"房子所在格，拉开后它是一百套之一
DART_TARGETS = [  # "看个一百套"时取景框在墙上快速扫视
    (53.50, (2, 1)), (53.70, (8, 2)), (53.90, (1, 6)), (54.10, (7, 7)),
    (54.35, (3, 3)), (54.60, (9, 5)), (T_LOOK3, (6, 3)),
]
HOUSE_BODY = ["#f04438", "#f4a33e", "#9cd4f5", "#3b6fd8", "#39b36b", "#ffe078", "#ff8fb1", "#2bb3a3", "#ffffff", "#8c6bd9"]
HOUSE_ROOF = ["#18181b", "#39393f", "#de813b", "#b8322a", "#2a4fa8"]


def cell_xy(c: int, r: int) -> tuple[int, int]:
    return GX + c * CW, GY + r * CH


def make_house(rng: random.Random) -> Image.Image:
    img = Image.new("RGBA", (30, 16), INK)
    d = ImageDraw.Draw(img)
    d.rectangle([1, 1, 28, 14], fill="#fff8ea")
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
    d.line([1, 14, 28, 14], fill="#7fbf5a")
    return img


RNG = random.Random(7)
HOUSES = {(c, r): make_house(RNG) for r in range(ROWS) for c in range(COLS)}
_MAXD = max(math.hypot(c - HOME_CELL[0], r - HOME_CELL[1]) for c, r in HOUSES)
POP_T = {  # 从"第一套"向外炸开，0.3 秒铺满（和镜头拉开同步）
    k: T_LOOK2 - 1 / FPS + 0.30 * (math.hypot(k[0] - HOME_CELL[0], k[1] - HOME_CELL[1]) / _MAXD) ** 0.9
    for k in HOUSES
}
POP_T[HOME_CELL] = 51.17  # 「买」房：第一套先出现


# ---------------------------------------------------------------- 世界绘制
def draw_room(img: Image.Image, t: float) -> ImageDraw.ImageDraw:
    d = ImageDraw.Draw(img)
    warm = ease_out((t - T_LOOK2) / 0.6)  # 冷灰空白 → 暖色画廊
    wall = tuple(round(lerp(a, b, warm)) for a, b in zip((233, 231, 225), (248, 239, 219)))
    floor = tuple(round(lerp(a, b, warm)) for a, b in zip((220, 217, 209), (217, 196, 154)))
    d.rectangle([0, 0, W, 214], fill=wall)
    d.rectangle([0, 214, W, H], fill=floor)
    d.line([0, 214, W, 214], fill="#c9c5bb" if warm < 0.5 else "#b89f70")
    return d


def draw_canvas(d: ImageDraw.ImageDraw, t: float) -> None:
    """空白画布：53.21 之前在，一拉开就"化"成整面墙。"""
    if t >= T_LOOK2:
        return
    x0, y0, x1, y1 = 78, 14, 402, 200
    d.rectangle([x0 + 4, y0 + 4, x1 + 4, y1 + 4], fill="#d3d0c7")
    d.rectangle([x0 - 2, y0 - 2, x1 + 2, y1 + 2], fill=INK)
    d.rectangle([x0, y0, x1, y1], fill="#ffffff")
    for lx in (150, 330):
        d.rectangle([lx, y1 + 3, lx + 2, 220], fill=INK)
    if t < 47.68 and int(t * 2) % 2 == 0:  # 光标闪烁，空白里唯一的东西
        d.rectangle([239, 100, 240, 111], fill=INK)


CARD_POS, CARD_S = (110, 40), 2  # 通话卡片在画布上的位置（逻辑像素）与放大倍数
BUBBLE = (300, 10)  # 孙头顶对话气泡左上角
T_SUN, T_SHAO, T_TALK, T_LIAO, T_RU = 47.68, 48.44, 49.16, 49.64, 50.61


def draw_interview(img: Image.Image, t: float) -> None:
    """访谈：「孙」弹出右侧孙、「邵」弹出左侧邵；「访谈聊到」孙开口，气泡里冒出一栋小房子；「如」卡片收起。"""
    if not T_SUN <= t < T_RU + 0.25:
        return
    card = guests.call_card(
        t - T_SUN, (t - T_SHAO) if t >= T_SHAO else None,
        speaking=t >= T_TALK, talk_phase=int((t - T_TALK) / 0.12) if T_TALK <= t < 49.95 else 0,
    )
    card = card.resize((card.width * CARD_S, card.height * CARD_S), Image.NEAREST)
    drop = round(30 * ease_in_out((t - T_RU) / 0.25)) if t > T_RU else 0
    if t > T_RU:  # 收起：往下沉并逐渐透明
        alpha = card.getchannel("A").point(lambda v: round(v * (1 - clamp01((t - T_RU) / 0.25))))
        card.putalpha(alpha)
    img.paste(card, (CARD_POS[0], CARD_POS[1] + drop), card)
    d = ImageDraw.Draw(img)
    if T_TALK <= t < T_RU:  # 孙头顶的对话气泡
        bx, by = BUBBLE
        d.rectangle([bx, by, bx + 35, by + 23], fill=INK)
        d.rectangle([bx + 1, by + 1, bx + 34, by + 22], fill="#ffffff")
        d.polygon([(bx + 8, by + 23), (bx + 15, by + 23), (bx + 9, by + 29)], fill=INK)
        if t < T_LIAO:
            for i in range(3):
                if t >= T_TALK + 0.08 + i * 0.1:
                    d.rectangle([bx + 10 + i * 6, by + 11, bx + 11 + i * 6, by + 12], fill=INK)


def house_flight(t: float) -> tuple[float, float] | None:
    """「聊」字起房子在气泡里；「如」之后飞向画布中央，「买」字落定成为第一套。"""
    if t < T_LIAO or t >= POP_T[HOME_CELL]:
        return None
    bx, by = BUBBLE[0] + 3, BUBBLE[1] + 4
    if t < 50.75:
        return float(bx), float(by)
    hx, hy = cell_xy(*HOME_CELL)
    k = ease_in_out((t - 50.75) / (POP_T[HOME_CELL] - 50.75))
    arc = -18 * math.sin(math.pi * k)
    return lerp(bx, hx, k), lerp(by, hy, k) + arc


def draw_houses(img: Image.Image, t: float) -> None:
    fl = house_flight(t)
    if fl is not None:
        pop = 1 if t - T_LIAO < 3 / FPS else 0
        img.paste(HOUSES[HOME_CELL], (round(fl[0]), round(fl[1]) - pop), HOUSES[HOME_CELL])
    for (c, r), house in HOUSES.items():
        pt = POP_T[(c, r)]
        if t < pt:
            continue
        x, y = cell_xy(c, r)
        age = t - pt
        if age < 2 / FPS:  # 出现的头两帧：白块闪一下
            ImageDraw.Draw(img).rectangle([x - 1, y - 1, x + 30, y + 16], fill="#ffffff")
            continue
        bounce = -2 if age < 4 / FPS else 0
        img.paste(house, (x, y + bounce), house)


SLAM = 0.16  # 取景框砸下时长：从字前 0.16 秒起步，字起点落定


def viewfinder_cell(t: float) -> tuple[float, float, float] | None:
    """返回取景框的 (x, y, 砸下比例)；比例 >1 表示刚砸下还在回弹。"""
    if t < T_LOOK1 - SLAM:
        return None
    hx, hy = cell_xy(*HOME_CELL)
    px, py, since = float(hx), float(hy), t - (T_LOOK1 - SLAM)
    for tt, cell in DART_TARGETS:
        lead = SLAM if tt == T_LOOK3 else 3 / FPS
        if t < tt - lead:
            break
        nx, ny = cell_xy(*cell)
        k = ease_out((t - (tt - lead)) / lead)
        px, py = lerp(px, nx, k), lerp(py, ny, k)
        since = t - (tt - lead)
    slam = 1 + 0.9 * (1 - ease_out(since / SLAM))
    return px, py, slam


def draw_viewfinder(d: ImageDraw.ImageDraw, t: float) -> None:
    vf = viewfinder_cell(t)
    if vf is None:
        return
    x, y, s = vf
    cx, cy = x + 15, y + 8
    hw, hh = 18 * s, 11 * s
    col = GOLD if t >= T_LOOK3 and int((t - T_LOOK3) * 10) % 2 == 0 and t < T_LOOK3 + 0.4 else RED
    for sx in (-1, 1):
        for sy in (-1, 1):
            ax, ay = cx + sx * hw, cy + sy * hh
            d.line([ax, ay, ax - sx * 6, ay], fill=col, width=2)
            d.line([ax, ay, ax, ay - sy * 6], fill=col, width=2)


DIGITS = {
    "0": "111101101101111", "1": "010110010010111", "2": "111001111100111", "3": "111001111001111",
    "4": "101101111001001", "5": "111100111001111", "6": "111100111101111", "7": "111001010010010",
    "8": "111101111101111", "9": "111101111001111", "/": "001001010100100",
}


def draw_counter(frame: Image.Image, t: float) -> None:
    """屏幕左上角计数，001 → 100，在「套」字到 100；「懂」之后收起。"""
    if not T_LOOK2 <= t < T_DONG:
        return
    n = max(1, min(100, round(100 * clamp01((t - T_LOOK2) / (T_TAO - T_LOOK2)))))
    tile = Image.new("RGB", (36, 11), INK)
    d = ImageDraw.Draw(tile)
    flash = n == 100 and t < T_TAO + 0.6 and int(t * 8) % 2 == 1
    col = "#ffffff" if flash else GOLD
    x = 3
    for ch in f"{n:03d}/100":
        for i, b in enumerate(DIGITS[ch]):
            if b == "1":
                d.point((x + i % 3, 3 + i // 3), fill=col)
        x += 4
    pop = 1 + 0.3 * (1 - ease_out((t - T_TAO) / 0.15)) if t >= T_TAO else 1
    sc = round(6 * pop)
    frame.paste(tile.resize((36 * sc, 11 * sc), Image.NEAREST), (48, 40))


# ---------------------------------------------------------------- 人物
HERO_X, HERO_FEET, HERO_S = 240, 228, 2


def hero_sprite(t: float) -> tuple[sp.Sprite, float]:
    """按稿子挑姿态，返回 (精灵, 脚底竖直偏移)。"""
    if t < 42.70:
        return sp.action("idle", t - T0), 0
    if t < 43.05:  # 没有任何参照：左看
        return sp.view("view-left"), 0
    if t < 43.50:  # 右看
        return sp.view("view-right"), 0
    if t < 43.80:
        return sp.action("idle", t - T0), 0
    if t < 45.64:  # 每个决定都没有依据：思考
        return sp.action("think", t - 43.80), 0
    if t < 46.24:  # 哪一步：试着往前迈
        return sp.action("walk", t - 45.64), 3 * ease_out((t - 45.64) / 0.6)
    if t < 46.44:  # 不敢：缩回来
        return sp.view("view-front"), 3 * (1 - ease_out((t - 46.24) / 0.2))
    if t < 47.60:  # 迈：摇头
        return sp.action("shake", t - 46.44, loop=False), 0
    if t < T_LOOK2:  # 访谈：转身面向画布
        return sp.play_sequence("turn-back", t - 47.60), 0
    if t < T_LOOK3:  # 看个一百套：被吓一跳，头跟着取景框左右扫
        hop = -5 * math.sin(math.pi * clamp01((t - T_LOOK2) / 0.28))
        vf = viewfinder_cell(t)
        if t < 53.45 or vf is None:
            return sp.view("view-back"), hop
        quarter = sp.view("view-rear-quarter")
        return (quarter if vf[0] + 15 >= HERO_X else quarter.mirrored()), hop
    if t < T_DONG:
        return sp.view("view-back"), 0
    if t < T_DONG + 0.10:  # 懂：转回正面
        return sp.view("view-right-quarter"), -2
    return sp.action("nod", t - (T_DONG + 0.10), loop=False), 0


def draw_bulb(d: ImageDraw.ImageDraw, t: float) -> None:
    """「懂」：头顶亮起灯泡（2 倍像素），先白色光晕再放射短线。"""
    if t < T_DONG:
        return
    k = ease_out((t - T_DONG) / 0.15)
    cx, top = HERO_X, HERO_FEET - 23 * HERO_S - 30 + round(6 * (1 - k))
    d.ellipse([cx - 16, top - 8, cx + 16, top + 26], fill="#fffbe8")
    d.rectangle([cx - 8, top, cx + 8, top + 16], fill=INK)
    d.rectangle([cx - 6, top + 2, cx + 6, top + 14], fill=GOLD)
    d.rectangle([cx - 3, top + 4, cx - 1, top + 7], fill="#ffffff")
    d.rectangle([cx - 4, top + 17, cx + 4, top + 21], fill="#a6a5ae")
    d.rectangle([cx - 4, top + 19, cx + 4, top + 19], fill=INK)
    if t < T_DONG + 0.6:
        r = 20 + round(8 * ease_out((t - T_DONG) / 0.6))
        for dx, dy in ((0, -1), (0.7, -0.7), (-0.7, -0.7), (1, 0), (-1, 0)):
            ex, ey = round(cx + dx * r), round(top + 8 + dy * r)
            d.rectangle([ex - 1, ey - 1, ex + 1, ey + 1], fill="#f4a33e")


def draw_question(d: ImageDraw.ImageDraw, t: float) -> None:
    """「决」定：头顶冒问号，「哪」字收起。"""
    if not 44.08 <= t < 45.64:
        return
    pop = -3 if t < 44.08 + 3 / FPS else 0
    x, y = HERO_X + 22, HERO_FEET - 27 * HERO_S - 10 + pop
    for dx, dy in ((0, 0), (1, 0), (2, 0), (3, 1), (3, 2), (2, 3), (1, 4), (1, 5), (1, 7)):
        d.rectangle([x + dx * 2, y + dy * 2, x + dx * 2 + 1, y + dy * 2 + 1], fill=INK)


# ---------------------------------------------------------------- 镜头
@dataclass(frozen=True)
class Key:
    t: float
    cx: float
    cy: float
    zoom: float
    ease: str = "inout"


HOME_C = (cell_xy(*HOME_CELL)[0] + 15, cell_xy(*HOME_CELL)[1] + 8)
CAMERA = [
    Key(42.00, 240, 128, 1.00),
    Key(46.90, 240, 126, 1.08),
    Key(47.60, 240, 124, 1.08),
    Key(48.30, 240, 90, 1.70, "out"),  # 访谈：推进通话卡片，人物出画
    Key(T_RU, 244, 88, 1.76),
    Key(51.10, 242, 133, 1.00),  # 房子飞出：拉回全景，人物入画
    Key(T_LOOK1 - 0.24, 244, 130, 1.04),
    Key(T_LOOK1, HOME_C[0], HOME_C[1], 2.40, "out"),  # 看：字起点推到那一套
    Key(T_LOOK2 - 1 / FPS, HOME_C[0], HOME_C[1], 2.60),
    Key(T_LOOK2 + 0.20, 240, 135, 1.00, "expo"),  # 看个一百套：猛拉开
    Key(T_LOOK3 - 0.24, 240, 133, 1.04),
    Key(T_LOOK3, 268, 100, 1.30, "out"),  # 看够了：字起点推到最后那一套
    Key(T_DONG - 0.05, 262, 106, 1.32),
    Key(T_DONG + 0.35, 240, 150, 1.25, "out"),  # 懂：镜头回到人物
    Key(T1, 240, 150, 1.28),
]
EASES = {"inout": ease_in_out, "out": ease_out, "expo": ease_out_expo}


def camera(t: float) -> tuple[float, float, float]:
    for a, b in zip(CAMERA, CAMERA[1:]):
        if a.t <= t <= b.t:
            k = EASES[b.ease]((t - a.t) / (b.t - a.t))
            cx, cy, z = lerp(a.cx, b.cx, k), lerp(a.cy, b.cy, k), lerp(a.zoom, b.zoom, k)
            break
    else:
        cx, cy, z = CAMERA[-1].cx, CAMERA[-1].cy, CAMERA[-1].zoom
    shake = [(3, -2), (-3, 2), (2, -1), (-1, 1)]
    i = int((t - T_LOOK2) * FPS)
    if 0 <= i < len(shake):  # 一百套炸开那一下的震屏
        cx, cy = cx + shake[i][0], cy + shake[i][1]
    return cx, cy, z


def apply_camera(world: Image.Image, t: float) -> Image.Image:
    cx, cy, z = camera(t)
    vw, vh = W / z, H / z
    x0 = min(max(cx - vw / 2, 0), W - vw)
    y0 = min(max(cy - vh / 2, 0), H - vh)
    return world.resize((OUT_W, OUT_H), Image.NEAREST, box=(x0, y0, x0 + vw, y0 + vh))


# ---------------------------------------------------------------- 合成一帧
FONT = ImageFont.truetype(FONT_PATH, 46)


def render(t: float) -> Image.Image:
    world = Image.new("RGB", (W, H))
    d = draw_room(world, t)
    draw_canvas(d, t)
    draw_interview(world, t)
    draw_houses(world, t)
    draw_viewfinder(d, t)
    spr, dy = hero_sprite(t)
    shade = "#c9c5bb" if t < T_LOOK2 else "#c2a978"
    d.rectangle([HERO_X - 16, HERO_FEET, HERO_X + 16, HERO_FEET + 1], fill=shade)
    sp.draw(world, spr, HERO_X, HERO_FEET + dy, HERO_S)
    draw_question(d, t)
    draw_bulb(d, t)
    frame = apply_camera(world, t)
    draw_counter(frame, t)
    if T_LOOK2 <= t < T_LOOK2 + 1 / FPS:  # 重拍：白闪一帧
        frame = Image.blend(frame, Image.new("RGB", frame.size, "#ffffff"), 0.6)
    fd = ImageDraw.Draw(frame)
    for a, b, text in SUBS:
        if a <= t < b:
            tw = fd.textlength(text, font=FONT)
            fd.text(((OUT_W - tw) / 2, OUT_H - 112), text, font=FONT, fill="#ffffff", stroke_width=4, stroke_fill=INK)
    return frame


# ---------------------------------------------------------------- 音效（合成示意音色）
def synth_audio(path: Path) -> None:
    with wave.open(str(NARRATION), "rb") as wf:
        sr, width, ch = wf.getframerate(), wf.getsampwidth(), wf.getnchannels()
        wf.setpos(int(T0 * sr))
        raw = wf.readframes(int((T1 - T0) * sr))
    voice = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
    if ch == 2:
        voice = voice.reshape(-1, 2).mean(axis=1)
    mix = voice.copy()
    rng = np.random.default_rng(1)

    def add(at: float, sig: np.ndarray, gain_db: float) -> None:
        i = int((at - T0) * sr)
        j = min(len(mix), i + len(sig))
        if 0 <= i < len(mix):
            mix[i:j] += sig[: j - i] * 10 ** (gain_db / 20)

    def env(n: int, attack: float, decay: float) -> np.ndarray:
        x = np.arange(n) / sr
        return np.minimum(1, x / max(attack, 1e-4)) * np.exp(-x / decay)

    def shutter() -> np.ndarray:  # 快门：两声短促咔哒
        n = int(0.12 * sr)
        click = rng.standard_normal(n) * env(n, 0.001, 0.008)
        click[int(0.055 * sr):] += rng.standard_normal(n - int(0.055 * sr)) * env(n - int(0.055 * sr), 0.001, 0.01)
        return click * 0.6

    def boom() -> np.ndarray:  # 重拍：低频下沉 + 短混响噪声
        n = int(0.7 * sr)
        x = np.arange(n) / sr
        f = 110 * np.exp(-x * 4) + 45
        return 0.9 * np.sin(2 * np.pi * np.cumsum(f) / sr) * env(n, 0.002, 0.18) + 0.25 * rng.standard_normal(n) * env(n, 0.001, 0.05)

    def riser() -> np.ndarray:  # 重拍前 0.25 秒吸气
        n = int(0.25 * sr)
        return rng.standard_normal(n) * np.linspace(0, 1, n) ** 2 * 0.35

    def blip(freq: float, dur: float = 0.06) -> np.ndarray:
        n = int(dur * sr)
        x = np.arange(n) / sr
        return np.sign(np.sin(2 * np.pi * freq * x)) * env(n, 0.002, dur / 3) * 0.3

    def ding() -> np.ndarray:
        n = int(0.9 * sr)
        x = np.arange(n) / sr
        return (np.sin(2 * np.pi * 1318 * x) + 0.5 * np.sin(2 * np.pi * 1976 * x)) * env(n, 0.003, 0.3) * 0.35

    room = rng.standard_normal(int((T_LOOK2 - T0) * sr))
    room = np.convolve(room, np.ones(40) / 40, mode="same") * 0.02
    mix[: len(room)] += room  # 空白段：极轻的房间底噪
    add(44.08 - 1 / FPS, blip(660, 0.08), -16)  # 问号
    add(T_SUN - 1 / FPS, blip(587, 0.07), -16)  # 孙 上线
    add(T_SHAO - 1 / FPS, blip(523, 0.07), -16)  # 邵 上线
    add(T_LIAO - 1 / FPS, blip(784, 0.06), -18)  # 气泡里冒出房子
    add(51.17 - 1 / FPS, blip(880, 0.07), -14)  # 第一套房子落定
    add(T_LOOK1 - 1 / FPS, shutter(), -9)  # 看
    add(T_LOOK2 - 0.25, riser(), -16)
    add(T_LOOK2 - 1 / FPS, boom(), -6)  # 看个一百套
    add(T_LOOK2 - 1 / FPS, shutter(), -8)
    for k, (tt, _) in enumerate(DART_TARGETS[:-1]):
        add(tt - 1 / FPS, blip(988 + 60 * k, 0.04), -20)  # 扫视
    add(T_TAO - 1 / FPS, blip(1320, 0.1), -14)  # 计数到 100
    add(T_LOOK3 - 1 / FPS, shutter(), -10)  # 看够了
    add(T_DONG - 1 / FPS, ding(), -10)  # 懂
    pcm = (np.clip(mix, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(sr)
        out.writeframes(pcm.tobytes())


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    wav = OUT.with_suffix(".wav")
    synth_audio(wav)
    n = round((T1 - T0) * FPS)
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS), "-i", "-",
        "-i", str(wav), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16",
        "-c:a", "aac", "-b:a", "192k", "-shortest", str(OUT),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    stills = {48.0: "s1b_孙上线", 49.80: "s1c_访谈聊到", 50.95: "s1d_房子飞入", 44.5: "s1_思考", 52.40: "s2_看_推近", 53.30: "s3_一百套炸开", 54.20: "s4_扫视", 56.45: "s5_懂"}
    for i in range(n):
        t = T0 + i / FPS
        frame = render(t)
        proc.stdin.write(frame.tobytes())
        for st, name in stills.items():
            if abs(t - st) < 0.5 / FPS:
                frame.save(OUT.parent / f"样片帧_{name}.png")
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg 合成失败")
    wav.unlink()
    print(OUT)


if __name__ == "__main__":
    main()
