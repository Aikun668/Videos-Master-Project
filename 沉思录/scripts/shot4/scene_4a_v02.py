"""4A v02。走过街道，踩滑松砖，摔坐，再把绷紧的心放下来。"""

from functools import lru_cache
import json
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw

import scene_4a as original
import street


START, END, FPS = original.START, original.END, original.FPS
DURATION, FRAMES = original.DURATION, original.FRAMES
at = original.at
GROUND = street.GROUND
SPRITE_SIZE = (36, 32)
LIBRARY = Path(__file__).resolve().parents[3] / "素材库" / "IP"

WALK_START = original.STREET
STEP_ON, SLIP, FOOT_OFF, BRACE, LAND, SIT_DOWN = map(
    at, (119.12, 119.28, 119.56, 119.68, 119.92, 120.16)
)
TILE_STOP = at(120.04)
POP = at(120.32)
TANGLES = (POP, at(120.96), original.UP[-1])
STRIDE = 6
WALK_X, STEP_X, SEAT_X = 100, 124, 129
TILE_X = STEP_X + 19
WALK_VIEW = (44, 50, 236, 158)
FOOTSTEPS = tuple(range(STEP_ON - 7 * STRIDE, STEP_ON, 2 * STRIDE))


@lru_cache(maxsize=1)
def assets():
    general = json.loads((LIBRARY / "通用动作" / "视角与动作.json").read_text(encoding="utf-8-sig"))
    project = LIBRARY / "kun" / "分镜专用" / "沉思录" / "分镜01" / "分镜姿态.js"
    sheet = json.loads(project.read_text(encoding="utf-8-sig").partition("=")[2].strip().rstrip(";"))
    right = next(item for item in general["items"] if item["id"] == "walk-right")
    # 两套帧相差 4 格画布留白。收齐原点后，走路、屈膝和坐姿共用同一条地面线。
    poses = {
        f"walk_{index}": tuple(row[4:] + "...." for row in frame["rows"])
        for index, frame in enumerate(right["frames"])
    }
    required = {
        "scene-knee_l": "brace",
        "scene-lean_l": "land",
        "scene-sit_down_l": "look_down",
        "scene-sit_l": "seat",
    }
    poses.update(
        {
            required[item["id"]]: tuple(row[::-1] for row in item["rows"])
            for item in sheet["items"]
            if item["id"] in required
        }
    )
    palette = {cell: (*ImageColor.getrgb(value), 255) for cell, value in general["palette"].items()}
    return poses, palette


@lru_cache(maxsize=24)
def sprite(name, tilt=0):
    poses, palette = assets()
    picture = Image.new("RGBA", SPRITE_SIZE)
    for y, row in enumerate(poses[name]):
        # 失衡时只让上身往后倾。靠近鞋底的位置保持原帧，不让脚在砖上穿滑。
        shift = round(tilt * max(0, min(1, (25 - y) / 15)))
        for x, cell in enumerate(row):
            if cell != ".":
                picture.putpixel((x + shift, y), palette[cell])
    return picture


@lru_cache(maxsize=12)
def falling_sprite(name, angle):
    # 鞋离开砖面后只转原帧，给头发和篮球预留边界。
    picture = Image.new("RGBA", (48, 44))
    picture.paste(sprite(name), (6, 6))
    return picture.rotate(angle, Image.Resampling.NEAREST, center=(26, 32))


def tile_offset(frame):
    if frame < FOOT_OFF:
        return round(5 * original.t.eased(frame, SLIP, FOOT_OFF))
    free = original.t.progress(frame, FOOT_OFF, TILE_STOP)
    return 5 + round(8 * (1 - (1 - free) ** 2))


def hero(frame):
    if frame < STEP_ON:
        stride = (frame - STEP_ON) // STRIDE % 4
        progress = original.t.progress(frame, WALK_START, STEP_ON)
        return f"walk_{stride}", round(WALK_X + (STEP_X - WALK_X) * progress), GROUND, 0
    if frame < BRACE:
        offset = min(5, tile_offset(frame))
        lean = -round(4 * original.t.eased(frame, SLIP, FOOT_OFF)) if frame < FOOT_OFF else 0
        foot = GROUND - (1 if frame < FOOT_OFF else 2)
        return "walk_0", STEP_X + offset, foot, lean
    if frame < LAND:
        return "brace", SEAT_X, GROUND - int(frame < LAND - 2), 0
    if frame < SIT_DOWN:
        lean = -round(3 * (1 - original.t.eased(frame, LAND, SIT_DOWN - 1)))
        return "land", SEAT_X, GROUND, lean
    if original.SHADOW_HOLD + 1 <= frame < original.SHADOW_HOLD + 6:
        return "land", SEAT_X, GROUND, 0
    if frame < original.LIGHT_TOUCH:
        return "look_down", SEAT_X, GROUND, 0
    return "seat", SEAT_X, GROUND, 0


def camera(frame):
    return original.t.path(
        frame,
        ((0, WALK_VIEW), (at(121.36), WALK_VIEW), (at(122.72), original.NEAR_VIEW)),
    )


def bubble(frame):
    if frame < POP or frame >= original.CLOSED:
        return None
    scale = (0.42, 0.72, 1.0)[min(2, (frame - POP) // 3)]
    if frame >= original.CLOSE:
        scale = (1.0, 0.72, 0.42)[min(2, (frame - original.CLOSE) // 3)]
    lines = sum(frame >= mark for mark in TANGLES) - sum(frame >= mark for mark in original.DOWN)
    return original.thought(scale, lines, frame >= original.DOWN[-1])


def draw_tile(image, frame):
    draw = ImageDraw.Draw(image)
    x, y = TILE_X + tile_offset(frame), GROUND - 1
    if frame >= STEP_ON:
        draw.line((TILE_X + 1, y + 3, x + 4, y + 3), fill="#63515a")
    draw.polygon(((x, y + 2), (x + 11, y + 2), (x + 10, y + 4), (x - 1, y + 4)), fill="#55444c")
    draw.polygon(((x, y), (x + 10, y), (x + 11, y + 2), (x - 1, y + 2)), fill="#a08a88")
    draw.line((x + 1, y, x + 9, y), fill="#b39991")


def draw_person(image, frame):
    name, x, ground, tilt = hero(frame)
    shadow = ImageDraw.Draw(image, "RGBA")
    shadow.ellipse((x + 8, GROUND - 1, x + 27, GROUND + 2), fill=(40, 31, 42, 102))
    if FOOT_OFF <= frame < LAND:
        (angle,) = original.t.path(frame, ((FOOT_OFF, (11,)), (BRACE, (19,)), (LAND - 1, (14,))))
        body = falling_sprite(name, round(angle))
        image.paste(body, (x - 6, ground - body.getbbox()[3]), body)
    else:
        body = sprite(name, tilt)
        image.paste(body, (x, ground - 27), body)


def stage(frame):
    background, _, _ = street.read_street()
    image = background.copy()
    original.shade_wall(image, frame)
    draw_tile(image, frame)
    draw_person(image, frame)
    image = original.light_on_hero(image, frame)
    thought = bubble(frame)
    if thought is not None:
        image.paste(thought, (SEAT_X + 22, 108 - thought.height), thought)
    return image.resize(original.slip.SIZE, Image.Resampling.NEAREST)
