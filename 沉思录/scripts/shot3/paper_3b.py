"""同一张清单的笔迹和翻面。笔尖、新墨、纸边与指腹共用纸上的坐标。"""

from __future__ import annotations

from functools import lru_cache
import math

import numpy as np
from PIL import Image, ImageDraw

import scene_3a as a
from scene_3a import desk, slip, t


START = a.END
FPS = a.FPS


def at(seconds):
    return math.ceil(round((seconds - START) * FPS, 8))


PEN_IN = at(82.12)
CHECK_START, CHECK_END = at(82.72), at(83.20)
FIFTH_READY = at(83.61)
X1_START, X1_END = at(84.72), at(84.91)
X2_START, X2_END = at(84.99), at(85.18)
LIFT, PARK = at(86.12), at(86.58)
GRAB, FLIP, FLAT, OPEN_FINGERS, OUT = at(87.04), at(87.14), at(87.66), at(87.80), at(88.24)
ROW5 = slip.ROWS[4]
X1 = ((1.5, ROW5 - 0.93), (4.45, ROW5 + 0.87))
X2 = ((1.5, ROW5 + 0.87), (4.45, ROW5 - 0.93))
REST = (160.1, 113.55)
PEN_LENGTH = 12.2
GRIP_LENGTH = 5.2
GRAB_UV = (slip.W - 0.4, slip.H - 1.8)


def check_uv(frame):
    return slip.pen_uv(3, t.progress(frame, CHECK_START, CHECK_END))


def cross_uv(frame, start, end, endpoints):
    return t.mix(*endpoints, t.progress(frame, start, end))


def nib_on_paper(frame):
    if CHECK_START <= frame <= CHECK_END:
        return a.PAPER.point(*check_uv(frame))
    if X1_START <= frame <= X1_END:
        return a.PAPER.point(*cross_uv(frame, X1_START, X1_END, X1))
    if X2_START <= frame <= X2_END:
        return a.PAPER.point(*cross_uv(frame, X2_START, X2_END, X2))
    return None


def arc(f, start, end, p, q, rise):
    u = t.eased(f, start, end)
    x, y = t.mix(p, q, u)
    return x, y - rise * math.sin(math.pi * u)


def nib(frame):
    contact = nib_on_paper(frame)
    if contact is not None:
        return contact
    if frame < CHECK_START:
        return arc(frame, PEN_IN, CHECK_START, (167.8, 128.2), a.PAPER.point(*check_uv(CHECK_START)), 1.45)
    if frame < X1_START:
        ready = a.PAPER.point(*X1[0])
        if frame < FIFTH_READY:
            return arc(
                frame,
                CHECK_END,
                FIFTH_READY,
                a.PAPER.point(*check_uv(CHECK_END)),
                (ready[0], ready[1] - 0.71),
                1.05,
            )
        land = t.eased(frame, X1_START - 7, X1_START)
        return ready[0] + (1 - land) * 0.25 * math.sin((frame - FIFTH_READY) * 0.86), ready[1] - (
            1 - land
        ) * 0.71
    if frame < X2_START:
        return arc(frame, X1_END, X2_START, a.PAPER.point(*X1[-1]), a.PAPER.point(*X2[0]), 1.06)
    finish = a.PAPER.point(*X2[-1])
    if frame < LIFT:
        return finish[0], finish[1] - 0.52 * t.eased(frame, X2_END, X2_END + 4)
    return arc(frame, LIFT, PARK, (finish[0], finish[1] - 0.52), REST, 2.35)


def pen_pose(frame):
    point = nib(frame)
    angle = t.path(
        frame,
        (
            (PEN_IN, (130.0,)),
            (CHECK_START, (152.0,)),
            (CHECK_END, (141.0,)),
            (X1_START, (151.0,)),
            (X1_END, (144.0,)),
            (X2_END, (153.0,)),
            (LIFT, (153.0,)),
            (PARK, (166.0,)),
        ),
    )[0]
    ux, uy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    grip = point[0] + GRIP_LENGTH * ux, point[1] + GRIP_LENGTH * uy
    end = point[0] + PEN_LENGTH * ux, point[1] + PEN_LENGTH * uy
    return point, grip, end


