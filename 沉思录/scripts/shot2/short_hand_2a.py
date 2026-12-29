"""2A v03 的手部图层。书、原笔迹和纸角都由 v02 绘制。"""

from __future__ import annotations

from functools import lru_cache

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import preview_2a as art
import sprites as ip  # preview_2a 已加载镜头 1 的模块目录
import timeline_2a as timing
import writing_2a as writing


EMPTY = ("." * ip.W,) * ip.H
SCALE = 2  # 一个镜头 1 人物像素占两个 2A 场景像素
HOLD_REACH = ip.arm_length(ip.SHOULDER_L, ip.HOLD_L.palm)
FIRST_STROKE = timing.STROKES[0][0]
FIRST_ANGLE = 16

# 入笔、收笔之间只轻微转腕；掌心随笔迹一起移动。行间抬笔仍踩原来的音效。
PEN_ANGLES = (
    (0, (14,)),
    (38, (-7,)),
    (65, (-7,)),
    (100, (19,)),
    (125, (19,)),
    (FIRST_STROKE, (FIRST_ANGLE,)),
    (162, (24,)),
    (167, (18,)),
    (178, (24,)),
    (183, (16,)),
    (193, (23,)),
    (198, (14,)),
    (204, (21,)),
    (220, (16,)),
)


def pen(frame, pose):
    (angle,) = timing.path(frame, PEN_ANGLES)
    if frame < FIRST_STROKE:
        first_tip = writing.row_geometry(0, 0)[2]
        first_grip = writing.radial(first_tip, writing.NIB_LENGTH, FIRST_ANGLE + 180)
        grip = timing.path(
            frame,
            (
                (0, (154.5, 101.0)),
                (38, (162.3, 98.2)),
                (65, (162.3, 98.2)),
                (98, (153.2, 102.5)),
                (124, (153.2, 102.5)),
                (142, (first_grip[0] - 1.1, first_grip[1] - 2.4)),
                (FIRST_STROKE, first_grip),
            ),
        )
        tip = writing.radial(grip, writing.NIB_LENGTH, angle)
    else:
        release = timing.eased(frame, 206, 218)
        tip = pose.tip[0] - 1.1 * release, pose.tip[1] - 3.4 * release
        grip = writing.radial(tip, writing.NIB_LENGTH, angle + 180)
    plume = writing.radial(grip, 12.8, angle + 174)
    return grip, tip, plume


def supporting_hand(frame, pose):
    ox, oy = pose.origin
    rest = (ox + 35, oy + 44)
    press = timing.eased(frame, 77, 103) * (1 - timing.eased(frame, 128, 146))
    return timing.mix(rest, pose.thumb, press)


@lru_cache(maxsize=256)
def native_sleeve(view, shoulder, palm):
    """朝右的坐姿使用镜头 1 原笔法的镜像。袖子只有肩到掌的一段。"""
    sx, sy = shoulder
    left_shoulder = ip.W - 1 - sx, sy
    left_palm = ip.W - 2 - palm[0], palm[1]
    if ip.arm_length(left_shoulder, left_palm) > HOLD_REACH:
        raise ValueError(f"执笔或压纸手位超出镜头 1 的托物范围 {shoulder} → {palm}")
    silhouette = ip.paint_arm(EMPTY, left_shoulder, left_palm)
    # 沿用原规则：外描边只出现在衣服轮廓外，袖根的深灰与躯干连在一起。
    poses, _ = art.original_sprites()
    body = ip.mirror_rows(ip.norm(poses[view]))
    painted = ip.paint_arm(body, left_shoulder, left_palm)
    layer = Image.new("RGBA", (ip.W, ip.H))
    complete = layer.copy()
    d, outer = ImageDraw.Draw(layer), ImageDraw.Draw(complete)
    for y, row in enumerate(silhouette):
        for x, value in enumerate(row):
            if value == ".":
                continue
            pt = ip.W - 1 - x, y
            outer.point(pt, fill=ip.PALETTE[value])
            if value != "#" or painted[y][x] == "#":
                d.point(pt, fill=ip.PALETTE[value])
    size = ip.W * SCALE, ip.H * SCALE
    return tuple(im.resize(size, Image.Resampling.NEAREST) for im in (layer, complete))


def sleeve(pose, target, *, near, page=None):
    ox, oy = writing.px(pose.origin)
    sx = (18 if pose.view == 1 else 20) if near else 22
    shoulder = (sx, 20)
    # 对齐 2×2 原生手掌的中心。笔轴在这四格之内，原像素的宽度始终相同。
    palm = round((target[0] - ox) / SCALE - 1), round((target[1] - oy) / SCALE - 1)
    grip = ox + SCALE * (palm[0] + 1), oy + SCALE * (palm[1] + 1)
    trimmed, complete = native_sleeve(pose.view, shoulder, palm)
    if page is not None:
        # 袖根落在衣服里，保持合色；走到浅色纸面的袖口和掌缘按原画补全描边。
        trimmed = Image.composite(
            complete, trimmed, page.crop((ox, oy, ox + trimmed.width, oy + trimmed.height))
        )
    return trimmed, (ox, oy), grip


@lru_cache(maxsize=48)
def paper_mask(curl):
    page = Image.new("RGBA", (320, 180))
    d = ImageDraw.Draw(page)
    writing.draw_book(d)
    if curl > 0.03:
        writing.draw_corner(d, curl)
    surface = page.getchannel("A")
    # 指腹压纸时，手指可以搭过纸边一个人物像素。其余远侧袖根仍由身体遮挡。
    return surface, surface.filter(ImageFilter.MaxFilter(5))


def on_top_of_book(pose, far, origin, page):
    # 扶纸手从身体远侧伸出来。胸口遮住袖根，拇指落到纸面时才露出来。
    body = Image.new("RGBA", (320, 180))
    art.actor_body(
        body,
        writing.px(pose.origin),
        pose.view,
        writing.px(pose.head_shift),
        round(pose.head_angle),
        pose.blink,
        rest_hand=False,
    )
    visible = ImageChops.lighter(ImageChops.invert(body.getchannel("A")), page)
    x, y = origin
    return ImageChops.multiply(far.getchannel("A"), visible.crop((x, y, x + far.width, y + far.height)))


def draw(picture, frame, pose):
    page, thumb_surface = paper_mask(pose.curl)
    far, origin, _ = sleeve(pose, supporting_hand(frame, pose), near=False, page=thumb_surface)
    picture.paste(far, origin, on_top_of_book(pose, far, origin, thumb_surface))
    target, tip, plume = pen(frame, pose)
    near, origin, grip = sleeve(pose, target, near=True, page=page)
    picture.paste(near, origin, near)
    d = ImageDraw.Draw(picture)
    art.quill(d, writing.px(tip), writing.px(target), writing.px(plume))
    gx, gy = grip
    d.rectangle((gx - 2, gy - 2, gx + 1, gy + 1), fill=ip.PALETTE["y"])
