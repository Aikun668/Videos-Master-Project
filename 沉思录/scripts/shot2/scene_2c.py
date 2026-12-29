"""2C 续 B 末帧。全段使用书桌的世界坐标，摄像机只在取景时移动。"""

from __future__ import annotations

from dataclasses import replace
import math
import numpy as np
from PIL import Image, ImageChops, ImageDraw

import scene_2b as b
from scene_2b import art, book, hands, previous, slip, t
import medicine_2c as med

START, END, FPS = b.END, 53.68, b.FPS
FRAMES = math.ceil((END - START) * FPS)
LAST = b.FRAMES - 1
OPENING = b.character(LAST)
SHEET = slip.pose(LAST)
OPEN_PEN = b.gesture(LAST, SHEET)
WRITE, WRITTEN, PARK = 46, 135, 211
REST_GRIP = (162.8, 102.0)
REST_ANGLE = 158.0
Y, X = np.ogrid[:180, :320]


def camera(f):
    # 取景变化缓进缓出；抽屉拉开时视线跟到桌沿，人物和道具始终一起移动。
    return t.path(
        f,
        (
            (0, b.CAMERA),
            (14, b.CAMERA),
            (56, (94.2, 48.5, 245.4, 133.55)),
            (86, (94.2, 48.5, 245.4, 133.55)),
            (133, b.CAMERA),
            (203, b.CAMERA),
            (250, (104.5, 58.4, 243.5, 136.5875)),
        ),
    )


def person(f):
    ox, oy = t.path(
        f,
        (
            (0, OPENING.origin),
            (192, OPENING.origin),
            (218, (114.3, 58.1)),
            (238, (115.3, 61.6)),
            (247, (115.4, 62.1)),
            (289, (115.0, 61.4)),
            (315, (114.2, 58.3)),
        ),
    )
    hx, hy, angle = t.path(
        f,
        (
            (0, (0.3, -2.1, -1.0)),
            (13, (0.3, -2.1, -1.0)),
            (36, (0.7, -0.9, -4.0)),
            (127, (0.7, -0.9, -4.0)),
            (152, (0.25, -2.35, 0.0)),
            (196, (0.25, -2.35, 0.0)),
            (238, (0.8, -1.3, -3.0)),
            (283, (0.9, -0.8, -4.0)),
            (315, (0.4, -1.9, -1.0)),
        ),
    )
    blink = next(((1, 2, 2, 1)[f - i] for i in (78, 180, 325) if 0 <= f - i < 4), 0)
    return replace(OPENING, origin=(ox, oy), head_shift=(hx, hy), head_angle=angle, blink=blink)


def line_progress(f):
    if f < 89:
        return 0.65 * t.eased(f, WRITE, 89)
    return 0.65 + 0.35 * t.eased(f, 89, WRITTEN)


def line_point(q):
    # 在原来四行之后空出一行。墨迹和笔尖共用右页的坐标系。
    return book.page_point(3.0 + 10.1 * q, 4.55 + 0.19 * math.sin(4 * math.pi * q), 0.9)


def writing_contact(q):
    return not (0.27 < q < 0.35 or 0.68 < q < 0.76)


def ink(f):
    im = Image.new("RGBA", slip.SIZE)
    if f < WRITE:
        return im
    progress = line_progress(f)
    d = ImageDraw.Draw(im)
    last = None
    for step in range(math.ceil(72 * progress) + 1):
        q = min(step / 72, progress)
        if writing_contact(q):
            p = slip.xy(line_point(q))
            if last is None:
                d.point(p, fill="#584037")
            else:
                d.line((last, p), fill="#584037", width=3)
            last = p
        else:
            last = None
    return im


def pen(f):
    if f == 0:
        return OPEN_PEN
    q = line_progress(f)
    x, y = line_point(q)
    angle = 14.0 + 13.0 * q
    if f < WRITE:
        u = t.eased(f, 6, 24)
        x, y = t.mix(OPEN_PEN[1], (x, y - 0.9), u)
        y -= 0.9 * math.sin(math.pi * u)
        y += 0.9 * t.eased(f, 39, WRITE)
        angle = 2.0 + 12.0 * u
    elif f <= WRITTEN:
        if not writing_contact(q):
            y -= 0.42
    elif f <= 184:
        y -= 3.1 * t.eased(f, WRITTEN, 149)
        angle -= 10.0 * t.eased(f, WRITTEN, 149)
    else:
        # 把笔翻到掌外再轻放。羽端沿身体下方绕过，最后两端都靠在书上。
        hold = book.radial((x, y - 3.1), book.NIB_LENGTH, 197.0)
        grip = t.path(f, ((184, hold), (195, (157.9, 104.1)), (205, (162.3, 103.7)), (PARK, REST_GRIP)))
        (angle,) = t.path(
            f, ((184, (17.0,)), (194, (-44.0,)), (202, (-112.0,)), (PARK, (REST_ANGLE - 360.0,)))
        )
        return grip, book.radial(grip, book.NIB_LENGTH, angle), book.radial(grip, 12.8, angle + 174)
    grip = book.radial((x, y), book.NIB_LENGTH, angle + 180)
    return grip, (x, y), book.radial(grip, 12.8, angle + 174)


def near_target(f):
    if f <= PARK:
        return pen(f)[0]
    if f < med.OPEN:
        return t.path(f, ((PARK, REST_GRIP), (PARK + 4, (163.8, 102.8)), (med.OPEN, med.handle(med.OPEN))))
    if f <= med.STOP:
        return med.handle(f)
    if f < med.PICK:
        return t.path(
            f, ((med.STOP, med.handle(med.STOP)), (252, (163.0, 117.4)), (med.PICK, med.fingers(med.PICK)))
        )
    return med.fingers(f)


