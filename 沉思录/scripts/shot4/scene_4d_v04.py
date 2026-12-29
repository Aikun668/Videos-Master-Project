"""4D v04 从背影近处开始，拉远后才看见夕阳和整条街。"""

from scene_4c_v02 import t as tween
import scene_4d_v03 as previous


START, END, FPS = previous.START, previous.END, previous.FPS
DURATION, FRAMES = previous.DURATION, previous.FRAMES
SETUP = previous.UPRIGHT - round(.60 * FPS)
CUT = previous.TURN + 1
WIDE = CUT + round(2.30 * FPS)


def view(left, top, height):
    return left, top, left + height * 16 / 9, top + height


SIDE_CLOSE = view(77, 88.1, 77)
REAR_CLOSE = view(39.5, 62, 116)


def camera(frame):
    if frame < SETUP:
        return previous.reference.SIDE_VIEW
    if frame < CUT:
        return tween.path(frame, ((SETUP, previous.reference.SIDE_VIEW), (previous.UPRIGHT, SIDE_CLOSE)))
    return tween.path(frame, ((CUT, REAR_CLOSE), (WIDE, previous.reference.REAR_VIEW)))


def stage(frame):
    if frame < CUT:
        return previous.stage(frame)
    return previous.stage(frame + previous.CUT - CUT)
