"""3C 沿用 2D 药具。用实际绘制的轮廓找陶碗与手机的接触位置。"""

from __future__ import annotations

from functools import lru_cache
import math

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import scene_3b as previous
from scene_3a import ancient, desk, slip, t


med = ancient.med
START, FPS = previous.END, previous.FPS


def at(seconds):
    return math.ceil(round((seconds - START) * FPS, 8))


SLIDE_IN, TOUCH, PHONE_STOP, BOWL_STOP = at(98.13), at(98.92), at(99.29), at(99.58)
DRIP, RIPPLE_FIRST, RIPPLE_SECOND = at(100.91), at(102.72), at(103.76)
START_X, REST_X = 88.25, 139.25
PHONE_SHIFT = (13.5, -11.5)
BOWL_Y = 104.75
SLOPE = 0.131
REFERENCE_SPONGE = ancient.sponge(ancient.SETTLE)
REFERENCE_PRESSURE = ancient.pressure(ancient.SETTLE)
SPONGE_OFFSET = tuple(u - v for u, v in zip(REFERENCE_SPONGE, med.MOUTH))


def center_at(x):
    return x, BOWL_Y + SLOPE * (x - 90.0)


def bowl_center(frame):
    if frame <= TOUCH:
        # 入画时逐渐加速；碰到手机的一帧仍让手机留在原位。
        u = t.progress(frame, SLIDE_IN, TOUCH) ** 1.75
        return center_at(START_X + (CONTACT_X - START_X) * u)
    u = t.progress(frame, TOUCH, BOWL_STOP)
    # 碰撞吃掉一部分速度，继续滑到停稳。
    after_contact = 0.6 * (u + u * u - u**3) + 0.4 * u * u * (3 - 2 * u)
    return center_at(CONTACT_X + (REST_X - CONTACT_X) * after_contact)


def phone_offset(frame):
    d = t.progress(frame, TOUCH, PHONE_STOP)
    distance = 1.0 - (1.0 - d) ** 2.1
    return tuple(value * distance for value in PHONE_SHIFT)


@lru_cache(maxsize=22)
def bowl_art(center):
    layer = Image.new("RGBA", slip.SIZE)
    med.bowl(ImageDraw.Draw(layer), center, cast_shadow=False)
    return layer


@lru_cache(maxsize=23)
def phone_outline(offset=(0.0, 0.0)):
    layer = desk.blank()
    desk.phone(layer, math.pi, False, offset=offset)
    return layer.getchannel("A").resize(slip.SIZE, desk.NEAREST)


def overlap(mask, other):
    bounds = mask.getbbox()
    return bool(bounds and ImageChops.multiply(mask.crop(bounds), other.crop(bounds)).getbbox())


def contact_x():
    phone = phone_outline()
    # 依照实渲像素从左向右扫，取第一次相交前的最后一个接触位置。
    for quarter_pixel in range(round(START_X * slip.S) + 1, round(REST_X * slip.S) + 1):
        x = quarter_pixel / slip.S
        if overlap(bowl_art(center_at(x)).getchannel("A"), phone):
            return x - 1 / slip.S
    raise ValueError("陶碗的行进方向碰不到手机")


CONTACT_X = contact_x()


def sponge_center(center):
    # 海绵按 2D 的姿态搭在后碗沿上。碗移动时，湿海绵随整个碗一起移动。
    return tuple(u + v for u, v in zip(center, SPONGE_OFFSET))


@lru_cache(maxsize=22)
def sponge_art(center):
    return med.sponge_and_liquid(ancient.LAST, center=sponge_center(center), pressure=REFERENCE_PRESSURE)


def splash_point(center):
    return center[0] + 1.7, center[1] - 0.14


def falling(frame, start=DRIP):
    if frame < start:
        return None
    x, y = splash_point(center_at(REST_X))
    launch = sponge_center(center_at(REST_X))[1] + 1.38
    time = frame - start
    return x, min(y, launch + 0.103 * time**2)


DROPLET_END = next(
    frame for frame in range(DRIP + 1, DRIP + 16) if falling(frame)[1] == splash_point(center_at(REST_X))[1]
)


def mark_wave(image, center, frame, start, duration, gain=1.0):
    age = frame - start
    if not 0 <= age < duration:
        return
    phase = (age + 1) / duration
    x, y = center
    rx = 0.62 + 4.6 * phase
    ry = 0.18 + 0.95 * phase
    fill = (248, 230, 194, round(190 * (1 - phase) ** 0.8 * gain))
    ImageDraw.Draw(image).arc(med.xy(x - rx, y - ry, x + rx, y + ry), 8, 169, fill=fill, width=2)


