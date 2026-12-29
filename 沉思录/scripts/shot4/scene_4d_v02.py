"""4D v02 先扶起，再切到大白右后方看夕阳大道。"""

from functools import lru_cache, partial
from itertools import groupby
import json
import math

from PIL import Image, ImageDraw, ImageFilter

import scene_4c_v02 as previous
import sunset_street as avenue
from street import read_street


START, END, FPS = previous.END, 161.40, previous.FPS
DURATION = round(END - START, 2)
FRAMES = math.ceil(DURATION * FPS)
GRIP, PULL, UPRIGHT, RELEASE, ARMS_DOWN, TURN, CUT = 7, 10, 15, 18, 22, 23, 28
GROUND = previous.GROUND
SEAT_X, HELPER_X = previous.street.SEAT_X, previous.STAND_X
STAND_X = SEAT_X + 6
SIDE_VIEW = previous.camera(previous.FRAMES - 1)
REAR_VIEW = (0, 0, *avenue.SIZE)
STAGE_SIZE = previous.street.original.slip.SIZE
STAGE_SCALE = STAGE_SIZE[0] / avenue.SIZE[0]
STEP_FRAMES, STRIDE, START_DEPTH = 19, 1.18, 19.7
ACTOR_HEIGHT = 5.25
actor = previous.actor


@lru_cache(maxsize=36)
def sprite(rows):
    _, palette = previous.street.assets()
    picture = Image.new("RGBA", previous.street.SPRITE_SIZE)
    picture.putdata([palette.get(cell, (0, 0, 0, 0)) for row in rows for cell in row])
    return picture


def joined_hand_y(frame):
    if frame < PULL:
        return 22
    if frame < UPRIGHT:
        return 21
    return 20


def receiver(frame):
    if frame == 0:
        return previous.street.sprite("seat"), SEAT_X
    if frame < GRIP:
        motion = previous.t.path(frame, ((1, (SEAT_X, 18, 23)),
                                         (4, (SEAT_X + 2, 13, 22)),
                                         (GRIP, (STAND_X, 8, 22))))
        x, palm_x, palm_y = map(round, motion)
        pose = actor.arm_r(actor.SIT_L, (palm_x, palm_y), "reach", sink=2)
    elif frame < RELEASE:
        x = STAND_X
        base = actor.KNEE_L if frame < UPRIGHT else actor.STAND_L
        sink = int(frame < UPRIGHT)
        pose = actor.arm_r(base, (8, joined_hand_y(frame)), "rise", sink=sink)
    elif frame < ARMS_DOWN:
        x = STAND_X
        point = previous.t.path(frame, ((RELEASE, (10, 21)), (ARMS_DOWN, (20, 23))))
        pose = actor.arm_r(actor.STAND_L, tuple(map(round, point)), "release")
    elif frame < TURN:
        return sprite(actor.mirror_rows(actor.STAND_L.rows)), STAND_X
    else:
        # 转向时仍沿用站姿两只鞋的支点；迈出的第一步交给背面镜头。
        x = STAND_X - 4 + int(frame >= CUT - 2)
        pose = actor.BACK_DIAG_R
    return sprite(pose.rows), x


def helper(frame):
    if frame < PULL:
        return previous.offer_sprites()[1]
    if frame < RELEASE:
        pose = actor.arm_l(actor.STAND_L, (9, joined_hand_y(frame)), "lift")
        return sprite(pose.rows)
    if frame < ARMS_DOWN:
        point = previous.t.path(frame, ((RELEASE, (11, 21)), (ARMS_DOWN, (20, 23))))
        pose = actor.arm_l(actor.STAND_L, tuple(map(round, point)), "let_go")
        return sprite(pose.rows)
    return previous.original.visitor_sprite("stand")


def side_stage(frame, *, seated_pose=None):
    if frame == 0 and seated_pose is None:
        return previous.stage(previous.FRAMES - 1)
    original, _, _ = read_street()
    image = original.copy()
    previous.street.draw_tile(image, previous.street.FRAMES - 1)
    if seated_pose is None:
        hero, x = receiver(frame)
    else:
        hero, x = previous.street.sprite(seated_pose), SEAT_X
    draw = ImageDraw.Draw(image, "RGBA")
    for left, right in ((x + 8, x + 26), (HELPER_X + 12, HELPER_X + 27)):
        draw.ellipse((left, GROUND - 1, right, GROUND + 2), fill=(40, 31, 42, 102))

    top = GROUND - 27
    guide = helper(frame)
    image.paste(hero, (x, top), hero)
    image.paste(guide, (HELPER_X, top), guide)
    if GRIP <= frame < RELEASE:
        # 交握时保留贴到一起的原掌缘，盖住两张图拼接处的袖口描边。
        y = joined_hand_y(frame)
        palm = hero.crop((26, y, 28, y + 2))
        image.paste(palm, (x + 26, top + y), palm)
    return image.resize(STAGE_SIZE, Image.Resampling.NEAREST)


