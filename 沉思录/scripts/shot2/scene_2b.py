"""2B 接在 2A v03 第 228 帧后。大白、实体书、机位和书房全部使用 A 的原场景。"""

from __future__ import annotations

from dataclasses import replace
from functools import lru_cache
import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw

import render_2a as previous
import preview_2a as art
import short_hand_2a as hands
import timeline_2a as t
import writing_2a as book
import checklist_2b as slip

START, END, FPS = 29.60, 42.32, t.FPS
FRAMES = math.ceil((END - START) * FPS)
LAST = t.FRAMES - 1
CAMERA = book.camera(LAST)
END_POSE = book.pose(LAST)
START_PEN = hands.pen(LAST, END_POSE)
REST = hands.supporting_hand(LAST, END_POSE)
NEAREST = Image.Resampling.NEAREST
PAPER = hands.paper_mask(0)
BIG_BOOK = PAPER[0].resize(slip.SIZE, NEAREST)
FUMES = ((98, (180.8, 82.6)), (106, (191.0, 76.5)), (114, (202.2, 82.0)))
WICK = (237.0, 73.0)


def character(f):
    # 抬眼找纸，纸翻回来才再次低头。体型、凳子和脚的落点直接继承 A。
    x, y, angle = t.path(
        f,
        (
            (0, (1.1, 0.8, -8)),
            (9, (1.1, 0.8, -8)),
            (35, (0.3, -1.3, -2)),
            (108, (0.3, -1.3, -2)),
            (134, (0.2, -2.2, 0)),
            (200, (0.2, -2.2, 0)),
            (233, (0.7, -1.0, -3)),
            (258, (1.0, -0.8, -4)),
            (337, (1.0, -0.8, -4)),
            (364, (0.3, -2.1, -1)),
        ),
    )
    blink = next(((1, 2, 2, 1)[f - i] for i in (68, 194, 353) if 0 <= f - i < 4), 0)
    return replace(END_POSE, head_shift=(x, y), head_angle=angle, blink=blink)


def far_target(f, p):
    if f < 18:
        return t.mix(REST, slip.pose(18).tab(), t.eased(f, 7, 18))
    if f < 59:
        return t.mix(p.tab(), REST, t.eased(f, 51, 59))
    if f < FLIP_GRAB:
        return t.mix(REST, slip.pose(FLIP_GRAB).tab(), t.eased(f, 195, FLIP_GRAB))
    if f < 225:
        return p.tab()
    # 纸越过平衡点时松手，让纸靠自重落回原处，手指不去追远边。
    return t.path(
        f,
        (
            (224, slip.pose(224).tab()),
            (233, (156.0, 101.8)),
            (245, (156.0, 101.8)),
            (252, (slip.WORK[0] - 0.9, slip.WORK[1] - 0.8)),
            (268, REST),
        ),
    )


FLIP_GRAB = 209


def mark_tip(f, p):
    for i, (a, b) in enumerate(slip.STROKES):
        if f <= b:
            return p.new_point(*slip.pen_uv(i, t.progress(f, a, b)))
        if i + 1 < len(slip.STROKES) and f < slip.STROKES[i + 1][0]:
            next_at = slip.STROKES[i + 1][0]
            u = t.eased(f, b, next_at)
            x, y = t.mix(p.new_point(*slip.pen_uv(i, 1)), p.new_point(*slip.pen_uv(i + 1, 0)), u)
            return x, y - 1.8 * math.sin(math.pi * u)
    last = p.new_point(*slip.pen_uv(3, 1))
    fifth = p.new_point(2.8, slip.ROWS[4])
    return t.mix(last, (fifth[0], fifth[1] - 2.0), t.eased(f, 339, 348))


def gesture(f, p):
    if f == 0:
        return START_PEN
    idle = t.path(
        f,
        (
            (0, START_PEN[0]),
            (26, (151.5, 98.5)),
            (92, (151.5, 98.5)),
            (111, (150.6, 98.0)),
            (157, (150.6, 98.0)),
            (210, (151.7, 98.6)),
            (244, (151.3, 98.3)),
        ),
    )
    (angle,) = t.path(
        f,
        (
            (0, (16.0,)),
            (28, (-5.0,)),
            (100, (-5.0,)),
            (124, (-10.0,)),
            (225, (-7.0,)),
            (262, (14.0,)),
            (274, (22.0,)),
            (283, (15.0,)),
            (295, (22.0,)),
            (304, (16.0,)),
            (317, (22.0,)),
            (326, (15.0,)),
            (339, (22.0,)),
            (350, (15.0,)),
            (369, (2.0,)),
        ),
    )
    if f < 248:
        g = idle
        tip = book.radial(g, book.NIB_LENGTH, angle)
    elif f < 262:
        target = p.new_point(*slip.pen_uv(0, 0))
        grip = book.radial(target, book.NIB_LENGTH, angle + 180)
        u = t.eased(f, 248, 262)
        g = t.mix(idle, grip, u)
        g = (g[0], g[1] - 1.6 * math.sin(math.pi * u))
        tip = book.radial(g, book.NIB_LENGTH, angle)
    else:
        tip = mark_tip(f, p)
        g = book.radial(tip, book.NIB_LENGTH, angle + 180)
        u = t.eased(f, 350, 371)
        g = t.mix(g, (153.0, 98.9), u)
        tip = book.radial(g, book.NIB_LENGTH, angle)
    return g, tip, book.radial(g, 12.8, angle + 174)


