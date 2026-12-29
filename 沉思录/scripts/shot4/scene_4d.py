"""4D。接住已经递来的手，借力站稳，在黄昏街上收住。"""

from functools import lru_cache
import math

import numpy as np
from PIL import Image, ImageDraw

import scene_4c_v02 as previous
from street import SIZE as STREET_SIZE, read_street


START, END, FPS = previous.END, 161.40, previous.FPS
DURATION = round(END - START, 2)
FRAMES = math.ceil(DURATION * FPS)
GROUND = previous.GROUND
t, street, actor = previous.t, previous.street, previous.actor


def at(seconds):
    return math.ceil(round((seconds - START) * FPS, 8))


REACH, GRIP, KNEE, STAND, RELEASE, HANDS_DOWN = map(
    at, (153.76, 154.16, 154.32, 154.68, 156.16, 156.80)
)
PULL, WIDE = map(at, (157.68, 160.00))
SUPPORT_LIFT = STAND - 3
SEAT_X, STAND_X = street.SEAT_X, previous.STAND_X
START_VIEW = previous.camera(previous.FRAMES - 1)
CONTACT_VIEW = (67, 61, 227, 151)
WIDE_VIEW = (0, 0, 320, 180)

# 用朝左原帧画接手的手臂，整帧镜像后让掌缘挨住右侧原递手姿势。
GRIP_PALM = (2, 22)
POSES = (actor.SIT_L, actor.KNEE_L, actor.STAND_L)


def receiver_state(frame):
    body = 0 if frame < KNEE else (1 if frame < STAND else 2)
    if frame < REACH or frame >= HANDS_DOWN:
        return body, 0, None
    if frame < GRIP:
        plan = t.path(frame, ((REACH, (0, 20, 25)), (GRIP, (5, *GRIP_PALM))))
    elif frame < RELEASE:
        plan = t.path(frame, ((GRIP, (5, *GRIP_PALM)), (KNEE, (6, *GRIP_PALM)), (STAND, (4, *GRIP_PALM))))
    else:
        plan = t.path(frame, ((RELEASE, (4, 2, 21)), (HANDS_DOWN, (0, 20, 23))))
    lean, palm_x, palm_y = map(round, plan)
    if SUPPORT_LIFT <= frame < RELEASE:
        palm_y -= 1
    return body, lean, (palm_x, palm_y)


@lru_cache(maxsize=48)
def receiver_sprite(body, lean, palm):
    rows = POSES[body].rows
    if palm is not None:
        sink = 2 - body
        shoulder_y = actor.SHOULDER_L[1] + sink
        # 保留腿和脚，肩以上随借力动作朝对方前移。
        clean = actor.edit(rows, {(x, y + sink): "b" for x, y in actor.NEAR_ARM_L})
        shifted = []
        for y, row in enumerate(clean):
            delta = round(lean * max(0, min(1, (25 - y) / (25 - shoulder_y))))
            shifted.append(row[delta:] + "." * delta)
        shoulder = actor.SHOULDER_L[0] - lean, shoulder_y
        if actor.arm_length(shoulder, palm) > actor.ARM_REACH:
            raise ValueError("接手动作的手位超出短手范围")
        drawn = actor.paint_arm(tuple(shifted), shoulder, palm)
        rows = drawn[:26] + rows[26:]
    _, palette = street.assets()
    sprite = Image.new("RGBA", street.SPRITE_SIZE)
    sprite.putdata([palette.get(cell, (0, 0, 0, 0)) for row in rows for cell in row[::-1]])
    return sprite


@lru_cache(maxsize=1)
def lifted_offer():
    original = previous.offer_sprites()[1]
    raised = original.copy()
    raised.paste(original.crop((0, 1, 36, 24)), (0, 0))
    return raised


def helper_sprite(frame):
    if frame < RELEASE + 2:
        return lifted_offer() if frame >= SUPPORT_LIFT else previous.offer_sprites()[1]
    if frame < HANDS_DOWN - 3:
        return previous.offer_sprites()[0]
    return previous.original.visitor_sprite("stand")


@lru_cache(maxsize=1)
def evening_grade():
    width, height = STREET_SIZE
    y, x = np.mgrid[:height, :width]
    pavement = np.exp(-((x - 192) / 114) ** 2 - ((y - 127) / 27) ** 2)
    distance = np.clip((115 - y) / 67, 0, 1)
    return np.stack((7 * pavement - 2 * distance, 3 * pavement, 6 * distance - 2 * pavement), axis=-1)


def background(frame):
    original, _, _ = read_street()
    amount = t.eased(frame, PULL, WIDE)
    if not amount:
        return original.copy()
    rgb = np.asarray(original, dtype=np.int16)
    graded = np.clip(rgb + np.rint(evening_grade() * amount), 0, 255).astype(np.uint8)
    return Image.fromarray(graded)


def camera(frame):
    return t.path(frame, ((0, START_VIEW), (at(154.36), CONTACT_VIEW), (PULL, CONTACT_VIEW), (WIDE, WIDE_VIEW)))


def stage(frame):
    if frame < REACH:
        return previous.stage(previous.FRAMES - 1)
    image = background(frame)
    street.draw_tile(image, street.FRAMES - 1)
    shadow = ImageDraw.Draw(image, "RGBA")
    for x, left in ((SEAT_X, 8), (STAND_X, 12)):
        shadow.ellipse((x + left, GROUND - 1, x + 27, GROUND + 2), fill=(40, 31, 42, 102))
    state = receiver_state(frame)
    seated = receiver_sprite(*state)
    helper = helper_sprite(frame)
    image.paste(seated, (SEAT_X, GROUND - 27), seated)
    image.paste(helper, (STAND_X, GROUND - 27), helper)
    if GRIP <= frame < RELEASE:
        # 两只原手掌的接缝共用一格边缘，握住后接触点贯穿起身。
        hand = street.assets()[1]["y"]
        ImageDraw.Draw(image).point((STAND_X + 8, GROUND - 27 + state[2][1]), fill=hand[:3])
    return image.resize(street.original.slip.SIZE, Image.Resampling.NEAREST)
