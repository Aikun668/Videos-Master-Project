"""镜头 1–4（0.00–14.44）：床上的想法 → 兴冲冲建文件夹 → 没有然后了 → 又想做个人网站。

两套场景：
- 镜头 1（0.00–5.23）：夜里的卧室侧视，世界图直接用 480×270（和最终画布同尺寸）。
  床横在画面下方偏右（占宽 55%），hero_lie_bed 头朝左。
- 镜头 2–4（5.23–14.44）：书桌侧视，世界图 620×270，显示器在右（占宽 55%）。
  镜头 3 沿用镜头 2 结束时的构图放大到 1.20 倍，镜头 4 拉回 1.00 倍，积灰文件夹保持连续。
躺姿精灵按 tmp_check/s01_04_redo/lie_bed.py 已验收的做法本地复刻；打字站姿按 s08_10.py 已验收的
stand()/_arm_type() 本地复刻（镜头模块之间不互相 import，按 CLAUDE.md 约定各模块自己拼）。

2026-12-19 用户确认两处修改：
1) ①段里这两组镜头不套用「深夜冷色」，改成温馨大学宿舍调性——暖木色墙地、焦糖色床品、暖光灯串、
   软木板/海报/书/绿植这类宿舍杂物感；颜色沿用全片美术表里本来就给①段以外用的暖墙 #f8efdb、
   木地板 #d9c49a，算是跟后面③段「房子」的暖色提前打个呼应。卧室墙上另外挂一幅矮调木框的小画像，
   是 hero 自己的半身像（和 s30_32.py 画廊里那张「自画像」同一个构图：浅蓝底+头后暖光），
   边框刻意做得不显眼，不用金框。
2) 原来「坐进椅子打字」那版腿伸得太长、做不像，直接改成人物站着在矮凳上打字（复刻 s08_10.py 的
   stand("type")，脚踩的高度 ground=27 和原来 sit_side 的 SEAT_ROW 完全一致，不用重新对表），
   椅子本身也从带靠背、气压杆、轮子的办公椅换成矮凳（没有靠背），搭配的外套改挂在墙上挂钩。

入口（0.00，全片开头）：黑场淡入夜色。
出口（14.44，硬切 s05_07）：白色浏览器页面铺满屏幕——连续性不要求（接头状态.md 已标注：设计如此，硬切进全屏浏览器，不是连续机位）。
字幕避让：人物/关键道具落在逻辑屏幕 y ≤ 230（core.SUB_SAFE_Y = 236）。
"""

from __future__ import annotations

from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

import sprites as sp
from audio import Cue
from core import (Camera, FEET_Y, FLOOR_Y, FPS, GOLD, GREY_MID, HERO_S, INK, Key, RED, SKY, WHITE, camera, clamp01,
                  draw_digits, draw_hero, ease_in, ease_in_out, ease_out, lerp, progress, shoot)
from subtitles import FONT_PATH

SPAN = (0.00, 14.44)


def snap(t: float) -> float:
    return round(t * FPS) / FPS


def _put(g: dict, xs, y: int, ch: str) -> None:
    for x in xs:
        g[(x, y)] = ch


@lru_cache(maxsize=4)
def _font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_PATH, size)


