"""现代书桌的像素静物。桌板、灯、手机铰转与投影使用同一套坐标。"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import math
import random

import numpy as np
from PIL import Image, ImageDraw


PIXELS = 2
SIZE = (320 * PIXELS, 180 * PIXELS)
NEAREST = Image.Resampling.NEAREST
INK = "#1c202b"
DESK_TOP = ((114, 79), (268, 99), (272, 102), (247, 131), (79, 109), (78, 106))
ALARM = (119.0, 97.0)
ORNAMENT = (223.5, 118.5)
ORNAMENT_FOOT = (ORNAMENT[0], 121.5)
PHONE = (140.2, 107.1)
PHONE_W, PHONE_H = 10.3, 15.5
LAMP_FOOT = (246.0, 106.0)


def pt(x, y):
    return round(x * PIXELS), round(y * PIXELS)


def poly(draw, points, fill):
    draw.polygon([pt(x, y) for x, y in points], fill=fill)


def line(draw, points, fill, width=0.5):
    draw.line([pt(x, y) for x, y in points], fill=fill, width=max(1, round(width * PIXELS)), joint="curve")


def rect(draw, box, fill):
    x, y, u, v = box
    draw.rectangle((*pt(x, y), *pt(u, v)), fill=fill)


def ellipse(draw, box, fill):
    x, y, u, v = box
    draw.ellipse((*pt(x, y), *pt(u, v)), fill=fill)


def blank():
    return Image.new("RGBA", SIZE)


@lru_cache(maxsize=1)
def room():
    image = Image.new("RGB", SIZE, "#2b2d3c")
    draw = ImageDraw.Draw(image)
    rect(draw, (0, 17, 319, 73), "#303241")
    rect(draw, (0, 74, 319, 143), "#2a2d39")
    rect(draw, (0, 144, 319, 179), "#252833")
    line(draw, ((0, 144), (319, 144)), "#232630", 2)
    line(draw, ((0, 142.5), (319, 142.5)), "#383945")

    # 左侧露一角深夜窄窗，墙的中央留给后半段的影子。
    rect(draw, (36, 23, 96, 75), "#202330")
    rect(draw, (39, 26, 93, 71), "#3b4151")
    rect(draw, (41, 28, 91, 69), "#252d40")
    rect(draw, (41, 56, 91, 69), "#23283a")
    poly(draw, ((49, 69), (49, 56), (56, 56), (56, 61), (63, 61), (63, 69)), "#1c2333")
    poly(draw, ((71, 69), (71, 53), (78, 53), (78, 59), (86, 59), (86, 69)), "#202737")
    for x, y in ((52, 60), (55, 64), (74, 58), (76, 63), (83, 64), (90, 61)):
        rect(draw, (x, y, x + 0.5, y + 0.5), "#545d72")
    line(draw, ((83, 27), (83, 70)), "#495060", 1.4)
    line(draw, ((40, 51), (93, 51)), "#3f4655", 1)
    rect(draw, (36, 72, 97.5, 74), "#4a4e5b")

    # 木炭灰层压桌板。前沿和侧边顺着同一个桌面透视，不另设会漂移的边框。
    poly(draw, ((82, 111), (88, 112), (88, 167), (82, 167)), "#232630")
    poly(draw, ((238, 130), (245, 130), (244, 171), (238, 171)), "#23252e")
    line(draw, ((240, 135), (240, 169)), "#3c404c", 0.7)
    poly(draw, ((79, 107), (247, 130), (272, 101), (272, 107), (247, 137), (79, 114)), "#242730")
    poly(draw, ((80, 109), (247, 132), (270, 105), (270, 108), (247, 136), (80, 113)), "#383b49")
    line(draw, ((80, 113), (247, 135.5), (269.5, 108)), "#2d303b")
    poly(draw, DESK_TOP, "#4b505d")
    top = Image.new("1", SIZE)
    poly(ImageDraw.Draw(top), DESK_TOP, 1)
    wall = Image.new("1", SIZE)
    poly(ImageDraw.Draw(wall), ((0, 0), (319.5, 0), (319.5, 105.7), (114, 79), (0, 64)), 1)
    grain = image.copy()
    surface = ImageDraw.Draw(grain)
    rng = random.Random(312)
    for _ in range(124):
        x, y = rng.randint(80, 271), rng.uniform(79, 133)
        length = rng.choice((1.2, 2.0, 2.5, 5.5, 8.0))
        line(surface, ((x, y), (x + length, y + length * 0.13)), rng.choice(("#4f5562", "#474d59")))
    image.paste(grain, (0, 0), top)
    draw = ImageDraw.Draw(image)
    line(draw, ((114, 79), (267, 99), (271, 102)), "#5b6070")
    line(draw, ((79, 108.4), (246.7, 131), (271.5, 102.3)), "#686b77", 0.65)
    line(draw, ((92, 111.7), (242, 132.1)), "#4f525f", 0.5)
    return image, np.asarray(top), np.asarray(wall)


@dataclass(frozen=True)
class Lamp:
    base: tuple[float, float]
    elbow: tuple[float, float]
    neck: tuple[float, float]
    aperture: tuple[float, float]
    direction: tuple[float, float]


def lamp_pose(target, lower):
    def from_joint(point, angle, length):
        rad = math.radians(angle)
        return point[0] + length * math.cos(rad), point[1] + length * math.sin(rad)

    base = (LAMP_FOOT[0], LAMP_FOOT[1] - 2.6)
    elbow = from_joint(base, -74 - 12 * lower, 31.7)
    neck = from_joint(elbow, -163 - 26 * lower, 32.5)
    dx, dy = target[0] - neck[0], target[1] - neck[1]
    length = math.hypot(dx, dy)
    axis = (dx / length, dy / length)
    return Lamp(base, elbow, neck, (neck[0] + axis[0] * 13, neck[1] + axis[1] * 13), axis)


def lamp(layer, pose, brightness):
    draw = ImageDraw.Draw(layer)
    x, y = LAMP_FOOT
    ellipse(draw, (x - 13, y - 4.5, x + 14, y + 4), INK)
    ellipse(draw, (x - 12, y - 5.5, x + 12, y + 1.5), "#505869")
    ellipse(draw, (x - 11, y - 5.7, x + 11, y + 0.75), "#656e81")
    line(draw, ((x - 8, y - 0.05), (x - 4, y + 0.65), (x + 6, y + 0.2)), "#8795a9", 0.75)
    rect(draw, (x + 4.8, y - 2.7, x + 7, y - 1.5), "#313746")
    line(draw, (pose.base, pose.elbow, pose.neck), INK, 4.9)
    line(draw, (pose.base, pose.elbow, pose.neck), "#535d70", 3.15)
    highlight = [(u - 0.6, v - 0.4) for u, v in (pose.base, pose.elbow, pose.neck)]
    line(draw, highlight, "#909cad", 0.7)
    for u, v in (pose.base, pose.elbow, pose.neck):
        ellipse(draw, (u - 2.4, v - 2.35, u + 2.4, v + 2.35), "#343a48")
        ellipse(draw, (u - 1.0, v - 1.0, u + 1.0, v + 1.0), "#a0a9b6")

    dx, dy = pose.direction
    x, y = pose.neck

    def metal(points, color):
        poly(draw, [(x + dx * u - dy * v, y + dy * u + dx * v) for u, v in points], color)

    metal(
        ((0, -3.7), (3.5, -4.55), (11.6, -8.4), (14.4, -8.1), (15, 8.1), (11.6, 8.4), (3, 4.7), (0, 3.45)),
        INK,
    )
    metal(
        ((1, -2.6), (4, -3.55), (12, -7.5), (13.8, -7.3), (13.8, 6.7), (10, 6.2), (4, 3.8), (1, 2.7)),
        "#60697b",
    )
    metal(((2, -2.4), (4, -3.1), (12, -7.1), (13.5, -7.0), (11.2, -5.5), (4, -2.35)), "#8f9aab")
    metal(((5, 3.8), (10, 6.2), (13.6, 6.8), (13.5, 3.85), (10, 3.3)), "#454c5d")
    metal(((13.1, -6.8), (14.8, -6.9), (14.8, 6.85), (13.1, 6.9)), "#374a62")
    metal(((13.9, -6.15), (14.8, -5.8), (15.05, 5.85), (13.9, 6.2)), brightness)


def alarm(layer, ringing, frame):
    draw = ImageDraw.Draw(layer)
    x, y = ALARM
    for side in (-1, 1):
        foot = x + side * 4.6
        line(draw, ((foot - side * 0.5, y - 2.6), (foot + side * 1.4, y - 0.2)), INK, 2.25)
        line(draw, ((foot, y - 2.4), (foot + side * 0.8, y - 1.2)), "#89919d", 0.8)
    ellipse(draw, (x - 9.4, y - 19, x + 9.4, y - 1.65), INK)
    ellipse(draw, (x - 8.7, y - 18.45, x + 8.3, y - 2.2), "#697584")
    ellipse(draw, (x - 7.8, y - 17.55, x + 7.65, y - 3.25), "#3f4958")
    ellipse(draw, (x - 7.1, y - 17.05, x + 7.1, y - 4.0), "#bab9ac")
    ellipse(draw, (x - 6.6, y - 16.75, x + 6.8, y - 4.8), "#d0cec0")
    for dx, dy in ((0, -5), (5.2, 0), (0, 4.6), (-5.2, 0)):
        rect(draw, (x + dx - 0.25, y - 10.5 + dy, x + dx + 0.3, y - 10.1 + dy), "#626d74")
    line(draw, ((x, y - 15.0), (x, y - 10.4), (x + 1.15, y - 7.2)), "#494653", 1)
    ellipse(draw, (x - 0.65, y - 11.15, x + 0.65, y - 9.85), "#343644")
    for side in (-1, 1):
        bell_x = x + side * 6
        amount = side * (0.65 if frame // 2 % 2 else -0.65) if ringing else 0
        line(draw, ((x + 3.5 * side, y - 16.5), (bell_x, y - 20.3 + amount)), INK, 1.55)
        poly(
            draw,
            (
                (bell_x - 3.7, y - 18.9 + amount),
                (bell_x - 2.9, y - 21.5 + amount),
                (bell_x - 1, y - 22.4 + amount),
                (bell_x + 2.2, y - 22.2 + amount),
                (bell_x + 3.55, y - 19.3 + amount),
            ),
            "#454d60",
        )
        line(
            draw,
            (
                (bell_x - 2.6, y - 20.7 + amount),
                (bell_x - 0.65, y - 21.7 + amount),
                (bell_x + 1.8, y - 21.45 + amount),
            ),
            "#9da8b9",
            0.85,
        )
        if ringing and frame % 5 < 4:
            line(draw, ((bell_x + side * 5, y - 22), (bell_x + side * 6, y - 24.0)), "#bdc8d6", 0.6)
    rect(draw, (x - 0.8, y - 20.65, x + 0.7, y - 19.05), "#717a8a")


@lru_cache(maxsize=1)
def ornament_sprite():
    path = Path(__file__).with_name("assets") / "小克.png"
    with Image.open(path) as source:
        rgba = source.convert("RGBA")
    # 清除透明背景里的零散像素，保留上传图的轮廓、眼睛和右侧黄色装饰。
    alpha = rgba.getchannel("A").point(lambda value: 255 if value >= 128 else 0)
    rgba.putalpha(alpha)
    cropped = rgba.crop(alpha.getbbox())
    width = 23
    height = round(width * cropped.height / cropped.width)
    return cropped.resize((width, height), NEAREST).resize((width * PIXELS, height * PIXELS), NEAREST)


def ornament(layer):
    sprite = ornament_sprite()
    x, bottom = pt(*ORNAMENT_FOOT)
    layer.alpha_composite(sprite, (x - sprite.width // 2, bottom - sprite.height + 1))


def phone_point(u, v, angle, offset=(0.0, 0.0)):
    # 以长边为支点。边抬离桌面后沿一条圆弧落到另一侧。
    horizontal = u * math.cos(angle)
    x = PHONE[0] + offset[0] + horizontal - 0.45 * v
    y = PHONE[1] + offset[1] + 0.14 * horizontal + 0.52 * v - 0.84 * u * math.sin(angle)
    return x, y


def phone(layer, angle, lit, *, offset=(0.0, 0.0)):
    draw = ImageDraw.Draw(layer)

    def edge(points, color, bottom=0.0):
        points = [phone_point(u, v, angle, offset) for u, v in points]
        poly(draw, [(x, y + bottom) for x, y in points], color)

    w, h = PHONE_W, PHONE_H
    full = (
        (0.0, 0.7),
        (0.75, 0.0),
        (w - 0.8, 0.0),
        (w, 0.7),
        (w, h - 0.9),
        (w - 0.8, h),
        (0.85, h),
        (0.0, h - 0.78),
    )
    edge(full, "#202432", 1.1)
    edge(full, "#171b25")
    # 纸面上的有向面积决定哪一面可见，垂直时只剩机身侧边。
    edge_angle = 0.583 * math.cos(angle) - 0.378 * math.sin(angle)
    if edge_angle > 0.02:
        edge(
            ((0.75, 0.85), (w - 0.76, 0.85), (w - 0.76, h - 0.85), (0.75, h - 0.85)),
            "#7fb9d0" if lit else "#333b4b",
        )
        edge(
            ((1.2, 1.35), (w - 1.25, 1.35), (w - 1.25, h - 1.15), (1.2, h - 1.15)),
            "#98cad9" if lit else "#3b4353",
        )
        if lit:
            edge(((2.0, 5), (w - 2, 5), (w - 2, 7.1), (2.0, 7.1)), "#c5dce5")
            edge(((2.4, 5.6), (5.5, 5.6), (5.5, 6.45), (2.4, 6.45)), "#758fa3")
        edge(((4.0, 1.2), (6.3, 1.2), (6.3, 1.9), (4.0, 1.9)), "#292c36")
    elif edge_angle < -0.02:
        edge(((0.75, 0.75), (w - 0.75, 0.75), (w - 0.75, h - 0.75), (0.75, h - 0.75)), "#50596b")
        edge(((1.35, 1.4), (4.25, 1.4), (4.25, 4.6), (1.35, 4.6)), "#2b3141")
        edge(((1.65, 1.7), (2.8, 1.7), (2.8, 2.85), (1.65, 2.85)), "#8a9aad")
        edge(((2.8, 3.15), (3.65, 3.15), (3.65, 4.05), (2.8, 4.05)), "#232b3d")


def hand(layer, fingertips, *, origin=(PHONE[0] - 4.0, 125.5), sleeve_layer=None):
    draw = ImageDraw.Draw(layer)
    x, y = fingertips
    ox, oy = origin
    wrist = draw if sleeve_layer is None else ImageDraw.Draw(sleeve_layer)
    # 从下方伸来的单段短袖，指节的前缘留在翻机的长边。
    poly(wrist, ((ox - 4.7, oy), (x - 3.1, y + 4.8), (x + 2.1, y + 3.65), (ox + 4.7, oy)), "#282432")
    poly(wrist, ((ox - 3.65, oy), (x - 2.7, y + 5.0), (x + 1.1, y + 4.25), (ox + 3.3, oy)), "#67586c")
    line(wrist, ((x - 2.8, y + 5.1), (x + 1.8, y + 4.15)), "#968296", 1.05)
    poly(
        draw,
        (
            (x - 2.8, y + 4.45),
            (x - 3.2, y + 2.6),
            (x - 1.6, y + 0.45),
            (x + 0.3, y - 0.7),
            (x + 1.65, y - 0.45),
            (x + 2.05, y + 1.05),
            (x + 1.5, y + 2.05),
            (x + 1.0, y + 3.9),
            (x - 1.8, y + 5.05),
        ),
        "#927462",
    )
    poly(
        draw,
        (
            (x - 2.4, y + 3.8),
            (x - 2.6, y + 2.45),
            (x - 1.3, y + 0.7),
            (x + 0.6, y - 0.3),
            (x + 1.2, y + 0.2),
            (x + 0.2, y + 1.65),
            (x + 1.0, y + 1.65),
            (x + 0.6, y + 3.5),
            (x - 1.75, y + 4.25),
        ),
        "#d9af8d",
    )
    line(draw, ((x - 1.65, y + 2.2), (x - 0.15, y + 0.75), (x + 0.72, y + 0.3)), "#ebc9a3", 0.6)