@lru_cache(maxsize=64)
def face_mask(view, blink, angle, offset):
    _, head = art.actor_layers(view, blink, False)
    rot = head.rotate(angle, NEAREST, center=(41, 39))
    m = Image.new("L", (320, 180))
    ox, oy = book.px(END_POSE.origin)
    m.paste(rot.getchannel("A"), (ox + offset[0], oy + offset[1]))
    return m.resize(slip.SIZE, NEAREST)


def hands_layer(f, p, person, paper_alpha):
    paper = ImageChops.lighter(PAPER[0], paper_alpha.resize((320, 180), NEAREST))
    thumb_surface = ImageChops.lighter(PAPER[1], paper)
    im = Image.new("RGBA", (320, 180))
    far, origin, far_grip = hands.sleeve(person, far_target(f, p), near=False, page=thumb_surface)
    # 远侧袖根在书后；举起薄纸时，只有扶着纸边的指腹越过书页。
    mask = hands.on_top_of_book(person, far, origin, thumb_surface)
    visible = ImageChops.invert(PAPER[0])
    fx, fy = far_grip
    ImageDraw.Draw(visible).rectangle((fx - 3, fy - 3, fx + 3, fy + 3), fill=255)
    ox, oy = origin
    reach = max(
        t.eased(f, 7, 20) * (1 - t.eased(f, 51, 59)), t.eased(f, 195, 209) * (1 - t.eased(f, 252, 268))
    )
    if reach:
        tucked = ImageChops.multiply(mask, visible.crop((ox, oy, ox + far.width, oy + far.height)))
        mask = Image.blend(mask, tucked, reach)
    im.paste(far, origin, mask)
    g, tip, end = gesture(f, p)
    near, origin, (gx, gy) = hands.sleeve(person, g, near=True, page=paper)
    im.paste(near, origin, near)
    d = ImageDraw.Draw(im)
    art.quill(d, book.px(tip), book.px(g), book.px(end))
    d.rectangle((gx - 2, gy - 2, gx + 1, gy + 1), fill=hands.ip.PALETTE["y"])
    return im.resize(slip.SIZE, NEAREST)


SMOKE = (
    (
        (-5, 1),
        (-5, -2),
        (-3, -3),
        (-2, -4),
        (1, -4),
        (3, -2),
        (2, 0),
        (0, 0),
        (1, -2),
        (-1, -2),
        (-2, 0),
        (-1, 2),
        (2, 3),
        (4, 3),
        (3, 5),
        (0, 5),
        (-2, 4),
        (-2, 2),
    ),
    (
        (-6, 0),
        (-6, -2),
        (-4, -3),
        (-3, -5),
        (0, -5),
        (2, -3),
        (4, -3),
        (6, -1),
        (6, 1),
        (4, 3),
        (2, 3),
        (3, 1),
        (4, 0),
        (2, -1),
        (1, 0),
        (1, 2),
        (-2, 2),
        (-3, 1),
        (-3, 3),
        (-1, 5),
        (-4, 4),
    ),
    (
        (-4, 2),
        (-4, 0),
        (-2, -1),
        (-3, -3),
        (-1, -4),
        (1, -4),
        (2, -5),
        (4, -4),
        (5, -2),
        (4, 0),
        (2, 1),
        (3, -1),
        (2, -2),
        (0, -1),
        (0, 1),
        (2, 2),
        (2, 4),
        (0, 5),
        (-2, 5),
        (-1, 3),
    ),
)


def ripple_radius(age):
    return max(0.0, min(70.0, age * 8.5))


def puff_hit(i):
    return slip.PULSES[i] + math.ceil(math.dist(WICK, FUMES[i][1]) / 8.5)


