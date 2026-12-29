"""3A 用同一张冷光清单硬切进现代桌面，灯的变化跟随句内触发词。"""

from __future__ import annotations

from functools import lru_cache
import math
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shot2"))
import scene_2d as ancient  # noqa: E402
from scene_2d import slip, t  # noqa: E402

import modern_desk as desk


START, END, FPS = ancient.END, 78.48, ancient.FPS
DURATION = round(END - START, 2)
FRAMES = math.ceil(DURATION * FPS)
ANCIENT_LAST = ancient.FRAMES - 1
PAPER = ancient.card(ANCIENT_LAST)
MATCH = ancient.camera(ANCIENT_LAST)
CARD_LIGHT = (178.5, 105.4)


def at(seconds):
    return math.ceil(round((seconds - START) * FPS, 8))


REVEAL_DONE = at(65.12)
PRINCIPLES, IMPROVEMENT = at(65.68), at(66.56)
STERN, SET_DOWN = at(68.16), at(68.8)
RING, RING_END = at(70.88), at(71.38)
SCREEN_ON = at(71.43)
HAND_IN, PICK_UP, PHONE_DOWN, LET_GO, HAND_OUT = (
    at(71.47),
    at(71.68),
    at(72.08),
    at(72.13),
    at(72.48),
)
REASONING = at(72.4)
WALL_REVEAL, WALL_GROW, RED_FLASH, WALL_FINAL = at(73.62), at(75.2), at(76.40), at(77.50)
WIDE = (88.0, 27.0, 271.0, 129.9375)
PHONE_VIEW = (98.0, 42.45, 243.0, 124.0125)
# 保留清单底边，同时给墙面留出一大片负空间。
END_VIEW = (95.0, 22.5, 279.0, 126.0)

Y, X = np.ogrid[: desk.SIZE[1], : desk.SIZE[0]]
X = X.astype(np.float32) / desk.PIXELS
Y = Y.astype(np.float32) / desk.PIXELS


def camera(frame):
    return t.path(
        frame,
        (
            (0, MATCH),
            (6, MATCH),
            (REVEAL_DONE, WIDE),
            (at(67.52), WIDE),
            (at(69.90), (88.0, 29.0, 271.0, 131.9375)),
            (at(70.24), (88.0, 29.0, 271.0, 131.9375)),
            (RING - 2, PHONE_VIEW),
            (at(72.96), PHONE_VIEW),
            (at(73.69), END_VIEW),
        ),
    )


@lru_cache(maxsize=1)
def original_sheet():
    # 复用古罗马成片的纸面图层、冷光和色值。外侧的半透明投影在现代桌上重画。
    raw_mask = slip.surface(ANCIENT_LAST, PAPER, ancient.red(ANCIENT_LAST)).getchannel("A")
    mask = raw_mask.point(lambda alpha: 255 if alpha >= 239 else 0)
    card = ancient.stage(ANCIENT_LAST).convert("RGBA")
    card.putalpha(mask)
    return card


@lru_cache(maxsize=1)
def cross_stencil():
    texture = np.asarray(slip.texture("old", slip.EMPTY, ancient.red(ANCIENT_LAST)), dtype=np.int16)
    red_ink = (texture[:, :, 0] - texture[:, :, 1] > 70) & (texture[:, :, 1] < 112)
    alpha = Image.fromarray(red_ink.astype(np.uint8) * 255)
    return alpha.crop(alpha.getbbox())


def lamp_state(frame):
    lowered = t.eased(frame, STERN, SET_DOWN)
    target = t.path(
        frame,
        (
            (0, CARD_LIGHT),
            (REVEAL_DONE + 4, CARD_LIGHT),
            (PRINCIPLES + 1, (119.0, 93.5)),
            (PRINCIPLES + 12, (119.0, 93.5)),
            (IMPROVEMENT + 1, desk.ORNAMENT),
            (IMPROVEMENT + 11, desk.ORNAMENT),
            (at(67.5), CARD_LIGHT),
            (RING - 8, CARD_LIGHT),
            (RING, (122.0, 98.0)),
            (RING_END - 2, (122.0, 98.0)),
            (SCREEN_ON + 4, (desk.PHONE[0], 110.0)),
            (PHONE_DOWN, (desk.PHONE[0], 110.0)),
            (REASONING + 1, CARD_LIGHT),
        ),
    )
    return target, lowered, desk.lamp_pose(target, lowered)


def phone_turn(frame):
    return math.pi * t.eased(frame, PICK_UP, PHONE_DOWN)


