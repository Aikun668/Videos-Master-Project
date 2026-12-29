"""镜头 5–7（14.44–25.99）：先做页面 → 先做后端 → 两边一起做，太复杂。

一张世界图 640×270（白色浏览器页面当舞台），三镜共用，镜头 5 倒塌的那堆在镜头 7 原样保留。
镜头 5（14.44–18.40）：hero 从左走进；「做」「示」「页」三块从上方依次砸下拼成页面；
  「功」甩到按钮近景，「功」「能」「还」三个按钮依次变问号；「布局」拉回，hero 推页面，三块错位；
  「排」18.12 整堆往右倒塌（重拍），hero 垂头。
镜头 6（18.40–22.95）：「先」镜头往右甩；「端」服务器砸下；「服务」LED 自上而下亮；
  插头线升起左右找插孔，「承」冒火花；「对不对」翻牌 ✓ ✗ ✓，每翻一下推近一点；
  「验证」快速旋转停在问号（重拍），hero 转过来摇头。
镜头 7（22.95–25.99）：「两」一口气拉远；hero 在那堆和服务器之间来回跑，越跑越快，拖出的线越来越多；
  「复」线团收紧围住人（重拍）；「杂」坐下，25.30 落地，停住。

入口状态（14.44，交给镜头 4）：白色页面舞台，镜头 (150, 186, 2.2)，hero 还在画面左外侧。
出口状态（25.99，硬切 s08_10）：远一点的中景 (376, 152, 1.28)，hero 坐在线团里，
  左边是倒掉的页面堆、右边是服务器——对应镜头 8 三块路牌的图标（页面 / 服务器 / 线团）。
字幕避让：有人的镜头都按 cy = 228 - 95 / zoom 取，人物脚底落在逻辑屏幕 y ≤ 230。
"""

from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw

import sprites as sp
from audio import Cue
from core import (Camera, FPS, GOLD, GREEN, GREY_MID, INK, RED, SHAKE_HIT, SKY, WHITE, Key, camera, clamp01, draw_hero,
                  ease_in, ease_in_out, ease_out, lerp, progress, shoot)

SPAN = (14.44, 25.99)
ONE = 1 / FPS


def snap(t: float) -> float:
    return round(t * FPS) / FPS


# ---------------------------------------------------------------- 字起点（transcripts/逐字时间.json）
T_ZUO5, T_SHI5, T_YE5 = 15.12, 15.56, 15.84
T_GONG, T_NENG, T_HAI = 16.32, 16.48, 16.64
T_BU, T_PAI = 17.32, 18.12
T_XIAN6, T_DUAN = 18.55, 19.19
T_FU, T_WU = 19.43, 19.63
T_MEI6, T_CHENG = 19.91, 20.63
T_DUI1, T_BU6, T_DUI2 = 21.63, 21.83, 21.99
T_YAN, T_ZHENG = 22.55, 22.71
T_LIANG, T_FU7, T_ZA = 23.07, 24.87, 25.03

LAND5 = tuple(snap(x) for x in (T_ZUO5, T_SHI5, T_YE5))  # 三块落定的帧
Q_T = tuple(snap(x) for x in (T_GONG, T_NENG, T_HAI))  # 按钮变问号
PUSH0, PUSH1 = snap(T_BU), snap(17.95)
FALL1 = snap(T_PAI)  # 倒塌落地
FALL0 = FALL1 - 5 * ONE
SERVER_T = snap(T_DUAN)
LED_T = tuple(snap(lerp(T_FU, T_WU, i / 2)) for i in range(3))
SPARK_T = snap(T_CHENG)
FLIP_T = tuple(snap(x) for x in (T_DUI1, T_BU6, T_DUI2))
SPIN0, SPIN1 = snap(T_YAN), snap(T_ZHENG)
TIGHT = snap(T_FU7)
SIT0 = snap(T_ZA)
SIT_RATE = 1.2  # 短腿版 sit：站姿 0.18 + 屈膝 0.18，第 3 帧「坐实」在 SIT0 + 0.30 ≈ 25.33 落地
SIT_LAND = SIT0 + (0.18 + 0.18) / SIT_RATE

STAMP_SHAKE = ((2, -1), (-2, 1), (1, 0))

# ---------------------------------------------------------------- 舞台
PW, PH = 640, 270
G = 228  # 地面（人物脚底、物件底边）
PAGE_X = 150
BTN = (80, 14)  # 按钮条（最下面）
BODY = (80, 38)  # 图片 + 文字
TITLE = (80, 10)  # 标题条（最上面）
SRV = (450, 172, 490, 228)  # 服务器机箱
SIGN_C = (470, 140)  # 翻牌中心
LINE_BLUE = "#4f9fdc"
LINE_GREY = "#7c7b86"
PAGE_LINE = "#7fb8e0"