def far_target(f):
    return t.path(
        f,
        (
            (0, b.REST),
            (155, b.REST),
            (211, (145.6, 101.4)),
            (249, (146.4, 104.2)),
            (289, (146.4, 104.2)),
            (315, (145.8, 100.6)),
        ),
    )


def window_shadow(f):
    if f <= 151:
        return np.zeros((180, 320), np.float32)
    front = 76 + 91 * t.eased(f, 151, 183) - 1.8 * t.eased(f, 183, 190)
    edge = front + 0.14 * (Y - 91)
    top = 48.0 + 0.28 * (X - 84)
    bottom = 103.0 - 0.115 * (X - 84)
    wedge = (
        np.clip((Y - top) / 2.6, 0, 1) * np.clip((bottom - Y) / 2.2, 0, 1) * np.clip((edge - X) / 2.4, 0, 1)
    )
    # 影落在墙和桌上；前缘与从灯芯量起的暖光边界相切。
    warm_edge = np.clip((b.radial_field() - 74.0) / 2.0, 0, 1)
    slit = np.clip(abs((X - 0.75 * Y - 15) % 27 - 13.5) / 3.3, 0, 1)
    return (np.rint(wedge * warm_edge * (0.31 + 0.29 * slit) * t.eased(f, 151, 166) * 14) / 14).astype(
        np.float32
    )


def glow(f):
    flutter = math.sin(math.pi * t.progress(f, 31, 43) * 2) * (1.2 if 31 <= f <= 43 else 0.0)
    dist = np.hypot(X - b.WICK[0] - flutter, Y - b.WICK[1])
    return (
        1.4 * t.eased(f, 96, 126) * np.clip(1 - dist / 116, 0, 1)
        + 0.6 * flutter * np.clip(1 - dist / 100, 0, 1)
    ).astype(np.float32)


def arm_layer(actor, target, near, paper):
    sleeve, origin, grip = hands.sleeve(actor, target, near=near, page=paper)
    im = Image.new("RGBA", (320, 180))
    mask = sleeve if near else hands.on_top_of_book(actor, sleeve, origin, paper)
    im.paste(sleeve, origin, mask)
    return im.resize(slip.SIZE, b.NEAREST), grip


def desk(actor, shadow, flame, writing_frame, sheet=SHEET, red=None):
    base = previous.set_background("v03").copy()
    if shadow.any():
        c = np.asarray(base).astype(np.float32)
        base = Image.fromarray(
            (c * (1 - shadow[:, :, None]) + np.array((41, 49, 72)) * shadow[:, :, None]).astype(np.uint8)
        )
    art.lamp_and_ink(base, *flame)
    origin = book.px(actor.origin)
    offset = book.px(actor.head_shift)
    angle = round(actor.head_angle)
    art.actor_body(base, origin, actor.view, offset, angle, actor.blink, rest_hand=False)
    d = ImageDraw.Draw(base)
    book.draw_book(d)
    book.ink(d, b.LAST)
    art.place_head(base, origin, actor.view, offset, angle, actor.blink)
    picture = base.resize(slip.SIZE, b.NEAREST)
    writing = ink(writing_frame)
    picture.paste(writing, (0, 0), writing)
    face = Image.new("L", (320, 180))
    head = art.actor_layers(actor.view, actor.blink, False)[1].rotate(angle, b.NEAREST, center=(41, 39))
    face.paste(head.getchannel("A"), (origin[0] + offset[0], origin[1] + offset[1]))
    face = face.resize(slip.SIZE, b.NEAREST)
    paper_alpha = slip.lay_down(LAST, picture, sheet, b.BIG_BOOK, face, red)
    paper = ImageChops.lighter(b.PAPER[0], paper_alpha.resize((320, 180), b.NEAREST))
    return picture, paper, face, paper_alpha


def stage(f):
    if f == 0:
        return b.stage(LAST, face_in_front=True)
    height, lean = previous.flame(b.LAST + LAST + f)
    lean += round(2.2 * math.sin(math.pi * t.progress(f, 31, 43) * 2))
    actor = person(f)
    picture, paper, face, _ = desk(actor, window_shadow(f), (height, lean), f)
    far, _ = arm_layer(actor, far_target(f), False, ImageChops.lighter(b.PAPER[1], paper))
    picture.paste(far, (0, 0), far)
    tray = med.drawer(f)
    picture.paste(tray, (0, 0), tray)
    near, palm = arm_layer(actor, near_target(f), True, paper)
    quill = Image.new("RGBA", (320, 180))
    d = ImageDraw.Draw(quill)
    grip, tip, end = pen(f)
    art.quill(d, book.px(tip), book.px(grip), book.px(end))
    quill = quill.resize(slip.SIZE, b.NEAREST)
    if f > PARK:
        picture.paste(quill, (0, 0), ImageChops.subtract(quill.getchannel("A"), face))
    picture.paste(near, (0, 0), near)
    if f <= PARK:
        picture.paste(quill, (0, 0), quill)
    prop = med.sponge_and_liquid(f)
    picture.paste(prop, (0, 0), prop)
    px, py = palm
    ImageDraw.Draw(picture).rectangle(
        ((px - 2) * slip.S, (py - 2) * slip.S, (px + 2) * slip.S - 1, (py + 2) * slip.S - 1),
        fill=hands.ip.PALETTE["y"],
    )
    return b.illuminate(picture, LAST + f, glow(f))
