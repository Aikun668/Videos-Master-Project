"""4D v03，递手接起前段，扶起卡在旁白，尾句切夕阳步行。"""

from functools import lru_cache
from itertools import pairwise

from PIL import Image

from scene_4d import at
import scene_4d_v02 as reference


START, END, FPS = reference.START, reference.END, reference.FPS
DURATION, FRAMES = reference.DURATION, reference.FRAMES

# 逐字对齐稿以全片为原点。起手在「把」，接触在「接」，切镜在「这大概」。
LOOK_BRICK, LOOK_HAND = map(at, (154.72, 156.24))
REACH, GRIP, PULL, UPRIGHT = map(at, (156.48, 156.88, 157.0, 157.38))
RELEASE, ARMS_DOWN, TURN, CUT = map(at, (157.44, 157.58, 157.60, 157.68))
ACTION = (
    (REACH, 1),
    (GRIP, reference.GRIP),
    (PULL, reference.PULL),
    (UPRIGHT, reference.UPRIGHT),
    (RELEASE, reference.RELEASE),
    (ARMS_DOWN, reference.ARMS_DOWN),
    (TURN, reference.TURN),
    (CUT, reference.CUT),
)
STEP_FRAMES, STRIDE = 26, 1.10


def action_frame(frame):
    for (start, first), (end, last) in pairwise(ACTION):
        if start <= frame < end:
            return first + (last - first) * (frame - start) / (end - start)
    raise ValueError(f"第 {frame} 帧不在接手动作范围内")


@lru_cache(maxsize=2)
def waiting(look_at_brick):
    return reference.side_stage(0, seated_pose="look_down" if look_at_brick else None)


@lru_cache(maxsize=1)
def sunset():
    return reference.avenue.background(warm_halo=True).resize(reference.STAGE_SIZE, Image.Resampling.NEAREST)


def rear_pose(frame):
    return reference.rear_pose(frame, cut=CUT, step_frames=STEP_FRAMES, stride=STRIDE)


def camera(frame):
    return reference.SIDE_VIEW if frame < CUT else reference.REAR_VIEW


def stage(frame):
    if frame < REACH:
        return waiting(LOOK_BRICK <= frame < LOOK_HAND)
    if frame < CUT:
        return reference.side_stage(action_frame(frame))
    return reference.draw_rear(sunset(), *rear_pose(frame))