def cam_cy(z: float) -> float:
    """人物脚底正好落在逻辑屏幕 y = 230 的镜头中心 y。"""
    return 228 - 95 / z


@lru_cache(maxsize=1)
def stage() -> Image.Image:
    img = Image.new("RGB", (PW, PH), WHITE)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, PW, 13], fill="#ececef")  # 浏览器标题栏
    for i, c in enumerate(("#ff6b5e", "#ffc24b", "#38c25a")):
        d.ellipse([6 + 8 * i, 4, 10 + 8 * i, 8], fill=c)
    d.rectangle([34, 2, 132, 13], fill=WHITE)  # 当前标签页
    d.line([34, 2, 132, 2], fill="#dcdce2")
    draw_tv(d, 39, 3, B_PINK)
    d.line([53, 8, 110, 8], fill=B_TXT)
    d.line([123, 6, 126, 9], fill=B_TXT)  # 关闭 ×
    d.line([126, 6, 123, 9], fill=B_TXT)
    d.rounded_rectangle([140, 3, 600, 11], 3, fill=WHITE, outline="#dcdce2")  # 地址栏
    d.rectangle([145, 6, 147, 8], fill=B_TXT)  # 小锁
    d.line([152, 7, 210, 7], fill="#61666d")
    d.rectangle([0, G, PW, PH], fill="#f4f4f6")  # 页面底部的浅灰地带
    d.line([0, G, PW, G], fill="#dcdce2")
    return img


# ---------------------------------------------------------------- 页面三块
# B站风配色
B_PINK, B_BLUE, B_GREY, B_TXT, B_LINE = "#fb7299", "#00aeec", "#f1f2f3", "#9499a0", "#e3e5e7"
COVERS = (("#7ec8f0", "#ffd36b"), ("#ffb3c7", "#8c6bd9"), ("#9be0b4", "#3b6fd8"),
          ("#ffcf9e", "#f04438"), ("#c9b8ff", "#2bb3a3"), ("#a8e6ff", "#fb7299"))


def draw_tv(d: ImageDraw.ImageDraw, x: int, y: int, c: str) -> None:
    """粉色小电视（10×9）。"""
    d.line([x + 2, y, x + 4, y + 2], fill=c)
    d.line([x + 7, y, x + 5, y + 2], fill=c)
    d.rounded_rectangle([x, y + 2, x + 9, y + 8], 2, outline=c)
    d.point([(x + 3, y + 5), (x + 6, y + 5)], fill=c)


@lru_cache(maxsize=None)
def block(kind: str, qmarks: int = 0) -> Image.Image:
    """B站首页三块：顶栏（小电视 + 搜索框 + 头像 + 投稿）、视频封面网格、分区标签按钮。"""
    w, h = {"btn": BTN, "body": BODY, "title": TITLE}[kind]
    part = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(part)
    d.rectangle([0, 0, w - 1, h - 1], fill=WHITE, outline=B_LINE)
    if kind == "title":
        draw_tv(d, 3, 1, B_PINK)
        d.rounded_rectangle([20, 2, 56, 7], 2, fill=B_GREY)
        d.ellipse([51, 3, 54, 6], outline=B_TXT)
        d.ellipse([60, 2, 65, 7], fill=B_BLUE)
        d.rounded_rectangle([68, 2, 77, 7], 2, fill=B_PINK)
    elif kind == "body":
        for r in range(2):
            for c in range(3):
                x0, y0 = 2 + 26 * c, 2 + 18 * r
                bg, fg = COVERS[3 * r + c]
                d.rectangle([x0, y0, x0 + 23, y0 + 11], fill=bg)
                d.ellipse([x0 + 4, y0 + 3, x0 + 10, y0 + 9], fill=fg)
                d.polygon([(x0 + 12, y0 + 11), (x0 + 17, y0 + 5), (x0 + 22, y0 + 11)], fill=fg)
                d.rectangle([x0 + 18, y0 + 9, x0 + 23, y0 + 11], fill="#4a4d55")  # 时长角标
                d.line([x0, y0 + 14, x0 + 20, y0 + 14], fill="#61666d")
                d.line([x0, y0 + 16, x0 + 11, y0 + 16], fill="#c9ccd0")
    else:
        for i, (col, hot) in enumerate(((B_PINK, True), (B_GREY, False), (B_GREY, False))):
            x0 = 3 + 26 * i
            d.rounded_rectangle([x0, 3, x0 + 21, h - 4], 3, fill=col)
            if i < qmarks:
                glyph(d, QM, x0 + 9, 4, 1, WHITE if hot else INK)
            else:
                d.line([x0 + 6, 7, x0 + 15, 7], fill=WHITE if hot else B_TXT)
    return part

