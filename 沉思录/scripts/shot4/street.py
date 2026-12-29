"""复用 16b 街景和已通过的大白坐姿。"""

import base64
from functools import lru_cache
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor, ImageDraw
from playwright.sync_api import sync_playwright


PREVIEW = (
    Path(__file__).resolve().parents[2]
    / "分镜" / "代码渲染" / "B版像素样片" / "16b_把自己接回来" / "preview.html"
)
SIZE = (320, 180)
GROUND = 132
SEAT_ORIGIN = (124, GROUND - 27)


def capture_street(lighting):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page()
        page.goto(PREVIEW.as_uri())
        data = page.evaluate(
            """
            (lighting) => {
                const images = lighting.map(([glowLevel, panesLit]) => {
                    seed = 0x9a1856;
                    garden(); paving(); cottage({glowLevel, panesLit}); overlay();
                    return pixel.toDataURL().split(',')[1];
                });
                return {images, sit: poses.sit, colors: poses.colors};
            }
            """,
            lighting,
        )
        browser.close()
    images = tuple(Image.open(BytesIO(base64.b64decode(png))).convert("RGB") for png in data["images"])
    return images, tuple(data["sit"]), data["colors"]


@lru_cache(maxsize=1)
def read_street():
    (background,), rows, palette = capture_street([(0.5, False)])
    return background, rows, palette


@lru_cache(maxsize=4)
def seated(shoulder_shift):
    _, rows, palette = read_street()
    # 只动头和上身，裤腿与鞋底锁在原坐姿的地面线上。
    neck = 22
    upper = rows[:neck]
    if shoulder_shift > 0:
        upper = ("",) * shoulder_shift + upper[:-shoulder_shift]
    elif shoulder_shift < 0:
        upper = upper[-shoulder_shift:] + (upper[-1],) * -shoulder_shift
    body = Image.new("RGBA", (max(map(len, rows)), len(rows)))
    colors = {key: (*ImageColor.getrgb(value), 255) for key, value in palette.items()}
    for y, row in enumerate(upper + rows[neck:]):
        for x, cell in enumerate(row):
            if cell != ".":
                body.putpixel((x, y), colors[cell])
    return body


def place_character(image, shoulder_shift, foot_glow=None, *, body=None):
    shade = Image.new("RGBA", SIZE)
    draw = ImageDraw.Draw(shade)
    draw.rectangle((138, GROUND - 1, 151, GROUND + 1), fill=(58, 43, 58, 76))
    draw.rectangle((136, GROUND, 153, GROUND), fill=(50, 39, 51, 128))
    image.paste(shade, (0, 0), shade.getchannel("A"))
    if body is None:
        body = seated(shoulder_shift)
    if foot_glow is not None:
        x, y = SEAT_ORIGIN
        reflection = foot_glow[y:y + body.height, x:x + body.width]
        # 路面的反光只从鞋底向衣摆渐弱，脸和头发仍在原来的光线下。
        gain = np.clip((y + np.arange(body.height) - (GROUND - 7)) / 5, 0, 1)
        pixels = np.array(body)
        pixels[:, :, :3] = np.clip(pixels[:, :, :3] + 0.68 * gain[:, None, None] * reflection, 0, 255)
        body = Image.fromarray(pixels)
    image.paste(body, SEAT_ORIGIN, body.getchannel("A"))