def fingertips(frame):
    target = desk.phone_point(desk.PHONE_W - 0.35, desk.PHONE_H - 3.65, phone_turn(frame))
    if frame <= PICK_UP:
        return t.path(frame, ((HAND_IN, (desk.PHONE[0] + 1.8, 129.0)), (PICK_UP, target)))
    if frame <= LET_GO:
        return target
    return t.path(
        frame,
        (
            (LET_GO, target),
            (LET_GO + 4, (desk.PHONE[0] - 12.5, 117.0)),
            (HAND_OUT, (desk.PHONE[0] - 4.8, 129.0)),
        ),
    )


def lighting(target, lower, lamp, top, wall):
    tx, ty = target
    cone = np.clip(1 - (((X - tx) / (47.5 - 11 * lower)) ** 2 + ((Y - ty) / (18.0 - 3 * lower)) ** 2), 0, 1)
    tabletop = np.floor(cone * 7 + 0.04) / 7 * top
    # 锥心经过灯口，光束由灯口扩向桌面。墙上的弱反光随同一灯头变化。
    lx, ly = lamp.aperture
    dx, dy = tx - lx, ty - ly
    distance = dx * dx + dy * dy
    progress = ((X - lx) * dx + (Y - ly) * dy) / distance
    side = np.abs((X - lx) * dy - (Y - ly) * dx) / math.sqrt(distance)
    inner = 4.1 + np.maximum(progress, 0) * (30 - lower * 8)
    light_beam = np.clip(1.0 - side / inner, 0, 1) * (progress >= 0) * (progress < 0.95)
    beam = (np.floor(4 * light_beam) / 4) * (~top)
    wall_fill = np.clip(1 - ((X - (tx - 15)) / 108) ** 2 - ((Y - 54) / 48) ** 2, 0, 1) * wall
    return tabletop, beam, wall_fill