QM = ("##.", "..#", ".#.", "...", ".#.")
CHECK = (".....#", "....#.", "#..#..", ".##...", "..#...")
CROSS = ("#...#", ".#.#.", "..#..", ".#.#.", "#...#")


def glyph(d: ImageDraw.ImageDraw, rows: tuple[str, ...], x: int, y: int, px: int, color: str) -> None:
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == "#":
                d.rectangle([x + i * px, y + j * px, x + i * px + px - 1, y + j * px + px - 1], fill=color)


def rot(dx: float, dy: float, deg: float) -> tuple[float, float]:
    """y 向下坐标系里视觉上逆时针转 deg 度（和 PIL rotate 一致）。"""
    a = math.radians(deg)
    return dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)


def put_block(img: Image.Image, part: Image.Image, ref: tuple[float, float], at: tuple[float, float],
              deg: float) -> None:
    """把 part 的局部点 ref 放到世界坐标 at，绕 part 中心转 deg 度。"""
    if abs(deg) < 0.5:
        img.paste(part, (round(at[0] - ref[0]), round(at[1] - ref[1])), part)
        return
    r = part.rotate(deg, Image.NEAREST, expand=True)
    ox, oy = rot(ref[0] - part.width / 2, ref[1] - part.height / 2, deg)
    img.paste(r, (round(at[0] - r.width / 2 - ox), round(at[1] - r.height / 2 - oy)), r)


# 倒塌后的那堆：按钮条原地；页面主体左下角搭在按钮条右上角、右下角着地；标题条顺着斜面躺在主体上
BODY_DEG = -math.degrees(math.asin(BTN[1] / BODY[0]))
HEAP_BTN = (PAGE_X + 2, G)  # 按钮条左下角
HEAP_BODY = (PAGE_X + 2 + BTN[0], G - BTN[1])  # 主体左下角
_tx, _ty = rot(12, -BODY[1], BODY_DEG)
HEAP_TITLE = (HEAP_BODY[0] + _tx, HEAP_BODY[1] + _ty)  # 标题条左下角
HEAP_RIGHT = (HEAP_BODY[0] + rot(BODY[0], 0, BODY_DEG)[0], G)  # 那堆的最右端


def slam_dy(t: float, land: float) -> float:
    """从上方 120 像素砸下，落定帧 = 字起点；落定那一帧下压 1 像素。"""
    if t < land - 0.16:
        return -999
    if t < land - 1e-6:
        return -120 * (1 - ease_in(progress(t, land - 0.16, land)))
    return 1 if t < land + ONE - 1e-6 else 0


def draw_dust(img: Image.Image, t: float, t0: float, xs: tuple[float, ...], y: float) -> None:
    age = t - t0
    if not 0 <= age < 0.30:
        return
    d = ImageDraw.Draw(img)
    k = age / 0.30
    for x in xs:
        for s in (-1, 1):
            for j in range(3):
                px = x + s * (2 + 10 * k + 3 * j)
                py = y - 1 - 4 * k * (1 + j * 0.5)
                if j < 3 - int(k * 3):
                    d.rectangle([px, py, px + 1, py + 1], fill="#d6d6dc")


def draw_page(img: Image.Image, t: float) -> None:
    q = sum(t >= x - 1e-6 for x in Q_T)
    parts = (block("btn", q), block("body"), block("title"))
    sizes = (BTN, BODY, TITLE)
    if t < FALL0:
        push = ease_in_out(progress(t, PUSH0 + 0.18, PUSH1))
        dxs = (1 * push, 4 * push, 8 * push)
        tops = (G - BTN[1], G - BTN[1] - BODY[1], G - BTN[1] - BODY[1] - TITLE[1])
        for k in range(3):
            dy = slam_dy(t, LAND5[k])
            if dy < -900:
                continue
            below = sum(1 for j in range(k + 1, 3) if 0 < slam_dy(t, LAND5[j]) < 2)  # 上面那块砸中时一起下压
            img.paste(parts[k], (round(PAGE_X + dxs[k]), round(tops[k] + dy + below)), parts[k])
        draw_dust(img, t, LAND5[0], (PAGE_X, PAGE_X + BTN[0]), G)
        return
    # 倒塌：从推歪的位置插值到那堆，ease-in，落地后 1 像素回弹
    k = ease_in(progress(t, FALL0, FALL1))
    bounce = -1 if FALL1 + ONE - 1e-6 <= t < FALL1 + 2 * ONE - 1e-6 else 0
    start = ((PAGE_X + 1, G), (PAGE_X + 4, G - BTN[1]), (PAGE_X + 8, G - BTN[1] - BODY[1]))
    end = (HEAP_BTN, HEAP_BODY, HEAP_TITLE)
    degs = (0, BODY_DEG * k, lerp(0, BODY_DEG, k))
    for j in range(3):
        x = lerp(start[j][0], end[j][0], k)
        y = lerp(start[j][1], end[j][1], k) + (bounce if j else 0)
        if j == 2:  # 标题条飞得最远，先往上抛一点
            y -= 10 * math.sin(math.pi * k)
        put_block(img, parts[j], (0, sizes[j][1]), (x, y), degs[j])
    draw_dust(img, t, FALL1, (HEAP_RIGHT[0] - 4, PAGE_X + BTN[0]), G)