def props(frame, world, wash, *, on_rim=True, extra_wave=None):
    if frame < SLIDE_IN:
        return world
    center = bowl_center(frame)
    x, y = center
    # 碗底的接触投影随碗一起滑。碗沿外的光只留在桌板上。
    cast = Image.new("RGBA", slip.SIZE)
    med.ellipse(ImageDraw.Draw(cast), (x - 7.6, y + 3.75, x + 7.9, y + 5.8), (33, 29, 36, 117))
    world.paste(cast, (0, 0), cast.getchannel("A"))
    bowl = bowl_art(center)
    world.paste(bowl, (0, 0), bowl.getchannel("A"))
    liquid = Image.new("L", slip.SIZE)
    med.ellipse(
        ImageDraw.Draw(liquid), (x + 0.1 - 6.43, y - 0.18 - 1.38, x + 0.1 + 6.43, y - 0.18 + 1.38), 255
    )
    reflections = Image.new("RGBA", slip.SIZE)
    draw = ImageDraw.Draw(reflections)
    med.line(
        draw, ((x - 4.5, y - 0.58), (x - 2.6, y - 0.84), (x - 0.7, y - 0.60)), (197, 215, 231, 132), 0.47
    )
    bounce = t.eased(frame, RIPPLE_SECOND + 5, RIPPLE_SECOND + 17)
    med.line(
        draw,
        ((x - 3.1, y + 0.4), (x - 1.45, y + 0.64), (x + 0.94, y + 0.55)),
        (255, 208, 149, round((34 + 65 * bounce) * wash)),
        0.46,
    )
    spot = splash_point(center)
    mark_wave(reflections, (x + 0.14, y - 0.11), frame, TOUCH + 1, 11, 0.68)
    mark_wave(reflections, (x + 0.14, y - 0.11), frame, BOWL_STOP, 13, 0.74)
    mark_wave(reflections, spot, frame, DROPLET_END, 16, 0.86)
    mark_wave(reflections, (x + 0.18, y - 0.07), frame, RIPPLE_FIRST, 17)
    mark_wave(reflections, (x + 0.18, y - 0.07), frame, RIPPLE_SECOND, 17)
    if extra_wave is not None:
        age, at = extra_wave
        mark_wave(reflections, at, age, 0, 17)
    world.paste(reflections, (0, 0), ImageChops.multiply(liquid, reflections.getchannel("A")))
    if on_rim:
        # 保持 2D 的落点：湿海绵搭在后侧陶沿，接触暗线随碗走。
        sx, sy = sponge_center(center)
        rim = sy + ancient.BASE_THICKNESS * (1 - 0.11 * REFERENCE_PRESSURE)
        med.ellipse(ImageDraw.Draw(world), (sx - 2.8, rim - 0.15, sx + 2.1, rim + 0.48), "#aa8864")
    if DRIP - 4 <= frame < DROPLET_END:
        drop_frame = max(DRIP, frame)
        bx, by = falling(drop_frame)
        width = 0.29 + 0.12 * t.eased(frame, DRIP - 4, DRIP)
        d = ImageDraw.Draw(world)
        # 滴落到液面就隐入碗里。泡沫与水纹留在碗沿以内。
        med.poly(
            d,
            (
                (bx, by - 0.67),
                (bx + width, by),
                (bx + 0.18, by + 0.37),
                (bx - 0.21, by + 0.36),
                (bx - width, by + 0.02),
            ),
            "#fbeccf",
        )
    if on_rim:
        sponge = sponge_art(center)
        world.paste(sponge, (0, 0), sponge.getchannel("A"))
    return world


def check_collision():
    touching = 0
    _, support, _ = desk.room()
    pen = previous.action.pen_layer(previous.action.PARK).getchannel("A")
    card = previous.action.paper_layer(previous.action.FLAT).getchannel("A")
    for f in range(SLIDE_IN, BOWL_STOP + 1):
        center = bowl_center(f)
        profile = bowl_art(center).getchannel("A")
        phone = phone_outline(phone_offset(f))
        if overlap(profile, phone):
            raise ValueError(f"陶碗与手机穿插 {f}")
        neighbors = profile.filter(ImageFilter.MaxFilter(3))
        sponge = sponge_art(center).getchannel("A")
        if overlap(sponge, phone) or not overlap(sponge, neighbors):
            raise ValueError(f"湿海绵的落点或手机遮挡出错 {f}")
        beside = overlap(neighbors, phone)
        if f < TOUCH and (beside or phone_offset(f) != (0.0, 0.0)):
            raise ValueError(f"触碰前的碗或手机位置出错 {f}")
        if f == TOUCH:
            touching = beside
        x, y = center
        for px, py in (desk.pt(x - 2.7, y + 4.6), desk.pt(x + 2.2, y + 4.6)):
            if not support[py, px]:
                raise ValueError(f"碗底脱离桌面 {f}")
        if any(overlap(profile, static) for static in (pen, card)):
            raise ValueError(f"陶碗挤进笔或清单 {f}")
    if not touching or phone_offset(TOUCH) != (0.0, 0.0) or phone_offset(TOUCH + 1) == (0.0, 0.0):
        raise ValueError("手机没有在受碰的下一帧启动")
    return {"接触帧": TOUCH, "手机首动": TOUCH + 1, "碗沿触点横坐标": CONTACT_X, "液滴入碗帧": DROPLET_END}