def smoke(f, picture, p):
    if not FUMES[0][0] <= f <= puff_hit(2) + 12:
        return
    sheet = Image.new("RGBA", slip.SIZE)
    d = ImageDraw.Draw(sheet)
    cross = p.point(3.0, slip.ROWS[2])
    for i, (born, anchor) in enumerate(FUMES):
        hit = puff_hit(i)
        dissolve = t.eased(f, hit, hit + 11)
        if f < born or dissolve >= 1:
            continue
        rise = t.eased(f, born, born + 16)
        x, y = t.mix(cross, anchor, rise)
        y -= 0.6 * math.sin((f - born) * 0.13) * rise + 2.0 * dissolve
        x += 0.4 * math.sin((f - born) * 0.11) * rise + 2.0 * dissolve
        scale = (0.20 + 0.74 * rise) * (1 - 0.55 * dissolve)
        alpha = round(226 * (1 - dissolve) * min(1.0, (f - born + 1) / 5))

        def pts(coords):
            return [slip.xy((x + u * scale, y + v * scale)) for u, v in coords]

        if 0.16 < rise and f < born + 33:
            a = t.mix(cross, (x, y), 0.30)
            b = t.mix(cross, (x, y), 0.60)
            d.line(
                [slip.xy(a), slip.xy((b[0] + 1.2, b[1])), slip.xy((x, y + 2))],
                fill=(79, 69, 87, round(alpha * 0.45)),
                width=2,
            )
        d.polygon(pts(SMOKE[i]), fill=(59, 55, 72, alpha))
        d.line(pts(((-3, -1), (-2, -2), (0, -3), (1, -2))), fill=(128, 116, 138, alpha), width=3)
        d.line(pts(((-1, 3), (0, 4), (2, 3))), fill=(91, 79, 99, alpha), width=2)
        if dissolve:
            for j, (dx, dy) in enumerate(((-4, -2), (1, -5), (4, 1))):
                a = x + dx * (1 + dissolve)
                b = y + dy - 3 * dissolve
                d.rectangle(
                    (*slip.xy((a, b)), *slip.xy((a + 0.7, b + 0.7))), fill=(212, 167 + 5 * j, 109, alpha)
                )
    picture.paste(sheet, (0, 0), sheet)


@lru_cache(maxsize=1)
def radial_field():
    yy, xx = np.ogrid[:180, :320]
    return np.hypot(xx - WICK[0], yy - WICK[1]).astype(np.float32)


def illuminate(picture, f, extra_glow=None):
    phase = LAST + f
    flicker = 0.006 * np.sin(phase * 0.29) + 0.004 * np.sin(phase * 0.47)
    gain = 1 + flicker * np.clip(1 - previous.LAMP_DISTANCE / 120, 0, 1)
    glow = np.zeros((180, 320), np.float32)
    for start in slip.PULSES:
        age = f - start
        if 0 <= age <= 14:
            position = ripple_radius(age)
            ring = np.clip(1 - abs(radial_field() - position) / 11, 0, 1)
            glow += ring * min(1.0, age / 2, (15 - age) / 5)
    glow += 0.24 * t.eased(f, 345, 371) * np.clip(1 - radial_field() / 93, 0, 1)
    if extra_glow is not None:
        glow += extra_glow
    g = gain[:, :, None] + glow[:, :, None] * np.array((0.109, 0.074, 0.018), np.float32)
    pix = np.asarray(picture).reshape(180, slip.S, 320, slip.S, 3)
    return Image.fromarray(
        np.clip(pix * g[:, None, :, None, :], 0, 255).astype("uint8").reshape(180 * slip.S, 320 * slip.S, 3)
    )


def stage(f, *, face_in_front=False):
    base = previous.set_background("v03").copy()
    art.lamp_and_ink(base, *previous.flame(LAST + f))
    person = character(f)
    p = slip.pose(f)
    art.actor_body(
        base,
        book.px(person.origin),
        person.view,
        book.px(person.head_shift),
        round(person.head_angle),
        person.blink,
        rest_hand=False,
    )
    d = ImageDraw.Draw(base)
    book.draw_book(d)
    book.ink(d, LAST)
    if face_in_front:
        art.place_head(
            base,
            book.px(person.origin),
            person.view,
            book.px(person.head_shift),
            round(person.head_angle),
            person.blink,
        )
    picture = base.resize(slip.SIZE, NEAREST)
    face = face_mask(person.view, person.blink, round(person.head_angle), book.px(person.head_shift))
    alpha = slip.lay_down(f, picture, p, BIG_BOOK, face)
    arms = hands_layer(f, p, person, alpha)
    picture.paste(arms, (0, 0), arms)
    smoke(f, picture, p)
    return illuminate(picture, f)
