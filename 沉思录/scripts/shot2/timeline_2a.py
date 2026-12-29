"""2A 的动作和声音共用 30 fps 局部帧号。第 0 帧对应全片 22.00 秒。"""
from __future__ import annotations

import math
from dataclasses import dataclass

from preview_2a import INK_ROWS

FPS, FRAMES, START = 30, 228, 22.0
IGNITE, PAPER_TOUCH, PAPER_FLAT = 3, 108, 128
# 每一行从首次触纸到收笔。中间四帧用于离纸和回到下一行行首。
STROKES = ((151, 162), (167, 178), (183, 193), (198, 204))
Point = tuple[float, float]
Arm = tuple[Point, Point, Point]
NEAR_BONES = (14.0, 13.0)  # 场景为原人物网格的两倍，最长伸手 13.5 个原始像素。
FAR_BONES = (10.5, 10.0)


def progress(frame, first, last):
    return max(0.0, min(1.0, (frame-first)/(last-first)))


def eased(frame, first, last):
    t = progress(frame, first, last)
    return t*t*(3.0-2.0*t)


def mix(a, b, p):
    return tuple(v+(w-v)*p for v, w in zip(a, b))


def path(frame, keys):
    for (f0, a), (f1, b) in zip(keys, keys[1:]):
        if frame <= f1:
            return mix(a, b, eased(frame, f0, f1))
    return keys[-1][1]


def arm(shoulder: Point, wrist: Point, lengths: tuple[float, float]) -> Arm:
    """用两个定长圆弧交点求手肘。不可触达就报出手位，手和道具不会被各自挪开。"""
    upper, lower = lengths
    dx, dy = wrist[0]-shoulder[0], wrist[1]-shoulder[1]
    reach = math.hypot(dx, dy)
    if not abs(upper-lower) < reach <= upper+lower:
        raise ValueError(f"肩 {shoulder} 到手 {wrist} 的距离 {reach:.2f} 超出关节范围 {lengths}")
    projection = (upper**2-lower**2+reach**2)/(2*reach)
    height = math.sqrt(max(0.0, upper**2-projection**2))
    elbow = (shoulder[0]+(projection*dx-height*dy)/reach,
             shoulder[1]+(projection*dy+height*dx)/reach)
    return shoulder, elbow, wrist


def nib_offset(direction):
    a = math.radians(direction+180-12)  # 羽轴天然略弯，笔尖到握点长度固定
    return 8.5*math.cos(a), 8.5*math.sin(a)


def writing_nib(frame):
    """在纸上向右行笔，换行时先上抬再向左回送。"""
    for row, (first, last) in enumerate(STROKES):
        x, y, width = INK_ROWS[row]
        if frame <= last:
            return (x+width*progress(frame, first, last), float(y))
        if row+1 < len(STROKES) and frame < STROKES[row+1][0]:
            p = progress(frame, last, STROKES[row+1][0])
            nx, ny, _ = INK_ROWS[row+1]
            tip = mix((x+width, y), (nx, ny), p*p*(3-2*p))
            return tip[0], tip[1]-2.8*math.sin(math.pi*p)
    x, y, width = INK_ROWS[-1]
    return float(x+width), float(y)


def ink_ends(frame):
    return tuple(min(x+width, round(x+width*progress(frame, start, end))) if frame >= start else None
                 for (x, _, width), (start, end) in zip(INK_ROWS, STROKES))


FULL = (0., 0., 320., 180.)
MEDIUM = (43., 28., 283., 163.)
CLOSE = (92., 43., 252., 133.)


def camera(frame):
    if frame <= PAPER_TOUCH:
        return mix(FULL, MEDIUM, eased(frame, 65, 105))
    return mix(MEDIUM, CLOSE, eased(frame, 123, 172))


@dataclass
class Pose:
    origin: Point
    view: int
    head_shift: Point
    head_angle: float
    blink: int
    near: Arm
    far: Arm
    nib: Point
    feather: Point
    curl: float


def pose(frame):
    origin = path(frame, ((0,(110,55)),(34,(111,54)),(68,(111,54)),(97,(113,55)),
                          (119,(113,55)),(135,(118,56)),(151,(124,56)),(181,(124,56)),
                          (192,(121,56)),(204,(116,56))))
    ox, oy = origin
    direction, = path(frame, ((0,(-40,)),(36,(-59,)),(65,(-59,)),(78,(-12,)),
                              (92,(88,)),(103,(157,)),(119,(157,)),(131,(171,)),
                              (137,(211,)),(142,(257,)),(149,(267,))))
    if frame >= STROKES[0][0]:
        nib = writing_nib(frame)
        # 靠近行首时把羽轴转直，笔尖仍在原来的字上，羽毛沿脸外侧走。
        outside_face = (1-eased(nib[0], 192.5, 198))*(1-eased(frame, 196, 204))
        direction = 249 + 18*outside_face
    nx, ny = nib_offset(direction)
    first_x, first_y, _ = INK_ROWS[0]
    if frame < STROKES[0][0]:
        # 先把笔收回自己一侧，等扶纸的手压平纸页，再把笔带到行首。
        gx, gy = path(frame, ((0,(164,98)),(36,(171,91)),(64,(171,91)),
                              (81,(169,96)),(96,(158,103)),(107,(155,104)),
                              (119,(155,104)),(131,(167,106)),(140,(188,108)),
                              (144,(187,99)),(147,(first_x-nx-.5,first_y-ny-1.7)),
                              (151,(first_x-nx,first_y-ny))))
        nib = (gx+nx, gy+ny)
    else:
        gx, gy = nib[0]-nx, nib[1]-ny
    angle = math.radians(direction)
    feather = gx+20.5*math.cos(angle), gy+20.5*math.sin(angle)
    far_hand = path(frame, ((0,(152,104)),(37,(153,103)),(76,(153,103)),
                            (91,(162,102)),(PAPER_TOUCH,(177,94)),(111,(177,94)),
                            (PAPER_FLAT,(174,100)),(145,(171,103))))
    near = arm((ox+46.5, oy+41.5), (gx, gy), NEAR_BONES)
    far = arm((ox+47, oy+42), far_hand, FAR_BONES)
    head_x, head_y, tilt = path(frame, ((0,(0,0,-3)),(35,(0,-2,0)),(68,(0,-2,0)),
                                        (83,(1,0,-2)),(101,(1,0,0)),(121,(1,0,0)),
                                        (151,(3,1,-10)),(179,(3,1,-9)),(205,(3,1,-10))))
    blink = 0
    for first in (73, 216):
        if first <= frame < first+5:
            blink = (1,2,2,2,1)[frame-first]
    curl = eased(frame, 77, 100)*(1-eased(frame, 111, PAPER_FLAT))
    return Pose(origin, 1 if frame < 76 else 2, (head_x,head_y), tilt, blink,
                near, far, nib, feather, curl)