def paper_turn(frame):
    return math.pi * t.eased(frame, FLIP, FLAT)


def project(u, v, angle):
    middle = slip.W / 2
    across = middle + (u - middle) * math.cos(angle)
    height = u * math.sin(angle)
    x, y = a.PAPER.point(across, v)
    return x, y - 0.48 * height


def pinched(frame):
    return project(*GRAB_UV, paper_turn(frame))


def fingertips(frame):
    if frame <= PARK:
        return pen_pose(frame)[1]
    if frame < GRAB:
        return t.path(
            frame,
            (
                (PARK, pen_pose(PARK)[1]),
                (PARK + 6, (162.2, 116.7)),
                (GRAB - 4, (179.3, 114.9)),
                (GRAB, pinched(GRAB)),
            ),
        )
    if frame <= OPEN_FINGERS:
        return pinched(frame)
    return t.path(
        frame,
        ((OPEN_FINGERS, pinched(OPEN_FINGERS)), (OPEN_FINGERS + 4, (165.8, 114.1)), (OUT, (168.0, 134.0))),
    )


def pen_layer(frame):
    layer = Image.new("RGBA", slip.SIZE)
    x, grip, tail = pen_pose(min(frame, PARK))
    draw = ImageDraw.Draw(layer)
    coords = [slip.xy(p) for p in (x, grip, tail)]
    draw.line(coords, fill="#202531", width=7)
    draw.line(coords[1:], fill="#4a5363", width=4)
    draw.line([slip.xy((v, w - 0.42)) for v, w in (grip, tail)], fill="#7d8898", width=2)
    tip = t.mix(x, grip, 0.41)
    draw.line([slip.xy(x), slip.xy(tip)], fill="#a5aeae", width=3)
    draw.point(slip.xy(x), fill="#29242a")
    draw.line([slip.xy(t.mix(grip, tail, 0.68)), slip.xy(t.mix(grip, tail, 0.95))], fill="#9ba6b4", width=2)
    return layer


@lru_cache(maxsize=1)
def paper_art():
    original = a.original_sheet()
    bounds = original.getchannel("A").getbbox()
    strip = np.asarray(original.crop(bounds)).copy()
    strip[:, :, :3] = (np.clip(strip[:, :, :3].astype(np.float32) * 1.11, 0, 255)).astype(np.uint8)
    face = Image.fromarray(strip)
    back = Image.new("RGBA", face.size, "#a1afbe")
    edge = face.getchannel("A")
    d = ImageDraw.Draw(back)

    def local(p):
        x, y = slip.xy(p)
        return x - bounds[0], y - bounds[1]

    marks = [
        a.PAPER.point(u, v) for u, v in ((0.3, 0.3), (17.7, 0.3), (17.7, 19.7), (0.3, 19.7), (0.3, 0.3))
    ]
    d.line([local(v) for v in marks], fill="#788897", width=2, joint="curve")
    # 背面一条纸纤维折痕，原有格线和墨迹被纸张遮住。
    for du, dv, length in ((2.8, 4.3, 7.5), (8.7, 13.2, 6.0), (1.3, 17.0, 8.7)):
        d.line(
            [local(a.PAPER.point(du, dv)), local(a.PAPER.point(du + length, dv + 0.31))],
            fill="#98a7b5",
            width=1,
        )
    back.putalpha(edge)
    return face, back, bounds


def marked_face(frame):
    front, _, box = paper_art()
    if frame < CHECK_START:
        return front
    face = front.copy()
    draw = ImageDraw.Draw(face)

    def mark(points, color, width):
        x, y = box[:2]
        draw.line(
            [(u - x, v - y) for u, v in [slip.xy(a.PAPER.point(*p)) for p in points]],
            fill=color,
            width=width,
            joint="curve",
        )

    q = t.progress(frame, CHECK_START, CHECK_END)
    check = [slip.pen_uv(3, 0)]
    if q > 0.32:
        check.append(slip.pen_uv(3, 0.32))
    check.append(check_uv(frame))
    mark(check, "#3c504c", 3)
    red = t.eased(frame, X2_END + 1, X2_END + 9)
    color = tuple(round(u + (v - u) * red) for u, v in zip((60, 80, 76), (226, 112, 97)))
    if frame >= X1_START:
        mark((X1[0], cross_uv(frame, X1_START, X1_END, X1)), color, 3)
    if frame >= X2_START:
        mark((X2[0], cross_uv(frame, X2_START, X2_END, X2)), color, 3)
    return face