# ---------------------------------------------------------------- 服务器、插头线、翻牌
@lru_cache(maxsize=None)
def server_img(leds: int) -> Image.Image:
    w, h = SRV[2] - SRV[0], SRV[3] - SRV[1]
    part = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(part)
    d.rectangle([0, 0, w - 1, h - 1], fill="#2f3240", outline=INK)
    d.rectangle([1, 1, w - 2, 3], fill="#4a4f62")
    for y in (9, 15, 21):
        d.rectangle([4, y, 24, y + 2], fill="#5b6072")
    for i in range(3):
        d.rectangle([30, 30 + 7 * i, 32, 32 + 7 * i], fill=GREEN if i < leds else "#20232c")
    for y in range(44, h - 3, 3):
        d.line([4, y, w - 5, y], fill="#3d4152")
    return part


def draw_server(img: Image.Image, t: float) -> None:
    dy = slam_dy(t, SERVER_T)
    if dy < -900:
        return
    leds = sum(t >= x - 1e-6 for x in LED_T)
    part = server_img(leds)
    img.paste(part, (SRV[0], round(SRV[1] + dy)), part)
    draw_dust(img, t, SERVER_T, (SRV[0], SRV[2]), G)


CABLE_ROOT = (SRV[0], 196)
PLUG_KEYS = ((snap(T_MEI6), 450, 196), (20.20, 430, 160), (20.42, 412, 156), (SPARK_T, 440, 150),
             (20.86, 416, 158), (21.10, 432, 164), (21.40, 436, 178))


def plug_pos(t: float) -> tuple[float, float] | None:
    ks = PLUG_KEYS
    if t < ks[0][0]:
        return None
    for a, b in zip(ks, ks[1:]):
        if t <= b[0]:
            k = ease_in_out(progress(t, a[0], b[0]))
            return lerp(a[1], b[1], k), lerp(a[2], b[2], k)
    return ks[-1][1], ks[-1][2]


