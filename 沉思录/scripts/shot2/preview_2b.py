"""2B 的三张审图帧。运行 python -B scripts/shot2/preview_2b.py。"""

from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import preview_2a as art
import assets as first_props  # 分镜 1 的习惯积木图标。preview_2a 已加载分镜 1 的模块目录。
import sprites as first_ip

SEGMENT = art.PROJECT / "分镜" / "代码渲染" / "分镜2" / "2B_失败了翻页重来"
OUTPUT = SEGMENT / "动作核对" / "v01"
KEYS = (
    (33.70, "01_33.70s_红叉与阴霾.png", "old"),
    (37 + 11 / 30, "02_37.37s_拇指翻页.png", "turn"),
    (41 + 16 / 30, "03_41.53s_第五格留白.png", "enough"),
)

# 场景单位沿用 2A。人物素材的一个原生像素占两个场景单位。
# 道具在二倍画布上画，人物只做整数倍放大。
S = 2
SIZE = (320 * S, 180 * S)
BODY = (112, 51)
PAPER_W, PAPER_H = 32, 44
PAGE_ORIGIN = (181.5, 81.0)
ROW_V = (9, 16.3, 23.6, 30.9, 38.2)
OLD_MARKS = ("tick", "tick", "cross", "", "")
NEW_MARKS = ("tick", "tick", "tick", "tick", "")
TURN_BEND = 1.36
BASE_CAMERA = (82.0, 36.0, 182.0)
CLOSE_CAMERA = (112.0, 51.0, 152.0)
NEAREST = Image.Resampling.NEAREST


def scaled(pt):
    return tuple(round(v * S) for v in pt)


def poly(draw, pts, fill):
    draw.polygon([scaled(p) for p in pts], fill=fill)


def stroke(draw, pts, fill, width=0.5):
    draw.line([scaled(p) for p in pts], fill=fill, width=max(1, round(width * S)), joint="curve")


def paper_point(u, v, height=0):
    """纸面朝着大白。u 沿页宽，v 从装订边走向坐着的人，height 垂直离开桌面。"""
    x, y = PAGE_ORIGIN
    return x + 0.94 * u - 0.50 * v, y + 0.33 * u + 0.82 * v - 0.69 * height


def folded_point(u, v, bend):
    if not bend:
        return paper_point(u, v), 0.0
    # 每段纸以原来的长度绕订口弯起。抓住的一角先起，另一侧晚一些。
    peak = bend * (1 - 0.46 * u / PAPER_W)
    angles = peak * (v / PAPER_H) ** 2 * ((np.arange(12) + 0.5) / 12) ** 2
    along, up = v * np.cos(angles).mean(), v * np.sin(angles).mean()
    return paper_point(u, along, up), up


def board(draw, pts, color):
    poly(draw, [paper_point(*p) for p in pts], color)


def rule(draw, pts, color, width=0.5):
    stroke(draw, [paper_point(*p) for p in pts], color, width)


def desktop(picture):
    d = ImageDraw.Draw(picture)
    top = [(133, 126), (166, 73), (274, 73), (254, 132), (133, 132)]
    poly(d, [(133, 125), (254, 125), (254, 136), (250, 142), (137, 142), (133, 137)], "#513c3d")
    poly(d, [(136, 132), (252, 132), (250, 139), (138, 139)], "#78513f")
    stroke(d, [(138, 137), (248, 137)], "#94674e", 1)
    poly(d, top, art.EDGE)
    surface = [(134, 126), (166.5, 74), (272.5, 74), (252.5, 130.5), (134, 130.5)]
    mask = Image.new("L", SIZE)
    poly(ImageDraw.Draw(mask), surface, 255)
    wood = Image.new("RGB", SIZE, "#90654f")
    g = ImageDraw.Draw(wood)
    for radius, color in ((89, "#986c50"), (61, "#a27352"), (36, "#aa7957")):
        x, y = 237, 85
        g.ellipse(
            (*scaled((x - radius, y - radius * 0.54)), *scaled((x + radius, y + radius * 0.54))), fill=color
        )
    for x, y, n in (
        (164, 79, 17),
        (198, 78, 19),
        (239, 78, 14),
        (154, 95, 12),
        (247, 98, 14),
        (145, 115, 13),
        (216, 120, 23),
        (207, 125, 10),
        (242, 115, 9),
        (154, 125, 25),
    ):
        stroke(g, [(x, y), (x + 3, y), (x + 5, y - 0.5), (x + n - 2, y - 0.5), (x + n, y - 1)], "#8d624a")
    stroke(g, [(136, 127), (192, 127), (201, 126), (251, 126)], "#bb895f")
    picture.paste(wood, (0, 0), mask)
    stroke(d, [(135, 130), (252.5, 130), (271, 77)], "#c39269", 1)