@lru_cache(maxsize=30)
def _paper_layer(write_frame, turn_frame):
    angle = paper_turn(turn_frame)
    face, back, bounds = paper_art()
    layer = Image.new("RGBA", slip.SIZE)
    if turn_frame <= FLIP:
        layer.paste(marked_face(write_frame), bounds[:2])
        return layer
    origin = np.asarray(project(0, 0, angle))
    h = np.asarray(project(1, 0, angle)) - origin
    v = np.asarray(project(0, 1, angle)) - origin
    projection = np.array([h, v]).T
    det = float(np.linalg.det(projection))
    corners = [project(u, v, angle) for u, v in ((0, 0), (slip.W, 0), (slip.W, slip.H), (0, slip.H))]
    if abs(det) < 0.018:
        line = sorted(corners, key=lambda p: p[0])
        ImageDraw.Draw(layer).line([slip.xy(line[0]), slip.xy(line[-1])], fill="#97a6b6", width=3)
        return layer
    src_corner = np.asarray(a.PAPER.point(0, 0))
    src_axes = np.array(
        [np.asarray(a.PAPER.point(1, 0)) - src_corner, np.asarray(a.PAPER.point(0, 1)) - src_corner]
    ).T
    matrix = src_axes @ np.linalg.inv(projection)
    x, y = zip(*corners)
    left, top = math.floor(min(x) * slip.S) - 10, math.floor(min(y) * slip.S) - 7
    right, bottom = math.ceil(max(x) * slip.S) + 10, math.ceil(max(y) * slip.S) + 7
    offset = (
        src_corner * slip.S - np.asarray(bounds[:2]) + matrix @ (np.array((left, top)) - origin * slip.S)
    )
    coeff = (matrix[0, 0], matrix[0, 1], offset[0], matrix[1, 0], matrix[1, 1], offset[1])
    tex = marked_face(write_frame) if det > 0 else back
    patch = tex.transform(
        (right - left, bottom - top), Image.Transform.AFFINE, coeff, Image.Resampling.NEAREST
    )
    if abs(math.sin(angle)) > 0.01:
        alpha = patch.getchannel("A")
        patch = Image.blend(patch, Image.new("RGBA", patch.size, "#506279"), 0.20 * math.sin(angle))
        patch.putalpha(alpha)
    layer.paste(patch, (left, top))
    return layer


def paper_layer(frame):
    # 静止的纸面只合成一次。同一张纸结束翻面后始终留在原来的桌面投影内。
    write_frame = min(frame, X2_END + 9)
    if frame < CHECK_START:
        write_frame = 0
    elif CHECK_END < frame < X1_START:
        write_frame = CHECK_END
    return _paper_layer(write_frame, min(max(frame, FLIP), FLAT))


def hands(frame, bottom):
    sleeve, skin = desk.blank(), desk.blank()
    if PEN_IN <= frame < OUT:
        pt = fingertips(frame)
        desk.hand(skin, pt, origin=(pt[0] + 1.5, bottom + 1), sleeve_layer=sleeve)
    return sleeve.resize(slip.SIZE, desk.NEAREST), skin.resize(slip.SIZE, desk.NEAREST)


def thumb(world, frame):
    if PEN_IN <= frame <= PARK:
        x, y = fingertips(frame)
        d = ImageDraw.Draw(world)
        d.polygon(
            [
                slip.xy(p)
                for p in (
                    (x - 1.45, y + 0.82),
                    (x - 0.50, y - 0.12),
                    (x + 0.65, y + 0.29),
                    (x + 0.29, y + 1.23),
                    (x - 0.77, y + 1.44),
                )
            ],
            fill="#e1b489",
        )
