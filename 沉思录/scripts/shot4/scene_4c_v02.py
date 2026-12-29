"""4C v02。坐着的人循声抬眼，来人走近、落脚、俯身、递手。"""

from bisect import bisect_right
from functools import lru_cache
from itertools import accumulate
import json

from PIL import Image, ImageDraw

import scene_4c as original
from street import read_street


START, END, FPS = original.START, original.END, original.FPS
DURATION, FRAMES, GROUND = original.DURATION, original.FRAMES, original.GROUND
at, t = original.at, original.t
street = original.street
actor = original.previous.actor
NEAR, TWO_SHOT = original.NEAR, original.TWO_SHOT

LOWER_HEAD = at(145.76)
WALK_IN = at(147.80)
NOTICE = WALK_IN + 2
OPEN_VIEW = at(147.84)

# 世界坐标是脚掌中心。最后两步落成原递手素材的双脚站位。
ENTRY_FEET = (257, 265)
CONTACTS = (249, 241, 233, 225, 217, 209, 201, 193, 185, 177, 170)
LENGTHS = (12,) * 9 + (11, 11)
STEP_BOUNDS = tuple(accumulate(LENGTHS, initial=WALK_IN))
LANDINGS = STEP_BOUNDS[1:]
PLANT = LANDINGS[-1]
BEND, OFFER = PLANT + 1, PLANT + 8
STAND_X = 154
HIP_X = 19.5


def footprints():
    feet = list(ENTRY_FEET)
    steps = []
    for index, target in enumerate(CONTACTS):
        moving = 1 - index % 2
        steps.append((feet[1 - moving], feet[moving], target))
        feet[moving] = target
    return tuple(steps)


STEPS = footprints()


def gait(frame):
    step = bisect_right(LANDINGS, frame)
    progress = t.progress(frame, STEP_BOUNDS[step], STEP_BOUNDS[step + 1])
    support, start, target = STEPS[step]
    # 支撑脚留在原地，只有迈出的脚跨过去。重心走独立的连续轨迹。
    moving = round(start + (target - start) * t.eased(frame, STEP_BOUNDS[step], STEP_BOUNDS[step + 1]))
    lift = int(0.15 < progress < 0.86)
    body_progress = progress
    if step == len(STEPS) - 1:
        body_progress = progress + progress**2 - progress**3
    body_x = round((support + start + (target - start) * body_progress) / 2 - HIP_X)
    upper = 2 * (step % 2) + int(progress >= 0.48)
    return body_x, support, moving, lift, upper


@lru_cache(maxsize=2)
def offer_sprites():
    library = json.loads((street.LIBRARY / "通用" / "视角与动作.json").read_text(encoding="utf-8-sig"))
    offer = next(item for item in library["items"] if item["id"] == "offer")
    _, palette = street.assets()
    result = []
    for source in offer["frames"][1:]:
        body = Image.new("RGBA", street.SPRITE_SIZE)
        body.putdata([palette.get(cell, (0, 0, 0, 0)) for row in actor.norm(source["rows"]) for cell in row])
        result.append(body)
    return tuple(result)


@lru_cache(maxsize=1)
def shoes():
    stand = original.visitor_sprite("stand")
    return stand.crop((14, 25, 19, 27)), stand.crop((21, 25, 26, 27))


@lru_cache(maxsize=4)
def torso(state):
    return original.visitor_sprite(state).crop((0, 0, 36, 25))


def draw_visitor(image, frame):
    if frame < WALK_IN:
        return
    if frame < PLANT:
        x, support, swing, lift, upper = gait(frame)
    else:
        x = STAND_X
    ImageDraw.Draw(image, "RGBA").ellipse(
        (x + 12, GROUND - 1, x + 27, GROUND + 2), fill=(40, 31, 42, 102)
    )
    if frame < PLANT:
        foot_left, foot_right = sorted(((support, 0), (swing, lift)))
        for (center, rise), shoe in zip((foot_left, foot_right), shoes(), strict=True):
            image.paste(shoe, (center - 2, GROUND - 2 - rise), shoe)
        body = torso(upper)
    elif frame < BEND:
        body = original.visitor_sprite("stand")
    else:
        body = offer_sprites()[int(frame >= OFFER)]
    image.paste(body, (x, GROUND - 27), body)


def camera(frame):
    return t.path(frame, ((0, NEAR), (OPEN_VIEW, NEAR), (OPEN_VIEW + 11, TWO_SHOT)))


def stage(frame):
    background, _, _ = read_street()
    image = background.copy()
    street.draw_tile(image, street.FRAMES - 1)
    street.draw_person(image, street.SIT_DOWN if LOWER_HEAD <= frame < NOTICE else street.FRAMES - 1)
    draw_visitor(image, frame)
    return image.resize(street.original.slip.SIZE, Image.Resampling.NEAREST)