def bezier(p0, c, p1, n: int = 24) -> list[tuple[float, float]]:
    return [((1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * c[0] + s * s * p1[0],
             (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * c[1] + s * s * p1[1]) for s in (i / n for i in range(n + 1))]


def draw_cable(img: Image.Image, t: float) -> None:
    p = plug_pos(t)
    if p is None:
        return
    d = ImageDraw.Draw(img)
    c = (CABLE_ROOT[0] - 4, max(p[1], CABLE_ROOT[1]) + 6)
    d.line(bezier(CABLE_ROOT, c, p), fill=INK, width=1)
    x, y = round(p[0]), round(p[1])
    d.rectangle([x - 3, y - 2, x + 1, y + 1], fill="#5b6072", outline=INK)
    d.line([x - 5, y - 1, x - 4, y - 1], fill=GREY_MID)
    d.line([x - 5, y + 1, x - 4, y + 1], fill=GREY_MID)
    if SPARK_T - 1e-6 <= t < SPARK_T + 2 * ONE - 1e-6:
        r = 4 if t < SPARK_T + ONE - 1e-6 else 7
        for i in range(8):
            a = i * math.pi / 4 + 0.3
            sx, sy = x - 5 + r * math.cos(a), y + r * math.sin(a)
            d.rectangle([sx, sy, sx + 1, sy + 1], fill=GOLD if i % 2 else RED)


SIGN_UP0, SIGN_UP1 = 21.28, 21.44


def sign_state(t: float) -> tuple[float, tuple[str, ...] | None]:
    """翻牌宽度系数（0–1）和牌面。翻牌 3 帧，牌面在中间那帧换。"""
    faces = (CHECK, CROSS, CHECK)
    if t >= SPIN0 - 1e-6:
        k = ease_out(progress(t, SPIN0, SPIN1))
        ang = k * 5 * math.pi  # 快速转 2.5 圈，停在正面
        half = int((ang + math.pi / 2) / math.pi)
        face = QM if t >= SPIN1 - 1e-6 or half >= 5 else (CROSS if half % 2 else CHECK)
        return abs(math.cos(ang)), face
    face, w = None, 1.0
    for e, f in zip(FLIP_T, faces):
        if t >= e - 1e-6:
            face = f
        elif t >= e - 2 * ONE - 1e-6:
            w = 0.5 if t < e - ONE - 1e-6 else 0.15
            face = f if t >= e - ONE - 1e-6 else face
    return w, face


def draw_sign(img: Image.Image, t: float) -> None:
    if t < SIGN_UP0:
        return
    rise = ease_out(progress(t, SIGN_UP0, SIGN_UP1))
    cx, cy = SIGN_C[0], lerp(SRV[1] - 2, SIGN_C[1], rise)
    d = ImageDraw.Draw(img)
    d.line([cx, cy + 8, cx, SRV[1] - 1], fill=INK)
    w, face = sign_state(t)
    hw = max(1, round(8 * w))
    d.rectangle([cx - hw, cy - 8, cx + hw - 1, cy + 7], fill=WHITE, outline=INK)
    if face is not None and w > 0.6:
        col = GREEN if face is CHECK else RED if face is CROSS else INK
        gw = len(face[0])
        glyph(d, face, round(cx - gw), round(cy - 5), 2, col)


# ---------------------------------------------------------------- 镜头 7：来回跑、拖线、收紧
A_SRV = (SRV[0], 200)
A_HEAP = (HEAP_RIGHT[0] - 8, 218)
X_L, X_R, X_MID = 338, 420, 380
TRIPS = ((23.35, 23.75, X_R, X_L), (23.75, 24.10, X_L, X_R), (24.10, 24.38, X_R, X_L), (24.38, 24.62, X_L, X_R))
SAGS = (-34, 8, -20, 2)  # 每条线的垂度不同，彼此交叉
STOP0, STOP1 = 24.62, 24.80
KNOT0 = 24.40  # 线团开始成形


def run_frame(t: float, t0: float, rightward: bool) -> sp.Sprite:
    seq = sp.sequence("walk-right" if rightward else "walk-left")
    return seq[int((t - t0) / 0.09) % len(seq)][0]


def hero7(t: float) -> tuple[sp.Sprite, float]:
    for t0, t1, xa, xb in TRIPS:
        if t0 <= t < t1:
            return run_frame(t, t0, xb > xa), lerp(xa, xb, progress(t, t0, t1, "inout"))
    if t < TRIPS[0][0]:
        return sp.view("view-left"), X_R
    if t < STOP1:
        return run_frame(t, STOP0, False), lerp(X_R, X_MID, progress(t, STOP0, STOP1, "out"))
    if t < SIT0:
        return sp.view("view-front"), X_MID
    return _short_sit((t - SIT0) * SIT_RATE), X_MID


SIT_JS = (Path(__file__).resolve().parents[4] / "素材库" / "Character" / "kun" / "分镜专用" / "沉思录" / "分镜01" / "分镜姿态.js")


@lru_cache(maxsize=1)
def _short_sit_frames() -> tuple[tuple[sp.Sprite, float], ...]:
    """分镜01「坐地（分镜短腿版）」：站姿 → 屈膝 → 坐实 → 坐地低头。"""
    txt = SIT_JS.read_text(encoding="utf-8")
    data = json.loads(txt[txt.index("{"):txt.rindex("}") + 1])
    seq = next(it for it in data["items"] if it["id"] == "derived-sit")
    return tuple((sp._from_rows(f["rows"]), f.get("ms", 180) / 1000) for f in seq["frames"])


def _short_sit(local_t: float) -> sp.Sprite:
    acc = 0.0
    frames = _short_sit_frames()
    for spr, dur in frames:
        acc += dur
        if local_t < acc:
            return spr
    return frames[-1][0]


def hand(t: float) -> tuple[float, float]:
    for t0, t1, xa, xb in TRIPS:
        if t0 <= t < t1:
            x = lerp(xa, xb, progress(t, t0, t1, "inout"))
            return x + (10 if xb > xa else -10), 204
    return X_MID, 204


def knot_center(t: float) -> tuple[float, float]:
    return X_MID, lerp(202, 214, ease_in_out(progress(t, SIT0, SIT_LAND)))


def draw_lines(img: Image.Image, t: float) -> None:
    d = ImageDraw.Draw(img)
    pull = ease_in(progress(t, STOP0, TIGHT))  # 控制点被拽向人
    kc = knot_center(t)
    for i, (t0, t1, xa, xb) in enumerate(TRIPS):
        if t < t0:
            break
        col = LINE_BLUE if i % 2 == 0 else LINE_GREY
        src = A_SRV if xa == X_R else A_HEAP
        if t < t1:  # 正在拖：一端连来源，一端在手里
            h = hand(t)
            d.line(bezier(src, ((src[0] + h[0]) / 2, max(src[1], h[1]) + 6), h), fill=col)
            continue
        c0 = ((A_SRV[0] + A_HEAP[0]) / 2 + 6 * i, 214 + SAGS[i])
        c = (lerp(c0[0], kc[0], pull), lerp(c0[1], kc[1], pull))
        d.line(bezier(A_HEAP, c, A_SRV), fill=col)


def draw_knot(img: Image.Image, t: float) -> None:
    """围着人的线圈：越缠越多，「复」猛地收紧 2 像素。"""
    if t < KNOT0:
        return
    d = ImageDraw.Draw(img)
    n = min(6, 1 + int((t - KNOT0) / 0.08))
    tight = 2 * ease_in(progress(t, TIGHT - 4 * ONE, TIGHT))
    loose = 6 * (1 - ease_out(progress(t, KNOT0, STOP1)))
    sit = ease_in_out(progress(t, SIT0, SIT_LAND))
    top = lerp(G - 46, G - 34, sit)  # 圈的范围：胸口到小腿，不出脚底
    bot = G - 6
    cx = X_MID
    for i in range(n):
        yy = lerp(top, bot, i / 5)
        rx = 16 + loose - tight - (i % 2)
        ry = 4 + (i % 2) - tight / 2
        a0 = 170 + 25 * i
        d.arc([cx - rx, yy - ry, cx + rx, yy + ry], a0, a0 + 300, fill=LINE_BLUE if i % 2 else LINE_GREY)


# ---------------------------------------------------------------- 人物
def sunk(s: sp.Sprite, n: int) -> sp.Sprite:
    """头往下沉 n 像素（第 16 行及以上）。"""
    if not n:
        return s
    return sp.Sprite(tuple((x, y + n, c) if y <= 16 else (x, y, c) for x, y, c in s.cells), s.ground, s.anchor)


WALK5 = (14.44, 15.10, -24, 118)
APPROACH = (PUSH0, PUSH0 + 0.18, 118, 137)
WALK6 = (19.25, 19.95, 300, 400)
SHAKE_HEAD = SPIN1 + ONE


def walk(t: float, seg: tuple[float, float, float, float]) -> tuple[sp.Sprite, float]:
    t0, t1, xa, xb = seg
    seq = sp.sequence("walk-right" if xb > xa else "walk-left")
    return seq[int((t - t0) / 0.18) % len(seq)][0], lerp(xa, xb, progress(t, t0, t1))


def hero(t: float) -> tuple[sp.Sprite, float]:
    right = sp.view("view-right")
    if t < WALK5[1]:
        return walk(t, WALK5)
    if t < APPROACH[0]:
        return right, WALK5[3]
    if t < APPROACH[1]:
        return walk(t, APPROACH)
    if t < FALL0:
        return right, APPROACH[3] + 4 * ease_in_out(progress(t, APPROACH[1], PUSH1))
    if t < WALK6[0]:
        return sunk(right, 2 if t >= FALL1 + 3 * ONE - 1e-6 else 0), APPROACH[3] + 4
    if t < WALK6[1]:
        return walk(t, WALK6)
    if t < SHAKE_HEAD:
        return right, WALK6[3]
    if t < 22.95:
        return sp.action("shake", t - SHAKE_HEAD, loop=False), WALK6[3]
    return hero7(t)


# ---------------------------------------------------------------- 开场骨架屏（B站首页加载中）
SK, SK_HI, SK_LINE = "#eceef0", "#f7f8f9", "#e3e5e7"
SK_COLS = tuple(PAGE_X + 92 * k for k in range(-1, 5))  # 卡片列，其中一格正好是页面落点
SK_ROWS = (G - 134, G - 62)  # 卡片上沿；下排落地
FADE0 = 14.70  # 推近途中其余骨架淡出


def sk_card(d: ImageDraw.ImageDraw, x: int, y: int, fill: str, parts: tuple[bool, bool, bool] = (True, True, True)) -> None:
    """一张骨架卡片，三段和页面三块同尺寸：parts = (按钮条, 主体, 标题条) 是否还画。"""
    btn, body, title = parts
    if title:
        d.rectangle([x, y, x + TITLE[0] - 1, y + TITLE[1] - 1], fill=WHITE, outline=SK_LINE)
        d.rectangle([x + 4, y + 3, x + 40, y + 6], fill=fill)
    yb = y + TITLE[1]
    if body:
        d.rectangle([x, yb, x + BODY[0] - 1, yb + BODY[1] - 1], fill=WHITE, outline=SK_LINE)
        d.rectangle([x + 3, yb + 3, x + 38, yb + BODY[1] - 4], fill=fill)
        for j, ln in enumerate((32, 26, 30)):
            d.rectangle([x + 43, yb + 8 + 9 * j, x + 43 + ln, yb + 9 + 9 * j], fill=fill)
    yn = yb + BODY[1]
    if btn:
        d.rectangle([x, yn, x + BTN[0] - 1, yn + BTN[1] - 1], fill=WHITE, outline=SK_LINE)
        for i in range(3):
            d.rounded_rectangle([x + 3 + 26 * i, yn + 3, x + 24 + 26 * i, yn + BTN[1] - 4], 3, fill=fill)


def draw_skeleton(img: Image.Image, t: float) -> None:
    """14.44–14.96 整页骨架 + 扫光；之后只剩页面落点那一格，砸中哪块换掉哪块。"""
    if t >= LAND5[2] - 0.16 - 1e-6:
        return
    keep = tuple(t < LAND5[k] - 0.16 - 1e-6 for k in range(3))  # 那一块开始往下砸时骨架消失
    if t >= OPEN_END - 1e-6:
        sk_card(ImageDraw.Draw(img), PAGE_X, SK_ROWS[1], SK, keep)
        return
    layer = img.copy()
    d = ImageDraw.Draw(layer)
    band = lerp(-80, PW + 80, progress(t, SPAN[0], OPEN_HOLD + 0.10))  # 扫光
    hi = lambda x0, x1: SK_HI if abs((x0 + x1) / 2 - band) < 46 else SK
    # 顶栏：大号小电视 + 搜索框 + 头像 / 投稿
    d.rectangle([20, 20, PW - 21, 36], fill=WHITE, outline=SK_LINE)
    big = Image.new("RGBA", (10, 9), (0, 0, 0, 0))
    draw_tv(ImageDraw.Draw(big), 0, 0, B_PINK)
    big = big.resize((20, 18), Image.NEAREST)
    layer.paste(big, (26, 19), big)
    d.rounded_rectangle([220, 24, 420, 32], 4, fill=hi(220, 420))
    d.ellipse([560, 22, 572, 34], fill=hi(560, 572))
    d.rounded_rectangle([580, 23, 612, 33], 4, fill=B_PINK)
    # 分区条
    for i in range(9):
        x0 = 26 + 64 * i
        d.rounded_rectangle([x0, 42, x0 + 48, 50], 4, fill=hi(x0, x0 + 48))
    # 横幅
    d.rectangle([SK_COLS[0], 56, SK_COLS[-1] + 79, 84], fill=hi(SK_COLS[0], SK_COLS[0] + 200))
    d.rectangle([SK_COLS[0] + 220, 56, SK_COLS[-1] + 79, 84], fill=hi(SK_COLS[0] + 220, SK_COLS[-1] + 79))
    for y in SK_ROWS:
        for x in SK_COLS:
            if (x, y) != (PAGE_X, SK_ROWS[1]):
                sk_card(d, x, y, hi(x, x + 80))
    fade = ease_in_out(progress(t, FADE0, OPEN_END))
    if fade > 0:
        layer = Image.blend(layer, img, fade)
    img.paste(layer)
    sk_card(ImageDraw.Draw(img), PAGE_X, SK_ROWS[1], hi(PAGE_X, PAGE_X + 80), keep)


# ---------------------------------------------------------------- 镜头
OPEN_HOLD, OPEN_END = 14.62, 14.96  # 全景停到 14.62，再推近


def open_push() -> tuple[Key, ...]:
    """每 2 帧一个关键帧：缩放和横移按 inout 走，镜头高度逐帧按 cam_cy 算，脚底全程不进字幕区。"""
    n = round((OPEN_END - OPEN_HOLD) * FPS / 2)
    keys = [Key(SPAN[0], 240, 135, 1.0)]
    for i in range(n + 1):
        k = ease_in_out(i / n)
        z = lerp(1.0, 2.2, k)
        keys.append(Key(lerp(OPEN_HOLD, OPEN_END, i / n), lerp(240, 150, k), max(135.0, cam_cy(z)), z, "linear"))
    return tuple(keys)


CAM = camera(
    *open_push(),  # 开场全景（整个 B站浏览器窗口）推近，赶上「做」砸下
    Key(15.96, 186, cam_cy(2.2), 2.2),
    Key(16.24, 190, 200, 3.0, "out"),  # 「功」甩到按钮近景
    Key(16.90, 194, 200, 3.0),
    Key(17.26, 200, cam_cy(1.8), 1.8, "out"),  # 「布局」拉回
    Key(18.46, 204, cam_cy(1.8), 1.8),
    Key(18.72, 466, cam_cy(1.9), 1.9, "out"),  # 「先」往右甩
    Key(FLIP_T[0] - 0.10, 466, cam_cy(1.9), 1.9),
    Key(FLIP_T[0], 469, cam_cy(2.0), 2.0, "out"),  # 每翻一下推近一点
    Key(FLIP_T[1], 472, cam_cy(2.1), 2.1, "out"),
    Key(FLIP_T[2], 476, cam_cy(2.2), 2.2, "out"),
    Key(22.95, 476, cam_cy(2.2), 2.2),
    Key(snap(T_LIANG) + 4 * ONE, 322, cam_cy(1.35), 1.35, "out"),  # 「两」一口气拉远
    Key(TIGHT, 368, cam_cy(1.6), 1.6),
    Key(SPAN[1], 370, cam_cy(1.64), 1.64),
    shake=(*((x, STAMP_SHAKE) for x in LAND5), (FALL1, SHAKE_HIT), (SERVER_T, STAMP_SHAKE),
           (SPARK_T, ((1, 0), (-1, 0))), (SPIN1, STAMP_SHAKE), (TIGHT, SHAKE_HIT), (SIT_LAND, ((0, 1), (0, -1)))),
)



class SubSafeCamera(Camera):
    """每帧把镜头中心 y 抬到 cam_cy(zoom) 以上（人物脚底不进字幕区），再叠震屏。"""

    def at(self, t: float) -> tuple[float, float, float]:
        cx, cy, z = Camera(self.keys).at(t)
        sx, sy, _ = Camera.at(self, t)
        dx, dy = sx - cx, sy - cy  # 震屏偏移
        return cx + dx, max(cy, cam_cy(z)) + dy, z


CAM = SubSafeCamera(CAM.keys, CAM.shake)

def frame(t: float) -> Image.Image:
    img = stage().copy()
    draw_skeleton(img, t)
    draw_page(img, t)
    draw_server(img, t)
    draw_cable(img, t)
    draw_sign(img, t)
    draw_lines(img, t)
    spr, x = hero(t)
    draw_hero(img, spr, x, G, shadow="#e2e2e8")
    draw_knot(img, t)
    return shoot(img, CAM, t)


# ---------------------------------------------------------------- 音效
def _steps() -> list[Cue]:
    out = [Cue(WALK5[0] + 0.18 * i, "sfx_click", -30, pitch=0.7) for i in range(3)]
    out += [Cue(WALK6[0] + 0.18 * i, "sfx_click", -30, pitch=0.7) for i in range(4)]
    for t0, t1, _, _ in TRIPS:
        n = max(2, round((t1 - t0) / 0.09 / 2))
        out += [Cue(t0 + (t1 - t0) * i / n, "sfx_click", -26, pitch=0.8) for i in range(n)]
    return out


CUES = [
    Cue(SPAN[0], "sfx_whoosh_in", -22),  # 推进页面
    Cue(LAND5[0] - ONE, "sfx_land", -22), Cue(LAND5[1] - ONE, "sfx_land", -20),
    Cue(LAND5[2] - ONE, "sfx_thud_soft", -16),  # 「做」「示」「页」逐块加重
    *(Cue(x, "sfx_dust", -28) for x in LAND5),
    Cue(16.06, "sfx_whoosh_in", -26),  # 甩到按钮
    *(Cue(x - ONE, "sfx_blip", -20, dur=0.05, pitch=p) for x, p in zip(Q_T, (1.0, 1.12, 1.26))),
    Cue(PUSH0 + 0.18, "sfx_strain", -24),  # 推页面
    Cue(FALL1 - ONE, "sfx_tumble", -14),  # 「排」倒塌，镜头 5 重拍
    Cue(FALL1 + 3 * ONE, "sfx_deflate", -26),  # 垂头
    Cue(18.50, "sfx_whoosh_in", -22),  # 「先」往右甩
    Cue(SERVER_T - ONE, "sfx_thud_soft", -16), Cue(SERVER_T, "sfx_dust", -26),
    *(Cue(x, "sfx_blip", -22, dur=0.04, pitch=p) for x, p in zip(LED_T, (1.2, 1.35, 1.5))),  # LED 依次亮
    Cue(snap(T_MEI6), "sfx_whoosh_up", -28),  # 插头线升起
    Cue(SPARK_T - ONE, "sfx_spark", -18),
    Cue(SIGN_UP0, "sfx_pop", -24),
    *(Cue(x - 2 * ONE, "sfx_flip", -22) for x in FLIP_T),
    Cue(SPIN0 - ONE, "sfx_card_shuffle", -24),
    Cue(SPIN1 - ONE, "sfx_flip", -16), Cue(SPIN1, "sfx_blip", -18, dur=0.12, pitch=0.6),  # 「证」镜头 6 重拍
    Cue(SHAKE_HEAD + 0.05, "sfx_cloth", -26),  # 摇头
    Cue(snap(T_LIANG) - ONE, "sfx_whoosh_out", -20),  # 「两」拉远
    *_steps(),
    Cue(TIGHT - ONE, "sfx_tangle", -14),  # 「复」线团收紧，镜头 7 重拍
    Cue(SIT_LAND - ONE, "sfx_land", -18),  # 坐下落地
    Cue(25.60, "sfx_puff", -24),  # 停一拍，叹气
]