def open_notebook(draw):
    # 清单叠在摊开的笔记近侧。旧书另一页和四行墨迹仍然露在烛台前。
    bound = [(-4, -3), (26, -3), (30, -2), (54, -4), (54, 42), (32, 45), (29, 46), (-4, 46)]
    board(draw, [(u + 1, v + 1.5, -1.8) for u, v in bound], "#76533f")
    board(draw, [(u, v, -1.4) for u, v in bound], "#4d3737")
    board(draw, bound, "#925d48")
    for off, c in ((-0.75, "#bc986c"), (0, "#dac196")):
        board(
            draw,
            [
                (-3, -1, off),
                (28, -1, off),
                (30, 0, off),
                (51, -2, off),
                (51, 40.5, off),
                (32, 43, off),
                (29, 44, off),
                (-3, 44.5, off),
            ],
            c,
        )
    board(draw, [(29, 0), (33, -1, 0.7), (50, -2, 0.6), (50, 40, 0.5), (33, 41.5, 1), (29, 44)], "#e6c99b")
    rule(draw, [(29, 0), (29, 43.5)], "#987554", 1)
    rule(draw, [(31, 0), (31, 42)], "#f0d7a6")
    for row, v in enumerate((10, 17, 24, 31)):
        for u, n in ((34, 4), (39.5, 4.8 - (row % 2) * 1.2), (46, 2 - row % 2)):
            rule(draw, [(u, v + 0.5), (u + 1, v), (u + n, v)], "#987c64", 0.8)
    board(draw, [(30, 39), (32.3, 39), (32.3, 47), (31.2, 46), (30.2, 47.4)], "#986954")


@lru_cache
def texture(marks, back=False):
    """印在纸上的格子、勾叉和原积木图标跟着同一张纸弯曲。"""
    t = 4
    sheet = Image.new("RGB", (PAPER_W * t + 1, PAPER_H * t + 1), "#dac196" if back else "#f2dfb3")
    d = ImageDraw.Draw(sheet)

    def line(pts, color, width=0.35):
        d.line(
            [(round(x * t), round(y * t)) for x, y in pts],
            fill=color,
            width=max(1, round(width * t)),
            joint="curve",
        )

    def rect(box, color):
        d.rectangle(tuple(round(a * t) for a in box), fill=color)

    line([(0, 0), (32, 0), (32, 44)], "#bd9b71", 0.8)
    line([(0, 44), (0, 0)], "#f8e9c6", 0.8)
    if back:
        line([(1.5, 42.5), (30.7, 42.5)], "#c7a880", 0.45)
        return np.asarray(sheet)
    line([(2.8, 4.2), (28.7, 4.2)], "#b58c68", 0.55)
    for i, (v, mark) in enumerate(zip(ROW_V, marks)):
        left, right = 3.3, 9.8
        top, bottom = v - 2.8, v + 2.8
        rect((left, top, right, bottom), "#f8e9c7")
        line([(left, top), (right, top), (right, bottom), (left, bottom), (left, top)], "#916f54", 0.62)
        if mark == "tick":
            pts = [(left + 1.15, v - 0.1), (left + 2.7, v + 1.45), (right - 1.0, v - 1.55)]
            line([(x, y + 0.30) for x, y in pts], "#476446", 1.05)
            line(pts, "#4b7848", 1.0)
        elif mark == "cross":
            for ya, yb in ((-1.75, 1.75), (1.75, -1.75)):
                line([(left + 1.2, v + ya), (right - 1.2, v + yb)], "#b84d39", 1.25)
        # 直接取镜头 1 积木上刻印的闹钟、哑铃和书。
        glyph = first_props.ICONS[first_props.icon_of(i)]
        for gy, row in enumerate(glyph):
            for gx, k in enumerate(row):
                if k == "I":
                    x, y = 12.8 + gx * 0.88, v - 1.25 + gy * 0.88
                    rect((x, y, x + 0.75, y + 0.7), "#866448")
        n = (7.6, 6.2, 8.3, 5.4, 7.1)[i]
        line([(20, v - 0.6), (20 + n, v - 0.6)], "#967b60", 0.62)
        line([(20, v + 1.35), (20 + n * 0.63, v + 1.35)], "#c2a786", 0.42)
    return np.asarray(sheet)