def _text(img: Image.Image, xy: tuple[float, float], s: str, size: int, color: str) -> None:
    """先用较大字号渲染再整体缩小，做出和素材一致的硬边像素字，避免反走样灰边被最近邻直接放大后糊成一团。"""
    big = size * 3
    layer = Image.new("RGBA", (big * (len(s) + 1), big * 2), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((big // 2, 0), s, font=_font(big), fill=color)
    box = layer.getbbox()
    if not box:
        return
    layer = layer.crop(box)
    small = layer.resize((max(1, layer.width // 3), max(1, layer.height // 3)), Image.NEAREST)
    img.paste(small, (round(xy[0]), round(xy[1])), small)


# ---------------------------------------------------------------- 暖色基调（两套场景共用）
WARM_WALL, WARM_FLOOR, WARM_FLOOR_LINE = "#f8efdb", "#d9c49a", "#b89f70"
PHOTO_FRAME, PHOTO_SKY0, PHOTO_SKY1, PHOTO_GRASS = "#4a3826", "#9e7fc1", "#e8a9c6", "#5fa15a"
HEART_C, PIN_C = "#e8455a", "#e8455a"
FIG_A_HAIR, FIG_A_SUIT, FIG_B_HAIR, FIG_B_TOP, SKIN = "#dedde1", "#232126", "#8a5a35", "#e87fa8", "#f4c892"
BOOK_COLS = ("#c0463c", "#3b6fd8")
PLANT_POT, PLANT_LEAF = "#caa06a", "#3fae6a"


def _couple_photo(w: int, h: int) -> Image.Image:
    """暖墙上的合照：紫罗兰暮色天空渐变到草绿地面，两个小人并肩站着——按参考图里的合照还原。"""
    iw, ih = w - 6, h - 6
    pic = Image.new("RGB", (iw, ih), PHOTO_SKY0)
    d = ImageDraw.Draw(pic)
    d.rectangle([0, ih * 3 // 5, iw - 1, ih * 4 // 5], fill=PHOTO_SKY1)
    d.rectangle([0, ih * 4 // 5, iw - 1, ih - 1], fill=PHOTO_GRASS)
    gy = ih * 4 // 5
    for cx, hair, top in ((iw // 2 - 5, FIG_A_HAIR, FIG_A_SUIT), (iw // 2 + 5, FIG_B_HAIR, FIG_B_TOP)):
        d.ellipse([cx - 3, gy - 13, cx + 3, gy - 7], fill=SKIN)
        d.rectangle([cx - 3, gy - 15, cx + 3, gy - 12], fill=hair)
        d.rectangle([cx - 3, gy - 7, cx + 3, gy], fill=top)
    framed = Image.new("RGB", (w, h), PHOTO_FRAME)
    framed.paste(pic, (3, 3))
    ImageDraw.Draw(framed).rectangle([0, 0, w - 1, h - 1], outline="#2d2013")
    return framed


@lru_cache(maxsize=1)
def _couple_photo_img() -> Image.Image:
    return _couple_photo(34, 40)


def draw_personal_wall(img: Image.Image, x0: int, y0: int) -> None:
    """合照相框贴墙，上方一颗红色图钉顶一个小红心——卧室和书桌共用的「个人角落」，以 (x0, y0) 为相框左上角。"""
    photo = _couple_photo_img()
    img.paste(photo, (x0, y0))
    d = ImageDraw.Draw(img)
    hx = x0 + photo.width // 2
    d.ellipse([hx - 1, y0 - 13, hx + 1, y0 - 11], fill=PIN_C)  # 图钉
    d.ellipse([hx - 3, y0 - 10, hx, y0 - 6], fill=HEART_C)
    d.ellipse([hx, y0 - 10, hx + 3, y0 - 6], fill=HEART_C)
    d.polygon([(hx - 3, y0 - 7), (hx + 3, y0 - 7), (hx, y0 - 2)], fill=HEART_C)


# ---------------------------------------------------------------- 镜头 1：卧室（0.00–5.23）
R1_T0, R1_T1 = 0.00, 5.23
CLOCK_T = snap(0.68)
EYES_SHUT, EYES_OPEN = snap(0.84), snap(1.16)
DOTS = tuple(snap(x) for x in (2.10, 2.20, 2.30))
POP0 = snap(2.40)
POP_DUR = 0.13  # 星球弹出的缩放时长

NWALL, NFLOOR, NLINE = WARM_WALL, WARM_FLOOR, WARM_FLOOR_LINE
BED, BED_TOP, PILLOW = "#e07b39", "#eb9a5f", "#f6ead9"
NIGHTSTAND = "#6b4423"
CLOCK_BODY, CLOCK_DIGIT = "#2a1f14", "#ffd98a"
STRING_WIRE, STRING_BULB = "#5a4530", "#ffd98a"
SKY_DUSK, CLOUD_C, MOUNTAIN_C, SASH_C = "#b3a0ca", "#fed4b4", "#5e6b4a", "#4a3826"
BED_X0, BED_Y, HEAD_X = 210, 184, 232  # 床左边；床面（枕头行）y；头部锚点 x
BUBBLE_C = (264, 81)  # 画面 55%, 30%
PLANET_R = 7  # 星球半径（逻辑像素）
PLANET_BODY, PLANET_SHADE, PLANET_RING, STAR_COL = "#9a6fb0", "#7a4f8f", "#e8c060", "#ffe078"


def draw_quad_window(img: Image.Image, x0: int, y0: int, x1: int, y1: int) -> None:
    """四格窗：木色窗框+十字棂，上两格云、下两格山影——按参考图里的窗户样式，卧室和书桌共用。"""
    d = ImageDraw.Draw(img)
    d.rectangle([x0, y0, x1, y1], fill=SASH_C, outline=INK)
    pad = 6
    ix0, iy0, ix1, iy1 = x0 + pad, y0 + pad, x1 - pad, y1 - pad
    midx, midy = (ix0 + ix1) / 2, (iy0 + iy1) / 2
    d.rectangle([ix0, iy0, ix1, iy1], fill=SKY_DUSK)
    d.line([midx, iy0, midx, iy1], fill=SASH_C, width=2)
    d.line([ix0, midy, ix1, midy], fill=SASH_C, width=2)
    cw, ch = (ix1 - ix0) / 2, (midy - iy0)
    d.ellipse([ix0 + cw * 0.15, iy0 + ch * 0.35, ix0 + cw * 0.75, iy0 + ch * 0.75], fill=CLOUD_C)
    d.ellipse([midx + cw * 0.25, iy0 + ch * 0.3, midx + cw * 0.85, iy0 + ch * 0.7], fill=CLOUD_C)
    d.polygon([(ix0, iy1), (ix0 + cw * 0.5, midy + ch * 0.25), (ix0 + cw * 0.9, iy1 - ch * 0.15),
               (midx + cw * 0.3, midy + ch * 0.4), (midx + cw * 0.9, iy1 - ch * 0.3), (ix1, midy + ch * 0.3),
               (ix1, iy1)], fill=MOUNTAIN_C)


@lru_cache(maxsize=1)
def _head() -> dict[tuple[int, int], str]:
    """view-right 的头部（发型 + 侧脸），只取到下巴。"""
    rows = sp.ITEMS["view-right"]["rows"]
    g = {(x, y): ch for y, row in enumerate(rows) for x, ch in enumerate(row) if ch in sp.PALETTE}
    head = {(x, y): ch for (x, y), ch in g.items() if y <= 15}
    x0 = min(x for x, _ in head)
    y0 = min(y for _, y in head)
    return {(x - x0, y - y0): ch for (x, y), ch in head.items()}


def _blanket(g: dict, x0: int, y0: int, w: int, h: int, r: int = 3) -> None:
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
        _put(g, range(left, right + 1), y, "o" if row <= 1 else "a")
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
        if above > cut:
            _put(g, range(left, x0 + above), y, "#")
            _put(g, range(x0 + w - above, right + 1), y, "#")
        if below > cut:
            _put(g, range(left, x0 + below), y, "#")
            _put(g, range(x0 + w - below, right + 1), y, "#")


def lie_bed(eyes_open: bool) -> sp.Sprite:
    g = dict(_head())
    if not eyes_open:
        eye_ys = sorted({y for (x, y), c in g.items() if c == "w"})
        g = {k: ("y" if c == "w" else c) for k, c in g.items()}
        if eye_ys:
            mid = eye_ys[len(eye_ys) // 2]
            for x, y in list(g):
                if y == mid and g.get((x, y)) in ("y", "s"):
                    g[(x, y)] = "#"
    head_right = max(x for x, _ in g)
    head_bottom = max(y for _, y in g)
    _blanket(g, head_right - 6, head_bottom - 3, 30, 13)
    cells = tuple((x, y, sp.PALETTE[c]) for (x, y), c in sorted(g.items(), key=lambda kv: (kv[0][1], kv[0][0])))
    return sp.Sprite(cells, max(y for _, y, _ in cells) + 1, 6.0)


def draw_string_lights(img: Image.Image) -> None:
    """床头暖光灯串，代替孤零零的数字钟撑场——灯串沿墙在床头上方微微下垂一截。"""
    d = ImageDraw.Draw(img)
    xs = list(range(216, 466, 14))
    ys = [166 + round(3 * abs((i % 4) - 1.5)) for i in range(len(xs))]
    for (x0, y0), (x1, y1) in zip(zip(xs, ys), zip(xs[1:], ys[1:])):
        d.line([x0, y0, x1, y1], fill=STRING_WIRE)
    for x, y in zip(xs, ys):
        d.point((x, y), fill=STRING_BULB)
        d.point((x, y - 1), fill=STRING_BULB)


def draw_bedside_clutter(img: Image.Image) -> None:
    """床边两本书 + 一盆小绿植，宿舍该有的杂物感。"""
    d = ImageDraw.Draw(img)
    d.rectangle([137, FLOOR_Y - 7, 156, FLOOR_Y - 1], fill=BOOK_COLS[0], outline=INK)
    d.rectangle([139, FLOOR_Y - 13, 158, FLOOR_Y - 7], fill=BOOK_COLS[1], outline=INK)
    d.rectangle([200, FLOOR_Y - 8, 210, FLOOR_Y - 1], fill=PLANT_POT, outline=INK)
    d.ellipse([197, FLOOR_Y - 20, 213, FLOOR_Y - 7], fill=PLANT_LEAF)


def draw_bedroom(img: Image.Image, t: float) -> None:
    d = ImageDraw.Draw(img)
    d.rectangle([0, FLOOR_Y, 480, 270], fill=NFLOOR)
    d.line([0, FLOOR_Y, 480, FLOOR_Y], fill=NLINE)
    draw_quad_window(img, 40, 56, 112, 118)  # 四格窗：云+山，按参考图
    draw_personal_wall(img, 295, 30)  # 软木板 + 自画像，贴在窗和床之间的空墙上
    draw_string_lights(img)
    d.rectangle([158, 188, 200, FLOOR_Y], fill=NIGHTSTAND, outline=INK)  # 床头柜
    d.rectangle([164, 170, 194, 188], fill=CLOCK_BODY, outline=INK)  # 钟
    draw_digits(img, "01:00" if t >= CLOCK_T - 1e-6 else "00:59", 167, 176, CLOCK_DIGIT, px=1)
    draw_bedside_clutter(img)
    d.rectangle([BED_X0, BED_Y - 6, 474, BED_Y + 4], fill=PILLOW, outline=INK)  # 枕头+床面
    d.rectangle([BED_X0, BED_Y + 4, 474, FLOOR_Y], fill=BED, outline=INK)  # 床身
    d.line([BED_X0, BED_Y + 5, 474, BED_Y + 5], fill=BED_TOP)
    for lx in (BED_X0 + 8, 460):
        d.rectangle([lx, FLOOR_Y, lx + 6, FLOOR_Y + 8], fill=INK)  # 床腿


def draw_planet_outline(img: Image.Image, t: float) -> None:
    """思考气泡里的星球：先升三个小圆点，再弹出灰紫星球+浅杏星环+一颗小星，低亮度，不加发光特效。"""
    if t < DOTS[0] - 1e-6:
        return
    d = ImageDraw.Draw(img)
    bx, by = BUBBLE_C
    for i in range(3):
        if t < DOTS[i] - 1e-6:
            continue
        kk = ease_out(progress(t, DOTS[i], DOTS[i] + 0.10))
        yy = by + 18 - 6 * i - 10 * kk
        d.ellipse([bx - 1, yy - 1, bx + 1, yy + 1], fill=WHITE)
    if t < POP0 - 1e-6:
        return
    scale = 1.0 + 0.3 * (1 - ease_out(progress(t, POP0, POP0 + POP_DUR))) if t < POP0 + POP_DUR - 1e-6 else 1.0
    r = PLANET_R * scale
    cx, cy = bx, by - 6
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=PLANET_BODY, outline=INK)
    d.pieslice([cx - r, cy - r, cx + r, cy + r], 30, 150, fill=PLANET_SHADE)
    d.line([cx - r + 1, cy - 2, cx + r - 1, cy - 2], fill=PLANET_SHADE, width=1)  # 横纹
    rw, rh = r * 1.9, r * 0.6
    d.ellipse([cx - rw, cy - rh * 0.5, cx + rw, cy + rh * 0.7], outline=PLANET_RING, width=2)
    if t >= POP0 + 0.08 - 1e-6:
        sx, sy = cx + r + 5, cy - r - 3
        d.polygon([(sx, sy - 2), (sx + 1, sy), (sx, sy + 2), (sx - 1, sy)], fill=STAR_COL)
        d.point((sx + 2, sy), fill=STAR_COL)
        d.point((sx - 2, sy), fill=STAR_COL)


def frame1(t: float) -> Image.Image:
    img = Image.new("RGB", (480, 270), NWALL)
    draw_bedroom(img, t)
    if t < EYES_SHUT - 1e-6:
        open_eyes = True
    elif t < EYES_OPEN - 1e-6:
        open_eyes = False
    else:
        open_eyes = True
    sp.draw(img, lie_bed(open_eyes), HEAD_X, BED_Y, HERO_S)
    draw_planet_outline(img, t)
    if t < 0.30 - 1e-6:
        img = Image.blend(Image.new("RGB", img.size, "#000000"), img, clamp01(t / 0.30))
    return img


CAM1 = camera(Key(R1_T0, 240, 135, 1.00), Key(R1_T1, 260, 130, 1.10))


# ---------------------------------------------------------------- 镜头 2–4：书桌（5.23–14.44）
R2_T0, R3_T0, R4_T0, R4_T1 = 5.23, 9.00, 11.76, 14.44
DW, DH = 620, 270
SEAT = FLOOR_Y - 26  # 矮凳面 y（人物现在站在上面，不再坐）
DESK_CX, ANCHOR, SEAT_ROW = 420, 12.0, 27  # 站定后人物锚点 x；stand 精灵的水平锚点/脚底行


def wx(rx: float) -> float:
    return DESK_CX + (rx - ANCHOR) * 2


def wy(row: float) -> float:
    return SEAT + (row - SEAT_ROW) * 2


CWALL, CFLOOR, CLINE = WARM_WALL, WARM_FLOOR, WARM_FLOOR_LINE
DESK, DESK_TOP, KEYS, STOOL_CUSHION, STOOL_CUSHION_HI, STOOL_FRAME, GLOW = (
    "#8a5a35", "#9c6a40", "#d8c7a0", "#fecf5e", "#ffe190", "#b9875a", "#dfeaff")


def _view_grid(view_id: str) -> dict[tuple[int, int], str]:
    rows = sp.ITEMS[view_id]["rows"]
    g = {(x, y): ch for y, row in enumerate(rows) for x, ch in enumerate(row) if ch in sp.PALETTE}
    x0 = min(x for x, _ in g)
    return {(x - x0, y): ch for (x, y), ch in g.items()}


def _arm_type(lift: int) -> dict[tuple[int, int], str]:
    """上臂垂到第 23 行的手肘，前臂第 21 行水平往前，手在 x 19–20；lift=1 手和前臂末端抬 1 像素。"""
    a: dict[tuple[int, int], str] = {}
    for y in (20, 21, 22):
        a[(9, y)] = "#"
        _put(a, (10, 11), y, "b")
    _put(a, range(9, 13), 23, "#")
    _put(a, range(12, 19), 20, "#")
    _put(a, range(12, 19), 21, "b")
    _put(a, range(12, 19), 22, "#")
    _put(a, (19, 20), 20, "#")
    _put(a, (19, 20), 21, "y")
    _put(a, (19, 20), 22, "#")
    a[(21, 21)] = "#"
    if lift:
        a = {(x, y - (lift if x >= 17 else 0)): c for (x, y), c in a.items()}
        _put(a, (17, 18), 22, "#")
    return a


@lru_cache(maxsize=None)
def stand(pose: str = "type", lift: int = 0) -> sp.Sprite:
    """站立打字姿态，本地复刻自 s08_10.py 已验收的 stand()：把 view-right 垂着的手臂换成打字手臂，
    脚踩在矮凳面上（ground 27，和原来 sit_side 的 SEAT_ROW 对得上，desk/keyboard 的坐标不用重算）。"""
    g = _view_grid("view-right")
    if pose == "type":
        for y in range(20, 24):
            for x in (9, 10, 11, 12):
                if (x, y) in g:
                    g[(x, y)] = "b"
        g.update(_arm_type(lift))
    cells = tuple((x, y, sp.PALETTE[c]) for (x, y), c in sorted(g.items(), key=lambda kv: (kv[0][1], kv[0][0])))
    return sp.Sprite(cells, SEAT_ROW, ANCHOR)


def draw_desk_personal_items(d: ImageDraw.ImageDraw) -> None:
    """桌面右侧摆一盆小绿植——按参考图里那样，桌上不堆书本/马克杯/台灯。"""
    top = wy(23)
    px0, py0 = wx(39), top - 7
    d.rectangle([px0, py0, px0 + 6, top], fill=PLANT_POT, outline=INK)
    d.ellipse([px0 - 3, py0 - 11, px0 + 9, py0 + 1], fill=PLANT_LEAF)


@lru_cache(maxsize=1)
def desk_room() -> Image.Image:
    img = Image.new("RGB", (DW, DH), CWALL)
    d = ImageDraw.Draw(img)
    d.rectangle([0, FLOOR_Y, DW, DH], fill=CFLOOR)
    d.line([0, FLOOR_Y, DW, FLOOR_Y], fill=CLINE)
    draw_quad_window(img, 40, 70, 96, 130)  # 四格窗：云+山，按参考图
    draw_personal_wall(img, 150, 24)  # 合照相框，贴在窗和显示器之间的空墙上
    d.rectangle([wx(31), wy(4), wx(36), wy(20) - 1], fill=INK)  # 显示器侧面
    d.rectangle([wx(31), wy(5), wx(31) + 1, wy(19)], fill=GLOW)
    d.rectangle([wx(33), wy(20), wx(34), wy(23) - 1], fill=INK)  # 支架
    d.rectangle([wx(31), wy(22), wx(37), wy(23) - 1], fill=INK)  # 底座
    d.rectangle([wx(2), SEAT - 2, wx(17), SEAT + 2], fill=STOOL_CUSHION, outline=INK)  # 矮凳坐垫（没有靠背）
    d.line([wx(2), SEAT - 1, wx(17), SEAT - 1], fill=STOOL_CUSHION_HI)
    d.rectangle([wx(3), SEAT + 2, wx(6), FLOOR_Y], fill=STOOL_FRAME, outline=INK)  # 木架凳腿
    d.rectangle([wx(13), SEAT + 2, wx(16), FLOOR_Y], fill=STOOL_FRAME, outline=INK)
    d.line([wx(6), (SEAT + 2 + FLOOR_Y) / 2, wx(13), (SEAT + 2 + FLOOR_Y) / 2], fill=STOOL_FRAME)  # 横撑
    d.rectangle([wx(18), wy(22), wx(28), wy(23) - 1], fill=KEYS, outline=INK)  # 键盘
    d.rectangle([wx(16), wy(23), DW - 20, wy(24) - 1], fill=DESK_TOP)  # 桌板
    d.rectangle([wx(16), wy(24) - 1, DW - 20, wy(24) - 1], fill=DESK)
    d.rectangle([wx(42), wy(24), wx(43), FLOOR_Y], fill=DESK)  # 桌腿
    draw_desk_personal_items(d)
    return img


# ---------------------------------------------------------------- 镜头 2-4 共用：显示器内容与小物件
def _mix(c0: str, c1: str, k: float) -> str:
    a = tuple(int(c0[i:i + 2], 16) for i in (1, 3, 5))
    b = tuple(int(c1[i:i + 2], 16) for i in (1, 3, 5))
    return "#" + "".join(f"{round(a[i] + (b[i] - a[i]) * k):02x}" for i in range(3))


SCR_X0, SCR_Y0, SCR_X1, SCR_Y1 = wx(31) + 1, wy(5), wx(36) - 1, wy(19)
SCR_BG_DAY, SCR_BG_NIGHT = "#eef3f8", "#1a2036"
MENU_BG, MENU_HI, MENU_LINE = "#f4f0e2", "#bcd6ff", "#8a8a78"
FOLDER_BODY, FOLDER_TAB, DUST_TONE, COBWEB_C = "#e8b84b", "#f3d27a", "#8f7c4e", "#d6d6da"
FOLDER_CX, FOLDER_CY = (SCR_X0 + SCR_X1) / 2, (SCR_Y0 + SCR_Y1) / 2 + 2
HERO_WALK_X0, HERO_STOOL_X = wx(-16), wx(9)


def draw_screen_frame(img: Image.Image, night: bool) -> None:
    ImageDraw.Draw(img).rectangle([SCR_X0, SCR_Y0, SCR_X1, SCR_Y1],
                                   fill=SCR_BG_NIGHT if night else SCR_BG_DAY, outline=INK)


def draw_cursor_menu(img: Image.Image, show_menu: bool, highlight: bool) -> None:
    """光标固定在屏幕左上角；show_menu 时弹出右键菜单，"新建文件夹"一项高亮。"""
    d = ImageDraw.Draw(img)
    cx, cy = SCR_X0 + 2, SCR_Y0 + 3
    if show_menu:
        mx0, my0, mx1, my1 = cx + 1, cy + 1, cx + 10, cy + 7
        d.rectangle([mx0, my0, mx1, my1], fill=MENU_BG, outline=INK)
        d.line([mx0 + 1, my0 + 2, mx1 - 1, my0 + 2], fill=MENU_LINE)
        hi_y = my0 + 3
        d.rectangle([mx0 + 1, hi_y, mx1 - 1, hi_y + 1], fill=MENU_HI if highlight else MENU_BG)
        d.line([mx0 + 1, my1 - 1, mx1 - 1, my1 - 1], fill=MENU_LINE)
    d.rectangle([cx, cy, cx, cy + 2], fill=INK)
    d.rectangle([cx, cy + 2, cx + 2, cy + 2], fill=INK)


def draw_folder(img: Image.Image, scale: float, label_n: int, badge: bool, dust_level: int, cobweb: bool) -> None:
    """文件夹图标：scale 控制弹出回弹；label_n 已出现的标签字数——屏幕只有 8 像素宽，画不下真实汉字，
    先画成依次点亮的小色块占位，等素材库有专门的像素标签字体再换成真字；dust_level 0-3 档积灰；cobweb 是否挂网。"""
    d = ImageDraw.Draw(img)
    amt = dust_level / 3
    body = _mix(FOLDER_BODY, DUST_TONE, amt) if dust_level else FOLDER_BODY
    tab = _mix(FOLDER_TAB, DUST_TONE, amt) if dust_level else FOLDER_TAB
    w, h = 6 * scale, 5 * scale
    x0, y0 = FOLDER_CX - w / 2, FOLDER_CY - h / 2
    d.rectangle([x0, y0 - 1.3 * scale, x0 + 3 * scale, y0], fill=tab, outline=INK)
    d.rectangle([x0, y0, x0 + w, y0 + h], fill=body, outline=INK)
    pr = 1.1 * scale
    pcx, pcy = x0 + w * 0.32, y0 + h * 0.4
    d.ellipse([pcx - pr, pcy - pr, pcx + pr, pcy + pr], fill=PLANET_BODY)
    d.line([pcx - pr * 1.7, pcy - pr * 0.2, pcx + pr * 1.7, pcy + pr * 0.5], fill=PLANET_RING)
    if badge:
        bx, by = x0 + w - 1.2 * scale, y0 + h - 1.2 * scale
        d.polygon([(bx, by - 1.6), (bx + 1.1, by + 0.8), (bx - 1.1, by + 0.8)], fill=GOLD, outline=INK)
    if label_n:
        tick_w, gap = 1.1 * scale, 0.5 * scale
        total = 4 * tick_w + 3 * gap
        tx0 = FOLDER_CX - total / 2
        for i in range(label_n):
            tx = tx0 + i * (tick_w + gap)
            d.rectangle([tx, y0 + h + 1, tx + tick_w, y0 + h + 2], fill=INK)
    if cobweb:
        wx0, wy0 = SCR_X1 - 1, SCR_Y0 + 1
        d.line([wx0, wy0, wx0 - 4, wy0 + 4], fill=COBWEB_C)
        d.line([wx0, wy0, wx0 - 1, wy0 + 5], fill=COBWEB_C)
        d.line([wx0 - 4, wy0 + 4, wx0 - 1, wy0 + 5], fill=COBWEB_C)


def _gold_rgb() -> tuple[int, int, int]:
    return tuple(int(GOLD[i:i + 2], 16) for i in (1, 3, 5))


# ---------------------------------------------------------------- 镜头 2：5.23-9.00 兴冲冲建文件夹
LABEL_TIMES = (1.68, 1.88, 2.08, 2.24)
FIST0, FIST1 = 2.92, 3.40


def frame2(t: float) -> Image.Image:
    img = desk_room().copy()
    draw_screen_frame(img, night=False)
    show_menu = 1.36 - 1e-6 <= t < 1.52 - 1e-6
    draw_cursor_menu(img, show_menu, highlight=show_menu)
    if t >= 1.52 - 1e-6:
        scale = 1.0 + 0.3 * (1 - ease_out(progress(t, 1.52, 1.62))) if t < 1.62 - 1e-6 else 1.0
        label_n = sum(1 for lt in LABEL_TIMES if t >= lt - 1e-6)
        badge = t >= 2.40 - 1e-6
        draw_folder(img, scale, label_n, badge, dust_level=0, cobweb=False)
    if t < 0.20 - 1e-6:
        return img
    if t < 0.96 - 1e-6:
        k = progress(t, 0.20, 0.96)
        x = lerp(HERO_WALK_X0, HERO_STOOL_X, k)
        spr = sp.play_sequence("walk-right", (t - 0.20) * 2)
        sp.draw(img, spr, x, FLOOR_Y, HERO_S)
        return img
    if t < 1.16 - 1e-6:
        k = ease_out(progress(t, 0.96, 1.16))
        hop = 6 * (1 - abs(2 * k - 1))
        feet = lerp(FLOOR_Y, SEAT, k) - hop
        sp.draw(img, stand("idle"), HERO_STOOL_X, feet, HERO_S)
        return img
    fist = FIST0 - 1e-6 <= t < FIST1 - 1e-6
    lift = 1 if fist or any(abs(t - lt) < 0.08 for lt in LABEL_TIMES) else 0
    sp.draw(img, stand("type", lift), HERO_STOOL_X, SEAT, HERO_S)
    if fist:
        rgb = _gold_rgb()
        for dx in (-2, 2):
            img.putpixel((round(HERO_STOOL_X + dx), round(SEAT - 24)), rgb)
    return img


CAM_WIDE_CX, CAM_WIDE_CY = wx(12), wy(14)
CAM_SCR_CX, CAM_SCR_CY = wx(22), wy(13)
CAM_SCR2_CX, CAM_SCR2_CY = wx(26), wy(12)

CAM2 = camera(
    Key(R2_T0, CAM_WIDE_CX, CAM_WIDE_CY, 1.00),
    Key(R2_T0 + 1.00, CAM_WIDE_CX, CAM_WIDE_CY, 1.00),
    Key(R2_T0 + 1.36, CAM_SCR_CX, CAM_SCR_CY, 1.20, "out"),
)


# ---------------------------------------------------------------- 镜头 3：9.00-11.76 没有然后了
CYCLE0, CYCLE1, CYCLE_STEPS = 0.88, 1.64, 6


def frame3(t: float) -> Image.Image:
    img = desk_room().copy()
    if t < CYCLE0 - 1e-6:
        night, dust_level, hero_gone = False, 0, False
    elif t < CYCLE1 - 1e-6:
        step = min(CYCLE_STEPS - 1, int((t - CYCLE0) / ((CYCLE1 - CYCLE0) / CYCLE_STEPS)))
        night, dust_level, hero_gone = step % 2 == 0, min(3, step // 2 + 1), True
    else:
        night, dust_level, hero_gone = False, 3, True
    if night:
        d = ImageDraw.Draw(img)
        d.rectangle([40, 70, 96, 130], fill="#10142a", outline=INK)
        d.rectangle([46, 76, 90, 124], fill="#0f1530")
        d.ellipse([58, 84, 78, 104], fill="#cfe3ff")
        img = Image.blend(Image.new("RGB", img.size, "#161320"), img, 0.55)
    draw_screen_frame(img, night=night)
    cobweb = t >= 1.50 - 1e-6
    draw_folder(img, 1.0, 4, True, dust_level, cobweb)
    if not hero_gone:
        sp.draw(img, stand("idle"), HERO_STOOL_X, SEAT, HERO_S)
    if t >= CYCLE1 - 1e-6:
        k = progress(t, CYCLE1, R4_T0 - R3_T0)
        my = lerp(SCR_Y0 + 2, SCR_Y1 - 2, k)
        ImageDraw.Draw(img).ellipse([SCR_X1 - 1.5, my - 0.5, SCR_X1 - 0.5, my + 0.5], fill=COBWEB_C)
    return img


CAM3 = camera(
    Key(R3_T0, CAM_SCR_CX, CAM_SCR_CY, 1.20),
    Key(R3_T0 + CYCLE1, CAM_SCR_CX, CAM_SCR_CY, 1.20),
    Key(R4_T0, CAM_SCR2_CX, CAM_SCR2_CY, 1.26, "out"),
)


# ---------------------------------------------------------------- 镜头 4：11.76-14.44 又想做个人网站
def frame4(t: float) -> Image.Image:
    img = desk_room().copy()
    img = Image.blend(img, Image.new("RGB", img.size, "#9fc9e8"), 0.10)  # 傍晚冷光
    browser_up = t >= 1.36 - 1e-6
    if browser_up:
        k = ease_out(progress(t, 1.36, 1.50)) if t < 1.50 - 1e-6 else 1.0
        w, h = (SCR_X1 - SCR_X0) * k, (SCR_Y1 - SCR_Y0) * k
        ImageDraw.Draw(img).rectangle(
            [FOLDER_CX - w / 2, FOLDER_CY - h / 2, FOLDER_CX + w / 2, FOLDER_CY + h / 2], fill=WHITE, outline=INK)
    else:
        draw_screen_frame(img, night=False)
        draw_folder(img, 1.0, 4, True, dust_level=3, cobweb=True)
    lean = 1 if 1.80 - 1e-6 <= t < 2.00 - 1e-6 else 0
    sp.draw(img, stand("idle"), HERO_STOOL_X - lean, SEAT, HERO_S)
    if browser_up:
        rim_x = HERO_STOOL_X + 6 * HERO_S
        ImageDraw.Draw(img).line([rim_x, SEAT - 14 * HERO_S, rim_x, SEAT - 2 * HERO_S], fill=WHITE)
    return img


CAM4 = camera(Key(R4_T0, CAM_WIDE_CX, CAM_WIDE_CY, 1.00))


# ---------------------------------------------------------------- 镜头 1-4 合并音效表（环境声/BGM 不进 CUES，走 AMBIENCE 统一管理）
CUES = [
    Cue(at=0.65, sfx="sfx_blip", gain_db=-18),
    Cue(at=2.37, sfx="sfx_pop", gain_db=-14),
    Cue(at=3.04, sfx="sfx_pen", gain_db=-18, dur=1.04),
    Cue(at=4.05, sfx="sfx_sparkle", gain_db=-18),
    Cue(at=6.36, sfx="sfx_land", gain_db=-18),
    Cue(at=6.56, sfx="sfx_click", gain_db=-18),
    Cue(at=6.72, sfx="sfx_pop", gain_db=-14),
    Cue(at=6.88, sfx="sfx_type", gain_db=-18),
    Cue(at=7.08, sfx="sfx_type", gain_db=-18),
    Cue(at=7.28, sfx="sfx_type", gain_db=-18),
    Cue(at=7.44, sfx="sfx_type", gain_db=-18),
    Cue(at=7.60, sfx="sfx_stamp", gain_db=-18),
    Cue(at=8.12, sfx="sfx_sparkle", gain_db=-18),
    Cue(at=9.88, sfx="sfx_clock_fast", gain_db=-18, dur=0.72),
    Cue(at=10.61, sfx="sfx_dust", gain_db=-10),
    Cue(at=13.06, sfx="sfx_click", gain_db=-20),
    Cue(at=13.09, sfx="sfx_window", gain_db=-18),
]


def frame(t: float) -> Image.Image:
    t = snap(t)
    if t < R2_T0 - 1e-6:
        return shoot(frame1(t), CAM1, t)
    if t < R3_T0 - 1e-6:
        return shoot(frame2(t - R2_T0), CAM2, t)
    if t < R4_T0 - 1e-6:
        return shoot(frame3(t - R3_T0), CAM3, t)
    return shoot(frame4(t - R4_T0), CAM4, t)
