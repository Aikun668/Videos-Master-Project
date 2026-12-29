"""全片共用的渲染基础：画布常量、缓动、镜头、"看"字取景框、人物绘制。

每个镜头模块（shots/sNN.py）只依赖这里和 props.py / gallery.py，不互相改对方的文件。
坐标一律是逻辑像素；世界图可以比 480×270 大（长墙、高墙），镜头在世界图上取景。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Sequence

from PIL import Image, ImageDraw

import sprites as sp

ROOT = Path(__file__).resolve().parents[2]
FPS = 30
W, H = 480, 270  # 逻辑画布
SCALE = 4
OUT_W, OUT_H = W * SCALE, H * SCALE  # 1920×1080
SUB_SAFE_Y = 236  # 逻辑 y ≥ 236 是字幕区，人物脚底和关键道具放在 y ≤ 230
FLOOR_Y = 214  # 房间地面线
FEET_Y = 228  # 人物脚底
HERO_S = 2  # 人物默认放大倍数

# ---------------------------------------------------------------- 调色板（分镜"调色板"一节）
INK = "#18181b"
WHITE = "#ffffff"
RED = "#f04438"
GOLD = "#ffe078"
ORANGE = "#f4a33e"
DARK_ORANGE = "#de813b"
GREY_LIGHT = "#dedde1"
GREY_MID = "#a6a5ae"
CLOTH = "#39393f"
SKY = "#9cd4f5"
WARM_WALL = "#f8efdb"
WOOD = "#d9c49a"
WOOD_LINE = "#b89f70"
FRAME_BG = "#fff8ea"
BLUE = "#3b6fd8"
GREEN = "#39b36b"
PINK = "#ff8fb1"
TEAL = "#2bb3a3"
PURPLE = "#8c6bd9"
FADED = "#6b6b73"
FADED_LIGHT = "#c4c4ca"
COLD_WALL = "#e9e7e1"
COLD_FLOOR = "#dcd9d1"
COLD_LINE = "#c9c5bb"


# ---------------------------------------------------------------- 缓动与插值
def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def ease_out(x: float) -> float:
    return 1 - (1 - clamp01(x)) ** 3


def ease_in(x: float) -> float:
    return clamp01(x) ** 3


def ease_in_out(x: float) -> float:
    x = clamp01(x)
    return 3 * x * x - 2 * x * x * x


def ease_out_expo(x: float) -> float:
    x = clamp01(x)
    return 1.0 if x >= 1 else 1 - 2 ** (-10 * x)


def linear(x: float) -> float:
    return clamp01(x)


EASES: dict[str, Callable[[float], float]] = {
    "inout": ease_in_out, "out": ease_out, "in": ease_in, "expo": ease_out_expo, "linear": linear,
}


def lerp(a: float, b: float, k: float) -> float:
    return a + (b - a) * k


def progress(t: float, t0: float, t1: float, ease: str = "linear") -> float:
    """t 在 [t0, t1] 里的进度，套缓动。"""
    return EASES[ease]((t - t0) / (t1 - t0)) if t1 > t0 else float(t >= t1)


def frame_index(t: float, t0: float) -> int:
    """从 t0 起的第几帧（30fps）。"""
    return int(math.floor((t - t0) * FPS + 1e-6))


# ---------------------------------------------------------------- 镜头
@dataclass(frozen=True)
class Key:
    """镜头关键帧：t 时刻镜头中心 (cx, cy)、放大倍数 zoom；ease 是从上一帧到这一帧的缓动。"""

    t: float
    cx: float
    cy: float
    zoom: float
    ease: str = "inout"


@dataclass(frozen=True)
class Camera:
    keys: tuple[Key, ...]
    shake: tuple[tuple[float, tuple[tuple[int, int], ...]], ...] = ()  # (起始时刻, 每帧偏移)

    def at(self, t: float) -> tuple[float, float, float]:
        ks = self.keys
        if t <= ks[0].t:
            cx, cy, z = ks[0].cx, ks[0].cy, ks[0].zoom
        elif t >= ks[-1].t:
            cx, cy, z = ks[-1].cx, ks[-1].cy, ks[-1].zoom
        else:
            for a, b in zip(ks, ks[1:]):
                if a.t <= t <= b.t:
                    k = progress(t, a.t, b.t, b.ease)
                    cx, cy, z = lerp(a.cx, b.cx, k), lerp(a.cy, b.cy, k), lerp(a.zoom, b.zoom, k)
                    break
        for t0, offs in self.shake:
            i = frame_index(t, t0)
            if 0 <= i < len(offs):
                cx, cy = cx + offs[i][0], cy + offs[i][1]
        return cx, cy, z


def camera(*keys: Key, shake: Sequence[tuple[float, Sequence[tuple[int, int]]]] = ()) -> Camera:
    return Camera(tuple(keys), tuple((t0, tuple(o)) for t0, o in shake))


SHAKE_HIT = ((3, -2), (-3, 2), (2, -1), (-1, 1))  # 重拍震屏（样片 53.21 用的就是这一组）


def shoot(world: Image.Image, cam: Camera, t: float) -> Image.Image:
    """在世界图上按镜头取景，最近邻放大到 1920×1080。取景框不会越出世界图。"""
    cx, cy, z = cam.at(t)
    vw, vh = W / z, H / z
    x0 = min(max(cx - vw / 2, 0), world.width - vw)
    y0 = min(max(cy - vh / 2, 0), world.height - vh)
    return world.resize((OUT_W, OUT_H), Image.NEAREST, box=(x0, y0, x0 + vw, y0 + vh))


def world_to_screen(cam: Camera, t: float, x: float, y: float, world_size: tuple[int, int]) -> tuple[float, float]:
    """世界坐标 → 逻辑屏幕坐标（0–480, 0–270），用于检查字幕区避让或画屏幕空间 UI。"""
    cx, cy, z = cam.at(t)
    vw, vh = W / z, H / z
    x0 = min(max(cx - vw / 2, 0), world_size[0] - vw)
    y0 = min(max(cy - vh / 2, 0), world_size[1] - vh)
    return (x - x0) * z, (y - y0) * z


def white_flash(frame: Image.Image, amount: float = 0.6) -> Image.Image:
    return Image.blend(frame, Image.new("RGB", frame.size, WHITE), amount)


# ---------------------------------------------------------------- "看"字签名：红色取景框
SLAM = 0.16  # 从 1.9 倍砸到 1.0 倍的时长；落定帧 = 字起点
EPS = 1e-6  # 帧时刻 i/FPS 的浮点误差，起步帧判断要留这点余量
Box = tuple[float, float, float, float]  # (x0, y0, x1, y1) 目标外接框，世界坐标


@dataclass(frozen=True)
class VFStop:
    """取景框的一个落点：t_land 落定（= 字起点），box 是目标外接框。

    lead：从上一个落点移过来、同时砸下的时长，默认 SLAM。扫视时可以用 3/FPS。
    weak：弱档，只从 1.4 倍砸下。
    """

    t_land: float
    box: Box
    lead: float = SLAM
    weak: bool = False


def viewfinder_state(t: float, stops: Sequence[VFStop], t_end: float | None = None) -> tuple[Box, float] | None:
    """返回 (当前框, 放大倍数)；倍数 >1 表示还在砸下。第一个落点之前、t_end 之后不显示。"""
    if not stops or t < stops[0].t_land - stops[0].lead - EPS or (t_end is not None and t >= t_end):
        return None
    box, since, stop = stops[0].box, t - (stops[0].t_land - stops[0].lead), stops[0]
    for prev, nxt in zip(stops, stops[1:]):
        start = nxt.t_land - nxt.lead
        if t < start - EPS:
            break
        k = ease_out((t - start) / nxt.lead)
        box = tuple(lerp(a, b, k) for a, b in zip(prev.box, nxt.box))  # type: ignore[assignment]
        since, stop = t - start, nxt
    top = 0.4 if stop.weak else 0.9
    return box, 1 + top * (1 - ease_out(since / stop.lead))


def draw_viewfinder(img: Image.Image, box: Box, scale: float = 1.0, color: str = RED, pad: int = 3, arm: int = 6) -> None:
    """四个 L 形角，2 像素粗。box 外扩 pad 像素后按 scale 放大。"""
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    hw, hh = ((x1 - x0) / 2 + pad) * scale, ((y1 - y0) / 2 + pad) * scale
    for sx in (-1, 1):
        for sy in (-1, 1):
            ax, ay = round(cx + sx * hw), round(cy + sy * hh)
            d.line([ax, ay, ax - sx * arm, ay], fill=color, width=2)
            d.line([ax, ay, ax, ay - sy * arm], fill=color, width=2)


def draw_viewfinder_track(img: Image.Image, t: float, stops: Sequence[VFStop], t_end: float | None = None,
                          gold_at: float | None = None) -> Box | None:
    """一步画出取景框轨迹；gold_at 起闪金色 0.4 秒（"看够了"那种定格）。返回当前框，方便人物视线跟随。"""
    st = viewfinder_state(t, stops, t_end)
    if st is None:
        return None
    box, s = st
    col = RED
    if gold_at is not None and gold_at <= t < gold_at + 0.4 and int((t - gold_at) * 10) % 2 == 0:
        col = GOLD
    draw_viewfinder(img, box, s, col)
    return box


def gaze_sprite(hero_x: float, target_x: float, dead_zone: float = 12) -> sp.Sprite:
    """人物背对镜头时的视线：取景框在右用 view-rear-quarter，在左用镜像，正前方用 view-back。"""
    if abs(target_x - hero_x) <= dead_zone:
        return sp.view("view-back")
    q = sp.view("view-rear-quarter")
    return q if target_x > hero_x else q.mirrored()


# ---------------------------------------------------------------- 人物
def draw_hero(img: Image.Image, spr: sp.Sprite, x: float, feet_y: float = FEET_Y, scale: int = HERO_S,
              lift: float = 0, shadow: str | None = WOOD_LINE) -> None:
    """画人物和接地影。lift > 0 表示离地（跳起），影子留在地上。"""
    if shadow:
        ImageDraw.Draw(img).rectangle([round(x) - 8 * scale, round(feet_y), round(x) + 8 * scale, round(feet_y) + 1], fill=shadow)
    sp.draw(img, spr, x, feet_y - lift, scale)


def hero_top(feet_y: float = FEET_Y, scale: int = HERO_S) -> float:
    """人物头顶的大致 y（素材高约 27 像素）。"""
    return feet_y - 27 * scale


def walk_cycle(t: float, t0: float) -> sp.Sprite:
    """正面走路循环（base-walk）。侧向走路用 sp.play_sequence('walk-right', ...) 或 sp.sequence。"""
    return sp.action("walk", t - t0)


# ---------------------------------------------------------------- 像素数字（计数牌、钟）
DIGITS = {
    "0": "111101101101111", "1": "010110010010111", "2": "111001111100111", "3": "111001111001111",
    "4": "101101111001001", "5": "111100111001111", "6": "111100111101111", "7": "111001010010010",
    "8": "111101111101111", "9": "111101111001111", "/": "001001010100100", ":": "000010000010000",
    "%": "101001010100101",
}


def draw_digits(img: Image.Image, text: str, x: int, y: int, color: str, px: int = 1) -> None:
    """3×5 像素数字，每字宽 4 格。"""
    d = ImageDraw.Draw(img)
    for ch in text:
        for i, b in enumerate(DIGITS.get(ch, "")):
            if b == "1":
                ox, oy = x + (i % 3) * px, y + (i // 3) * px
                d.rectangle([ox, oy, ox + px - 1, oy + px - 1], fill=color)
        x += 4 * px


def paste(img: Image.Image, part: Image.Image, x: float, y: float) -> None:
    """按整数像素贴 RGBA 图（带透明）。"""
    img.paste(part, (round(x), round(y)), part if part.mode == "RGBA" else None)


def scaled(part: Image.Image, s: int) -> Image.Image:
    return part if s == 1 else part.resize((part.width * s, part.height * s), Image.NEAREST)
