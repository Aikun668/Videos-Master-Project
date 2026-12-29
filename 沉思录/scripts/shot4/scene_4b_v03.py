"""4B v03。回想摔下来的积木，再用同一双短手把它放稳。"""

from functools import lru_cache
import json
import math

from PIL import Image

import scene_4a_v02 as street
import scene_4b as timing
import assets as blocks
import draw
import scene as room
import sprites as actor


START, END, FPS = timing.START, timing.END, timing.FPS
DURATION, FRAMES = timing.DURATION, timing.FRAMES
at = timing.at
t = street.original.t

TUMBLE_HIT = at(131.44)
TUMBLE_STOP = at(131.92)
WALK_IN, PLANT = map(at, (132.88, 133.60))
MID = at(134.48)
REACH, GRIP, LIFT, HELD = map(at, (135.92, 136.24, 136.40, 136.84))
CLOSE, LOOK = map(at, (137.44, 137.92))
LOWER, PLACE, RELEASE, HAND_BACK = map(at, (139.20, 139.76, 139.92, 140.16))
STREET, LOOK_UP = map(at, (141.12, 141.60))

FOOT_X = 88.5
DROP_X, SET_X = 65, 67
INTACT = ((1, 39), (2, 52.5))
CRACKED = 3
FLOOR_Y = room.GROUND - blocks.BLOCK_H


@lru_cache(maxsize=1)
def walk():
    data = json.loads((street.LIBRARY / "通用" / "视角与动作.json").read_text(encoding="utf-8-sig"))
    left = next(item for item in data["items"] if item["id"] == "walk-left")
    return tuple(actor.Pose(actor.norm(frame["rows"]), 0, None, f"memory_walk_{i}") for i, frame in enumerate(left["frames"]))


@lru_cache(maxsize=1)
def background():
    return room.build_background()


def palm_pose(x, y):
    return actor.arm_l(actor.STAND_L, (x, y), f"memory_palm_{x}_{y}")


def hero(frame):
    if frame < WALK_IN:
        return None, FOOT_X
    if frame < PLANT:
        phase = min(3, (frame - WALK_IN) * 4 // (PLANT - WALK_IN))
        travel = t.progress(frame, WALK_IN, PLANT)
        return walk()[phase], round((FOOT_X + 15 * (1 - travel)) * 4) / 4
    if frame < REACH:
        pose = actor.SLUMP_L if MID + 5 <= frame < REACH else actor.STAND_L
    elif frame < GRIP:
        (x, y) = t.path(frame, ((REACH, (18, 23)), (GRIP, (7, 24))))
        pose = palm_pose(round(x), round(y))
    elif frame < LIFT:
        pose = actor.GRAB_L[0]
    elif frame < HELD:
        (x, y) = t.path(frame, ((LIFT, (7, 24)), (HELD, (9, 21))))
        pose = palm_pose(round(x), round(y))
    elif frame < LOWER:
        pose = actor.HOLD_L
    elif frame < PLACE:
        y = 21 + min(2, round(3 * t.progress(frame, LOWER, PLACE)))
        pose = palm_pose(9, y)
    elif frame < RELEASE:
        pose = palm_pose(9, 24)
    elif frame < HAND_BACK:
        (x, y) = t.path(frame, ((RELEASE, (10, 24)), (HAND_BACK, (20, 23))))
        pose = palm_pose(round(x), round(y))
    else:
        pose = actor.STAND_L
    return pose, FOOT_X


def rest_height(angle):
    radians = math.radians(angle)
    half_height = (blocks.BLOCK_H * abs(math.cos(radians)) + blocks.BLOCK_W * abs(math.sin(radians))) / 2
    return room.GROUND - blocks.BLOCK_H / 2 - half_height


def memory_block(frame, pose):
    if frame < TUMBLE_HIT:
        p = t.progress(frame, 0, TUMBLE_HIT)
        x = 56 + 8 * p
        angle = -35 + 55 * p
        y = rest_height(angle) - 10 * (1 - p * p)
    elif frame < TUMBLE_STOP:
        p = t.progress(frame, TUMBLE_HIT, TUMBLE_STOP)
        x = 64 + (DROP_X - 64) * (1 - (1 - p) ** 2)
        angle = 20 * (1 - p) ** 2
        clearance = max(0, 0.7 * math.sin(math.pi * min(1, 2.8 * p)))
        y = rest_height(angle) - clearance
    elif frame < GRIP:
        x, y, angle = DROP_X, FLOOR_Y, 0
    elif frame < RELEASE:
        (angle,) = t.path(frame, ((0, (0,)), (LOOK, (0,)), (LOOK + 6, (8,)), (LOWER, (8,)), (LOWER + 8, (0,))))
        ox, oy = draw.hero_origin(pose, FOOT_X)
        px, py = pose.palm
        # 把积木的右边固定在掌缘，倾转以握点为轴。
        radians = math.radians(angle)
        dx, dy = -blocks.BLOCK_W / 2, -1
        cx = ox + px + dx * math.cos(radians) - dy * math.sin(radians)
        cy = oy + py + 1 + dx * math.sin(radians) + dy * math.cos(radians)
        x, y = cx - blocks.BLOCK_W / 2, cy - blocks.BLOCK_H / 2
    else:
        x, y, angle = SET_X, FLOOR_Y, 0
    return draw.BlockDraw(CRACKED, x, y, angle, crack=2)


def memory_camera(frame):
    if frame < MID:
        return t.path(frame, ((0, (59, 63.5, 3.1)), (TUMBLE_HIT, (63, 70, 3.1)), (TUMBLE_STOP, (65, 73, 3.1))))
    if frame < CLOSE:
        return 69, 60, 1.95
    return 70, 66, 2.45


def memory(frame):
    pose, foot = hero(frame)
    piece = memory_block(frame, pose)
    view = room.View(background(), *memory_camera(frame))
    for index, x in INTACT:
        draw.draw_block(view, draw.BlockDraw(index, x, FLOOR_Y))
    draw.draw_block(view, piece)
    if pose is not None:
        view.rect(foot - 7, room.GROUND - 0.3, 14, 1.0, blocks.SHADOW, 0.22)
        draw.draw_figure(view, pose, draw.HERO_PAL, foot, 1.0)
    return Image.fromarray(view.finish())


@lru_cache(maxsize=2)
def street_frame(look_up):
    return street.stage(street.FRAMES - 1 if look_up else street.SIT_DOWN)


def stage(frame):
    return memory(frame) if frame < STREET else street_frame(frame >= LOOK_UP)


def camera(frame):
    if frame < STREET:
        return 0, 0, room.OUT_W / street.original.slip.S, room.OUT_H / street.original.slip.S
    return street.camera(street.FRAMES - 1)
