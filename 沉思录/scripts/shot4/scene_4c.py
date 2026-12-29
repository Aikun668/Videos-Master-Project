"""4C。大白准备起来又坐回，一样的大白从街的右边走来。"""

from functools import lru_cache
from itertools import accumulate
import math

from PIL import Image, ImageDraw

import scene_4a_v02 as street
import scene_4b_v03 as previous
from street import read_street


START, END, FPS = previous.END, 153.68, previous.FPS
DURATION = round(END - START, 2)
FRAMES = math.ceil(DURATION * FPS)
GROUND = street.GROUND
t = street.original.t


def at(seconds):
    return math.ceil(round((seconds - START) * FPS, 8))


LEAN_IN, LEAN_FULL, SIT_BACK, LEAN_DONE, LOWER_HEAD = map(
    at, (143.68, 143.88, 144.24, 144.48, 145.76)
)
WALK_IN, NOTICE, LOOK_TOWARD_SEAT = map(at, (148.32, 149.68, 152.60))
NEAR = previous.camera(previous.FRAMES - 1)
TWO_SHOT = (44, 52, 252, 169)
ENTRY_X, STAND_X = 244, 154
# 最后两步缩短。走路帧的一只支撑脚在帧切换前后落在同一处。
STRIDES = (10, 9, 9, 9, 9, 9, 9, 8, 8, 6, 5)
DISTANCE = tuple(accumulate((0,) + STRIDES))
STEP_FRAMES, PLANT_FRAME = 11, 5
LANDINGS = tuple(WALK_IN + step * STEP_FRAMES + PLANT_FRAME for step in range(len(STRIDES)))
STOP = WALK_IN + len(STRIDES) * STEP_FRAMES


def lean(frame):
    return round(3 * t.eased(frame, LEAN_IN, LEAN_FULL) * (1 - t.eased(frame, SIT_BACK, LEAN_DONE)))


def visitor(frame):
    if frame < WALK_IN:
        return None, ENTRY_X
    if frame >= STOP:
        return ("notice" if frame >= LOOK_TOWARD_SEAT else "stand"), STAND_X
    step, phase = divmod(frame - WALK_IN, STEP_FRAMES)
    origin = ENTRY_X - DISTANCE[step]
    end = ENTRY_X - DISTANCE[step + 1]
    gait = 2 * (step % 2)
    if phase >= PLANT_FRAME:
        return gait + 1, end
    x = origin + (end + 3 - origin) * t.progress(phase, 0, PLANT_FRAME - 1)
    return gait, round(x)


@lru_cache(maxsize=6)
def visitor_sprite(state):
    if state == "stand":
        pose = previous.actor.STAND_L
    elif state == "notice":
        pose = previous.actor.SLUMP_L
    else:
        pose = previous.walk()[state]
    _, palette = street.assets()
    body = Image.new("RGBA", street.SPRITE_SIZE)
    body.putdata([palette.get(cell, (0, 0, 0, 0)) for row in pose.rows for cell in row])
    return body


def camera(frame):
    return t.path(frame, ((0, NEAR), (WALK_IN, NEAR), (WALK_IN + 13, TWO_SHOT)))


def stage(frame):
    background, _, _ = read_street()
    image = background.copy()
    street.draw_tile(image, street.FRAMES - 1)
    tilt = lean(frame)
    if tilt:
        draw = ImageDraw.Draw(image, "RGBA")
        x = street.SEAT_X
        draw.ellipse((x + 8, GROUND - 1, x + 27, GROUND + 2), fill=(40, 31, 42, 102))
        body = street.sprite("seat", tilt)
        image.paste(body, (x, GROUND - 27), body)
    else:
        street.draw_person(image, street.SIT_DOWN if LOWER_HEAD <= frame < NOTICE else street.FRAMES - 1)
    state, x = visitor(frame)
    if state is not None:
        ImageDraw.Draw(image, "RGBA").ellipse(
            (x + 12, GROUND - 1, x + 27, GROUND + 2), fill=(40, 31, 42, 102)
        )
        body = visitor_sprite(state)
        image.paste(body, (x, GROUND - 27), body)
    return image.resize(street.original.slip.SIZE, Image.Resampling.NEAREST)