def wall_cross(image, frame, wall, strength=1.0):
    opacity = strength * t.eased(frame, WALL_REVEAL, WALL_REVEAL + 14)
    if opacity == 0:
        return
    growth = np.clip((frame - WALL_GROW) / (WALL_FINAL - WALL_GROW), 0, 1)
    scale = 0.40 + 1.15 * math.floor(growth * 8) / 8
    size = round(49.5 * scale * desk.PIXELS), round(35.5 * scale * desk.PIXELS)
    stencil = cross_stencil().resize(size, desk.NEAREST)
    # 阴影固定在光源与红叉连线另一侧的墙面，只放大同一笔迹。
    cx, cy = desk.pt(145.0, 53.0)
    alpha = Image.new("L", desk.SIZE)
    alpha.paste(
        stencil.point(lambda shade: round(shade * opacity * 0.72)), (cx - size[0] // 2, cy - size[1] // 2)
    )
    clipped = ImageChops.multiply(alpha, Image.fromarray(wall.astype(np.uint8) * 255))
    image.paste("#131724", (0, 0, *image.size), clipped)


def prop_shadows(image, head, lower, frame, phone_offset=(0.0, 0.0)):
    layer = Image.new("RGBA", desk.SIZE)
    draw = ImageDraw.Draw(layer)
    lx, ly = head
    for x, y, radius, depth in (
        (*desk.ALARM, 8.5, 1.9),
        (*desk.ORNAMENT_FOOT, 11.5, 1.3),
        (*desk.LAMP_FOOT, 12.0, 2.2),
    ):
        dx = 3.5 * (x - lx) / max(16.0, y - ly) * (1 + 1.3 * lower)
        dy = 1.0 + 1.8 * lower
        desk.ellipse(draw, (x - radius, y - depth, x + radius, y + depth), (27, 28, 39, 106))
        desk.poly(
            draw,
            (
                (x - radius, y - 0.8),
                (x + radius * 0.7, y - 0.8),
                (x + radius + dx, y + dy),
                (x - radius + dx, y + dy + 1.4),
            ),
            (24, 27, 41, 52),
        )
    # 翻手机时，接触阴影留在桌面；边的投影与机身在空中的角度分开计算。
    yaw = phone_turn(frame)
    side = math.cos(yaw)
    x, y = (p + d for p, d in zip(desk.PHONE, phone_offset))
    end = x + desk.PHONE_W * side - 3.2
    desk.ellipse(draw, (min(x, end) - 7.0, y + 3.8, max(x, end) + 1.0, y + 11.15), (26, 27, 37, 104))
    image.paste(layer, (0, 0), layer.getchannel("A"))


def light_props(layer, target, lower, warmth=0.0):
    tx, ty = target
    mostly = np.clip(1 - ((X - tx) / 34.0) ** 2 - ((Y - ty) / 29.0) ** 2, 0, 1)
    amount = 0.12 + 0.24 * (np.floor(mostly * 5) / 5) + 0.08 * lower
    rgba = np.asarray(layer)
    rgb = rgba[:, :, :3].astype(np.float32)
    # 背光面的皮革、塑料和金属保留本色。照到时才随光斑增加冷色高光。
    reflected = t.mix((3.0, 8.0, 20.0), (54.0, 31.0, 4.0), warmth)
    tinted = rgb * (0.88 + amount[:, :, None]) + amount[:, :, None] * np.array(reflected, np.float32)
    output = np.dstack((np.clip(tinted, 0, 255).astype(np.uint8), rgba[:, :, 3]))
    return Image.fromarray(output)


def paint_sheet(image, frame, target):
    card = original_sheet()
    mask = card.getchannel("A")
    small = mask.resize(desk.SIZE, desk.NEAREST)
    shade = Image.new("L", desk.SIZE)
    shade.paste(small, (-1, 2))
    image.paste("#292e3a", (0, 0, *image.size), shade.point(lambda a: round(a * 0.56)))
    dst = image.resize(slip.SIZE, desk.NEAREST)
    brighten = 0.11 * t.eased(frame, REASONING - 2, REASONING + 7)
    if frame > REVEAL_DONE:
        distance = math.dist(target, CARD_LIGHT)
        brighten -= 0.23 * min(1.0, distance / 45)
    flash = max(0.0, math.sin(math.pi * t.progress(frame, RED_FLASH, RED_FLASH + 12) * 4)) * 0.32
    if brighten or flash:
        values = np.asarray(card).copy()
        rgb = values[:, :, :3].astype(np.float32)
        red_ink = rgb[:, :, 0] - rgb[:, :, 1] > 55
        rgb *= 1.0 + brighten
        rgb[red_ink, 0] += 25 * flash
        rgb[red_ink, 1:] -= 48 * flash
        values[:, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
        card = Image.fromarray(values)
    dst.paste(card, (0, 0), mask)
    return dst


def lit_room(target, lower, lamp, warmth=0.0):
    room, top, wall = desk.room()
    table, beam, indirect = lighting(target, lower, lamp, top, wall)
    light = table * (1 + 0.34 * lower) + beam * 0.44 + indirect * 0.37
    rgb = np.asarray(room).astype(np.float32)
    color = t.mix((27.0, 34.0, 52.0), (115.0, 77.0, 22.0), warmth)
    if warmth:
        # 暖灯在台面和墙上还有一层弱反射，聚光转向小克后仍留在房间里。
        rgb += (warmth * top)[:, :, None] * np.array((15.0, 7.0, -5.0), np.float32)
        rgb += (warmth * wall)[:, :, None] * np.array((12.0, 6.0, -3.0), np.float32)
    lit = Image.fromarray(
        np.clip(rgb + light[:, :, None] * np.array(color, np.float32), 0, 255).astype(np.uint8)
    )
    return lit


def place_props(lit, frame, target, lower, lamp, *, grade=None, phone_offset=(0.0, 0.0), warmth=0.0):
    prop_shadows(lit, lamp.aperture, lower, frame, phone_offset)
    props = desk.blank()
    desk.alarm(props, RING <= frame < RING_END, frame)
    desk.ornament(props)
    desk.phone(props, phone_turn(frame), SCREEN_ON <= frame < PHONE_DOWN, offset=phone_offset)
    props = light_props(props, target, lower, warmth)
    if grade is not None:
        props = grade(props)
    lit.paste(props, (0, 0), props.getchannel("A"))
    lamp_layer = desk.blank()
    cold = (232, 237, 246) if lower > 0.75 else (201, 214, 236)
    bulb = tuple(round(value) for value in t.mix(cold, (255, 225, 160), warmth))
    desk.lamp(lamp_layer, lamp, bulb)
    lit.paste(lamp_layer, (0, 0), lamp_layer.getchannel("A"))


def stage(frame):
    target, lower, lamp = lamp_state(frame)
    lit = lit_room(target, lower, lamp)
    wall_cross(lit, frame, desk.room()[2])
    place_props(lit, frame, target, lower, lamp)
    if HAND_IN < frame < HAND_OUT:
        hand_layer = desk.blank()
        desk.hand(hand_layer, fingertips(frame))
        lit.paste(hand_layer, (0, 0), hand_layer.getchannel("A"))
    return paint_sheet(lit, frame, target)