def triangle(buff, mesh, uv, front, back, light=0):
    a, b, c = mesh
    ab, ac = b - a, c - a
    det = ab[0] * ac[1] - ab[1] * ac[0]
    if abs(det) < 0.02:
        return
    low = np.maximum(0, np.floor(mesh.min(axis=0)).astype(int))
    high = np.minimum([buff.shape[1] - 1, buff.shape[0] - 1], np.ceil(mesh.max(axis=0)).astype(int))
    xx, yy = np.meshgrid(np.arange(low[0], high[0] + 1) + 0.5, np.arange(low[1], high[1] + 1) + 0.5)
    dx, dy = xx - a[0], yy - a[1]
    p = (dx * ac[1] - dy * ac[0]) / det
    q = (ab[0] * dy - ab[1] * dx) / det
    inside = (p >= -1e-6) & (q >= -1e-6) & (p + q <= 1.000001)
    tex = front if det > 0 else back
    coords = np.rint(
        4 * (uv[0] + p[inside, None] * (uv[1] - uv[0]) + q[inside, None] * (uv[2] - uv[0]))
    ).astype(int)
    color = tex[coords[:, 1].clip(0, tex.shape[0] - 1), coords[:, 0].clip(0, tex.shape[1] - 1)]
    region = buff[low[1] : high[1] + 1, low[0] : high[0] + 1]
    region[inside] = np.clip(color.astype(int) + light, 0, 255)


def leaf(picture, marks, bend=0):
    front, back = texture(marks), texture((), True)
    us = np.linspace(0, PAPER_W, 6 if bend else 2)
    vs = np.linspace(0, PAPER_H, 25 if bend else 2)
    uv = np.array([[(u, v) for u in us] for v in vs])
    nodes = np.array([[np.array(folded_point(u, v, bend)[0]) * S for u in us] for v in vs])
    buff = np.asarray(picture).copy()
    for row in range(len(vs) - 1):
        for col in range(len(us) - 1):
            # 纸面折向侧光时先亮后暗，最靠拇指的弯边能读出厚度。
            u = (us[col] + us[col + 1]) * 0.5 / PAPER_W
            v = (vs[row] + vs[row + 1]) * 0.5 / PAPER_H
            slope = bend * (1 - 0.46 * u) * v * v
            tone = round((7 * math.sin(slope * 2.5) - 19 * (1 - math.cos(slope))) / 2) * 2
            for iy, ix in (
                ([row, row, row + 1], [col, col + 1, col + 1]),
                ([row, row + 1, row + 1], [col, col + 1, col]),
            ):
                triangle(buff, nodes[iy, ix], uv[iy, ix], front, back, tone)
    picture.paste(Image.fromarray(buff))
    d = ImageDraw.Draw(picture)
    for vs_edge, us_edge, c in ((vs, [0] * len(vs), "#a38362"), ([PAPER_H] * len(us), us, "#c29d73")):
        pts = [folded_point(u, v, bend)[0] for v, u in zip(vs_edge, us_edge)]
        stroke(d, pts, c)
    if bend:
        edge = [folded_point(u, PAPER_H, bend)[0] for u in us]
        stroke(d, [(x, y + 0.65) for x, y in edge], "#977557", 0.9)
        stroke(d, edge, "#f8e8c2", 0.65)


def paper_stack(picture, state):
    d = ImageDraw.Draw(picture)
    pad = [(-0.7, -1), (32.8, -1), (32.8, 44.7), (-0.7, 44.7)]
    board(d, [(u, v, -0.8) for u, v in pad], "#674b40")
    board(d, pad, "#b78e64")
    if state == "turn":
        leaf(picture, ("",) * 5)
        bend = TURN_BEND
        outline = [
            (0, 0),
            (32, 0),
            (32, 12),
            (32, 24),
            (32, 35),
            (32, 44),
            (24, 44),
            (16, 44),
            (8, 44),
            (0, 44),
            (0, 34),
            (0, 24),
            (0, 12),
        ]
        for dx, dy, a in ((-0.28, 0.87, 30), (-0.22, 0.78, 46)):
            shadow = Image.new("RGBA", SIZE)
            cast = []
            for u, v in outline:
                (x, y), h = folded_point(u, v, bend)
                cast.append((x + dx * h, y + dy * h))
            poly(ImageDraw.Draw(shadow), cast, (78, 51, 43, a))
            picture.paste(shadow, (0, 0), shadow)
        leaf(picture, OLD_MARKS, bend)
    else:
        leaf(picture, OLD_MARKS if state == "old" else NEW_MARKS)
    d = ImageDraw.Draw(picture)
    for u in (5, 24):
        rule(d, [(u, -1), (u - 0.8, -0.6, 0.6), (u - 0.7, 1.8, 0.6), (u + 0.35, 2.3)], "#71513e", 1.35)
        rule(d, [(u - 0.7, 0.1, 0.6), (u - 0.7, 1.4, 0.6)], "#e0b979", 0.55)