@lru_cache(maxsize=1)
def rear_walk():
    file = previous.street.LIBRARY / "通用" / "视角与动作.json"
    catalog = json.loads(file.read_text(encoding="utf-8-sig"))
    action = next(item for item in catalog["items"] if item["id"] == "walk-back")
    return tuple(actor.norm(frame["rows"]) for frame in action["frames"])


def rear_pose(frame, *, cut=CUT, step_frames=STEP_FRAMES, stride=STRIDE):
    step, offset = divmod(frame - cut + 3, step_frames)
    phase = offset / step_frames
    index = (step % 2) * 2 + int(phase >= .52)
    depth = START_DEPTH + (step + phase) * stride
    return rear_walk()[index], depth


@lru_cache(maxsize=1)
def rear_background():
    return avenue.background().resize(STAGE_SIZE, Image.Resampling.NEAREST)


def screen(x, depth, height=0, *, camera=None):
    point = avenue.project if camera is None else camera.project
    return tuple(v * STAGE_SCALE for v in point(x, depth, height))


@lru_cache(maxsize=4)
def opaque_spans(rows):
    spans = []
    for y, row in enumerate(rows[:actor.GROUND_ROW]):
        for occupied, group in groupby(enumerate(row), key=lambda cell: cell[1] != "."):
            pixels = tuple(group)
            if occupied:
                spans.append((y, pixels[0][0], pixels[-1][0] + 1))
    return tuple(spans)


def shadow(image, rows, depth, screen_at=screen):
    # 让完整轮廓落到地面。上方像素在地上的投影更远，轮廓也随距离逐渐软掉。
    mask = Image.new("L", image.size)
    draw = ImageDraw.Draw(mask)
    cell = ACTOR_HEIGHT / actor.GROUND_ROW
    for y, start, stop in opaque_spans(rows):
        left, right = (start - 19.5) * cell, (stop - 19.5) * cell
        height = (actor.GROUND_ROW - y) * cell
        far = depth - height * 1.45
        near = far + cell * 1.45
        opacity = round(85 - 43 * height / ACTOR_HEIGHT)
        avenue.polygon(draw, (screen_at(left, near), screen_at(right, near),
                              screen_at(right, far), screen_at(left, far)), opacity)
    blurred = mask.filter(ImageFilter.GaussianBlur(.34 * STAGE_SCALE))
    image.paste("#3a2c3b", (0, 0, *image.size), blurred)

    draw = ImageDraw.Draw(image, "RGBA")
    ground_y = screen_at(0, depth)[1]
    for y, start, stop in opaque_spans(rows):
        if y == actor.GROUND_ROW - 1:
            a, _ = screen_at((start - 20.2) * cell, depth)
            b, _ = screen_at((stop - 18.8) * cell, depth)
            draw.ellipse((round(a), round(ground_y - .65 * STAGE_SCALE),
                          round(b), round(ground_y + 1.1 * STAGE_SCALE)), fill=(53, 39, 52, 75))


def draw_rear(background, rows, depth, *, camera=None):
    image = background.copy()
    screen_at = partial(screen, camera=camera)
    shadow(image, rows, depth, screen_at)
    x, y = screen_at(0, depth)
    if camera is None:
        scale = ACTOR_HEIGHT * avenue.LENS * STAGE_SCALE / (actor.GROUND_ROW * depth)
    else:
        scale = (y - screen_at(0, depth, ACTOR_HEIGHT)[1]) / actor.GROUND_ROW
    pose = sprite(rows)
    paint = pose.resize((round(pose.width * scale), round(pose.height * scale)), Image.Resampling.NEAREST)
    position = round(x - 19.5 * scale), round(y - actor.GROUND_ROW * scale)
    image.paste(paint, position, paint)
    return image


def rear_stage(frame):
    return draw_rear(rear_background(), *rear_pose(frame))


def camera(frame):
    return SIDE_VIEW if frame < CUT else REAR_VIEW


def stage(frame):
    return side_stage(frame) if frame < CUT else rear_stage(frame)
