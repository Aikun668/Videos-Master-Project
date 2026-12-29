"""4B v02。镜头留在大白身上，他想起倒掉的积木，手慢慢放松。"""

from functools import lru_cache

from PIL import Image, ImageDraw

import scene_4a as a
import scene_4b as first_version
import street
import assets as blocks  # scene_4a 引入了分镜 1 的原道具目录。


START = first_version.START
END = first_version.END
FPS = first_version.FPS
DURATION = first_version.DURATION
FRAMES = first_version.FRAMES
LAST = first_version.LAST
at = first_version.at

LOOK_FORWARD, LOOK_BACK = map(at, (133.60, 135.76))
BUBBLE_IN, LOOK_STEADY = map(at, (135.92, 136.56))
HAND_CLOSE = at(139.76)
BUBBLE_OUT, BUBBLE_GONE = map(at, (141.12, 141.40))
HAND_RELEASE, HAND_OPEN = map(at, (141.60, 141.84))

BUBBLE_STEPS = (0.42, 0.72, 1.0)
BUBBLE_X, BUBBLE_BOTTOM = 151, 108


def camera(_frame):
    return a.camera(LAST)


def shoulders(frame):
    if frame >= HAND_OPEN:
        return 0
    if LOOK_BACK <= frame < LOOK_STEADY or HAND_RELEASE <= frame < HAND_OPEN:
        return -1
    return a.shoulders(LAST + frame)


def hand_at(frame):
    if HAND_CLOSE <= frame < HAND_RELEASE:
        return "closed"
    if frame >= HAND_OPEN:
        return "open"
    return "rest"


@lru_cache(maxsize=8)
def pose(shift, look_up, hand):
    body = street.seated(shift)
    if not look_up and hand == "rest":
        return body
    body = body.copy()
    if look_up:
        dark = body.getpixel((24, 16 + shift))
        white = body.getpixel((23, 17 + shift))
        body.putpixel((24, 15 + shift), dark)
        body.putpixel((24, 17 + shift), white)
    palm = body.getpixel((27, 23))
    sleeve = body.getpixel((26, 23))
    if hand == "closed":
        body.putpixel((26, 23), palm)
        body.putpixel((27, 23), sleeve)
    elif hand == "open":
        body.putpixel((27, 23), sleeve)
        body.putpixel((28, 23), palm)
        body.putpixel((29, 23), palm)
        body.putpixel((28, 24), palm)
    return body


def bubble_scale(frame):
    if frame < BUBBLE_IN or frame >= BUBBLE_GONE:
        return 0.0
    if frame >= BUBBLE_OUT:
        return BUBBLE_STEPS[1 - min(1, (frame - BUBBLE_OUT) // 4)]
    return BUBBLE_STEPS[min(2, (frame - BUBBLE_IN) // 3)]


@lru_cache(maxsize=3)
def memory_bubble(scale):
    if scale != 1.0:
        full = memory_bubble(1.0)
        return full.resize(tuple(round(length * scale) for length in full.size), Image.Resampling.NEAREST)
    bubble = Image.new("RGBA", (32, 23))
    draw = ImageDraw.Draw(bubble)
    draw.polygon(
        ((3, 0), (28, 0), (31, 3), (31, 17), (28, 20), (11, 20), (4, 22), (5, 20), (3, 20), (0, 17), (0, 3)),
        fill="#292430",
    )
    draw.polygon(
        ((3, 1), (28, 1), (30, 3), (30, 17), (28, 19), (8, 19), (6, 20), (7, 19), (3, 19), (1, 17), (1, 3)),
        fill="#ede4d0",
    )
    for index, cracks, position in ((3, 2, (9, 1)), (1, 0, (4, 11)), (2, 0, (18, 12))):
        rows = blocks.block_rows(blocks.icon_of(index), cracks)
        piece = Image.new("RGBA", (blocks.BLOCK_W, blocks.BLOCK_H))
        piece.putdata([(*blocks.BLOCK_PAL[cell], 255) for row in rows for cell in row])
        if cracks:
            piece = piece.rotate(11, Image.Resampling.NEAREST, expand=True)
            piece = piece.crop(piece.getbbox())
        bubble.paste(piece, position, piece)
    return bubble


def stage(frame):
    background, _, _ = street.read_street()
    image = background.copy()
    shift = shoulders(frame)
    look_up = LOOK_FORWARD <= frame < HAND_CLOSE
    street.place_character(image, shift, body=pose(shift, look_up, hand_at(frame)))
    scale = bubble_scale(frame)
    if scale:
        bubble = memory_bubble(scale)
        image.paste(bubble, (BUBBLE_X, BUBBLE_BOTTOM + shift - bubble.height), bubble.getchannel("A"))
    return image.resize(a.slip.SIZE, Image.Resampling.NEAREST)