# 直接调用镜头 1 托积木 / 拿饼干的像素袖形。遮罩只提取袖和 2×2 格手掌。
EMPTY = tuple("." * first_ip.W for _ in range(first_ip.H))
RIGHT_OFFSET = first_ip.HOLD_R.dx


def compact_arm(target):
    ox, oy = BODY
    palm_x = round((target[0] - ox) / 2 - 1 - RIGHT_OFFSET)
    palm_y = round((target[1] - oy) / 2 - 1)
    left = (first_ip.W - 2 - palm_x, palm_y)
    if first_ip.arm_length(first_ip.SHOULDER_L, left) > first_ip.arm_length(first_ip.SHOULDER_L, (9, 21)):
        raise ValueError(f"手掌超出镜头 1 托物的范围 {left}")
    pose = first_ip.arm_r(first_ip.STAND_L, left, "2b")
    mask = first_ip.mirror_rows(first_ip.paint_arm(EMPTY, first_ip.SHOULDER_L, left))
    arm = Image.new("RGBA", (first_ip.W, first_ip.H))
    draw = ImageDraw.Draw(arm)
    for y, row in enumerate(mask):
        for x, key in enumerate(row):
            if key != "." and (key != "#" or pose.rows[y][x] == "#"):
                draw.point((x, y), fill=first_ip.PALETTE[key])
    grip = (ox + 2 * (pose.dx + pose.palm[0] + 1), oy + 2 * (pose.palm[1] + 1))
    xy = scaled((ox + 2 * pose.dx, oy))
    return arm.resize((first_ip.W * 2 * S, first_ip.H * 2 * S), NEAREST), xy, grip


def add_quill(picture, nib, grip, end):
    native = Image.new("RGBA", (320, 180))
    art.quill(ImageDraw.Draw(native), *(tuple(map(round, p)) for p in (nib, grip, end)))
    native = native.resize(SIZE, NEAREST)
    picture.paste(native, (0, 0), native)


def reading_head(state, angle):
    # 镜头 1 的低头帧把瞳孔向下错一个原生像素。翻页时目光再向指尖收一格。
    _, head = art.actor_layers(2, 0, False)
    head = head.copy()
    d = ImageDraw.Draw(head)
    palette = first_ip.PALETTE
    x = 25 if state == "turn" else 26
    for col, row, key in ((26, 13, "w"), (26, 14, "w"), (x, 14, "#"), (x, 15, "#")):
        d.rectangle((2 * col, 2 * row, 2 * col + 1, 2 * row + 1), fill=palette[key])
    return head.rotate(angle, NEAREST, center=(41, 39)).resize((head.width * S, head.height * S), NEAREST)


def actor_and_paper(picture, state):
    head_angle = {"old": -3, "turn": -5, "enough": -2}[state]
    figure = Image.new("RGBA", (320, 180))
    art.seated_legs(figure)
    full = figure.resize(SIZE, NEAREST)
    picture.paste(full, (0, 0), full)
    desktop(picture)
    lamp = Image.new("RGBA", (320, 180))
    art.lamp_and_ink(lamp, 1.03 if state == "enough" else 0.97)
    lamp = lamp.resize(SIZE, NEAREST)
    picture.paste(lamp, scaled((7, -10)), lamp)
    # 桌面遮住膝盖。肩、胸、披肩站在桌沿前，手臂根部埋回原身形。
    figure = Image.new("RGBA", (320, 180))
    art.actor_upper(figure, BODY, 2, (0, 0), head_angle, rest_hand=False)
    torso = figure.resize(SIZE, NEAREST)
    picture.paste(torso, (0, 0), torso)
    open_notebook(ImageDraw.Draw(picture))
    paper_stack(picture, state)
    head = reading_head(state, head_angle)
    picture.paste(head, scaled(BODY), head)
    if state == "turn":
        target = folded_point(1.0, PAPER_H - 0.7, TURN_BEND)[0]
    elif state == "old":
        target = (153.0, 97.0)
    else:
        target = (160.0, 103.0)
    arm, xy, grip = compact_arm(target)
    if state == "enough":
        # 画完后手收回胸前，在第五格外提笔。羽片压在披肩的深色轮廓上。
        nib = (grip[0] + 7.8, grip[1] + 5.2)
        end = (grip[0] - 11.9, grip[1] - 7.6)
        add_quill(picture, nib, grip, end)
    else:
        add_quill(picture, (145.5, 110.5), (153, 114), (164, 118.5))
    picture.paste(arm, xy, arm)
    if state == "turn":
        d = ImageDraw.Draw(picture)
        tip = folded_point(2.6, PAPER_H, TURN_BEND)[0]
        stroke(d, [(grip[0] + 1, grip[1] + 1.5), tip], "#ebd09e", 0.65)
    return grip


