"""4D v05 从低机位近拍背影，同时后退和抬升相机。"""

import math

from PIL import Image

import scene_4d_v03 as walk
import scene_4d_v04 as side
from scene_4c_v02 import t as tween


START, END, FPS = side.START, side.END, side.FPS
DURATION, FRAMES, CUT = side.DURATION, side.FRAMES, side.CUT
WIDE = CUT + round(2.50 * FPS)
street = walk.reference
avenue = street.avenue

LOW = (.88, 10.9, 1.34, math.radians(12), 187, 72)
HIGH = (avenue.CAMERA_RIGHT, 0, avenue.EYE, 0, *avenue.VANISH)


def rear_camera(frame):
    right, depth, eye, pitch, cx, cy = tween.path(frame, ((CUT, LOW), (WIDE, HIGH)))
    return avenue.Camera(right, depth, eye, pitch, (cx, cy))


def camera(frame):
    return side.camera(frame) if frame < CUT else street.REAR_VIEW


def stage(frame):
    if frame < CUT or frame >= WIDE:
        return side.stage(frame)
    view = rear_camera(frame)
    rows, depth = walk.rear_pose(frame + walk.CUT - CUT)
    plate = avenue.background(warm_halo=True, camera=view)
    paper = plate.resize(street.STAGE_SIZE, Image.Resampling.NEAREST)
    return street.draw_rear(paper, rows, depth, camera=view)