def gloom(picture):
    # 冷烟的三个轮廓出自同一个叉。最细的烟脚用断开的像素带过去。
    overlay = Image.new("RGBA", SIZE)
    d = ImageDraw.Draw(overlay)
    root = paper_point(6.7, ROW_V[2])
    stroke(d, [(root[0] + 2, root[1] - 1), (180, 98), (184, 95), (186, 95)], (86, 73, 87, 122), 0.75)
    stroke(d, [(188, 94), (191, 92), (192, 89)], (86, 76, 91, 96), 0.8)
    for pts in (
        [(190, 86), (188, 84), (184, 84), (181, 81)],
        [(193, 85), (195, 82), (193, 79), (194, 75)],
        [(196, 87), (201, 85), (203, 82), (206, 80)],
    ):
        stroke(d, pts, (90, 79, 100, 116), 0.8)
    # 三段不同的烟头各有一个正在散开的孔隙。分散的冷色粒子留出墙面的暖色。
    curls = (
        (
            [
                (180, 81),
                (180, 79),
                (176, 78),
                (174, 75),
                (175, 73),
                (177, 72),
                (179, 73),
                (178, 75),
                (176.8, 75),
                (177.5, 76.5),
                (180.5, 76),
                (182, 74),
                (181, 71),
                (178, 70),
                (174.5, 70.5),
                (172.5, 73),
                (173, 76.5),
                (176, 79),
                (179, 80),
            ],
            [(173.7, 73.5), (175, 71.6), (177, 71.3)],
        ),
        (
            [
                (192, 76),
                (193, 73),
                (190, 72),
                (187, 69.5),
                (187, 67),
                (189, 64),
                (193, 64),
                (195, 65.5),
                (198, 65),
                (200, 67),
                (199, 70),
                (197, 71),
                (197.5, 68.8),
                (195.5, 68),
                (194, 69),
                (194, 70.5),
                (191.5, 69.5),
                (190.5, 68),
                (189.6, 69.5),
                (191, 71),
                (195, 72),
                (195, 74),
            ],
            [(188.5, 67.3), (190.2, 65.4), (192.5, 65.3)],
        ),
        (
            [
                (204, 81),
                (206, 78),
                (205, 76.5),
                (203, 76),
                (202, 74),
                (203, 72),
                (206, 71),
                (207, 68.8),
                (210, 69.5),
                (211, 71.5),
                (210, 74),
                (208.5, 74.5),
                (209, 72.5),
                (207.5, 72),
                (206, 73.5),
                (205, 73.7),
                (205.5, 75),
                (208, 76.2),
                (208, 78.7),
            ],
            [(203.2, 73.5), (205.7, 72.3), (207.2, 70.8)],
        ),
    )
    for outline, lit in curls:
        poly(d, outline, (66, 61, 80, 221))
        stroke(d, lit, (138, 125, 149, 215), 0.9)
    for x, y in ((170.5, 72), (183, 78), (186, 64), (195, 62.5), (202, 68.8), (211, 67.4), (211, 75.5)):
        stroke(d, [(x, y), (x + 0.6, y)], (122, 108, 133, 156), 0.65)
    picture.paste(overlay, (0, 0), overlay)


def scene(state):
    base = art.room()
    art.furniture(ImageDraw.Draw(base), desk_extension=16)
    im = base.resize(SIZE, NEAREST)
    actor_and_paper(im, state)
    if state == "old":
        gloom(im)
    return im


def render_reviews(folder: Path = OUTPUT):
    cues = [c for c in art.subtitle_cues(42.32) if c["start"] >= 29.60]
    captions = art.SubtitleLayer(cues)
    shade = art.vignette()
    folder.mkdir(parents=True, exist_ok=True)
    for time, filename, state in KEYS:
        x, y, width = BASE_CAMERA if state == "old" else CLOSE_CAMERA
        crop = tuple(k * S for k in (x, y, x + width, y + width * 9 / 16))
        frame = scene(state).resize((art.OUT_W, art.OUT_H), NEAREST, box=crop)
        rgb = (np.asarray(frame) * shade).astype("uint8")
        path = folder / filename
        Image.fromarray(captions.apply(rgb, time)).save(path)
        yield path


if __name__ == "__main__":
    for image in render_reviews():
        print(image)
