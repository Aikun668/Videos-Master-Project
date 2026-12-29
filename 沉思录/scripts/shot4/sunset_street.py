"""同一条街在大白右后方看到的样子。所有地面元素共用大道的透视。"""

from dataclasses import dataclass
from functools import cached_property, lru_cache, partial
from itertools import pairwise
import math
from random import Random

import numpy as np
from PIL import Image, ImageDraw

from street import SIZE, read_street


VANISH = (195, 63)
SUN = (195, 51)
CAMERA_RIGHT, EYE, LENS = 5.8, 8.6, 150
NEAR, FAR = 8, 218


@dataclass(frozen=True)
class Camera:
    right: float
    depth: float
    eye: float
    pitch: float
    center: tuple[float, float]

    @property
    def near(self):
        return self.depth + 1.4

    @cached_property
    def orientation(self):
        return math.cos(self.pitch), math.sin(self.pitch)

    def project(self, x, depth, height=0):
        cosine, sine = self.orientation
        forward, height = depth - self.depth, height - self.eye
        view_depth = forward * cosine + height * sine
        view_height = height * cosine - forward * sine
        unit = LENS / view_depth
        return self.center[0] + (x - self.right) * unit, self.center[1] - view_height * unit


def clip_near(corners, near):
    vertices = tuple((x, z, *height) if height else (x, z, 0) for x, z, *height in corners)
    result = []
    for start, end in pairwise((*vertices, vertices[0])):
        a, b = start[1] >= near, end[1] >= near
        if a != b:
            t = (near - start[1]) / (end[1] - start[1])
            result.append((start[0] + (end[0] - start[0]) * t,
                           near, start[2] + (end[2] - start[2]) * t))
        if b:
            result.append(end)
    return result


def project(x, depth, height=0):
    unit = LENS / depth
    return VANISH[0] + (x - CAMERA_RIGHT) * unit, VANISH[1] + (EYE - height) * unit


def polygon(draw, points, fill):
    draw.polygon(tuple((round(x), round(y)) for x, y in points), fill=fill)


def plane(draw, corners, fill, *, camera=None):
    point = project if camera is None else camera.project
    if camera is not None and any(z < camera.near for _, z, *_ in corners):
        corners = clip_near(corners, camera.near)
    if len(corners) >= 3:
        polygon(draw, (point(*corner) for corner in corners), fill)


def ground(draw, left, right, near, far, fill, *, camera=None):
    plane(draw, ((left, near), (right, near), (right, far), (left, far)), fill, camera=camera)


def wall(draw, x, near, far, bottom, top, fill, *, camera=None):
    plane(draw, ((x, near, bottom), (x, far, bottom), (x, far, top), (x, near, top)), fill, camera=camera)


def sky(*, warm_halo=False):
    width, height = SIZE
    y, x = np.mgrid[:height, :width]
    colors = ((95, 77, 102), (137, 103, 119), (189, 135, 125), (209, 151, 119))
    band = np.stack([np.interp(y, (0, 26, 48, 71), channel) for channel in zip(*colors)], axis=-1)
    dx, dy = x - SUN[0], y - SUN[1]
    ambient = np.exp(-(dx / 79) ** 2 - (dy / 31) ** 2)
    rgb = band + ambient[..., None] * np.array((25, 16, 5))
    if warm_halo:
        core = np.exp(-(dx / 15) ** 2 - (dy / 11) ** 2)
        haze = np.exp(-(dx / 41) ** 2 - (dy / 17) ** 2)
        scatter = .50 * core + .31 * haze
        rgb += (np.array((255, 207, 141)) - rgb) * scatter[..., None]
    rgb = np.uint8(np.clip(np.rint(rgb), 0, 255))
    rgb[VANISH[1] + 2:] = (147, 119, 123)
    return Image.fromarray(rgb)


def horizon(image):
    draw = ImageDraw.Draw(image)
    draw.polygon(((0, 40), (23, 40), (23, 42), (48, 42), (48, 43), (76, 43), (76, 45),
                  (51, 45), (51, 44), (14, 44), (14, 43), (0, 43)), fill="#ab8392")
    draw.polygon(((253, 29), (284, 29), (284, 30), (319, 30), (319, 33), (272, 33),
                  (272, 32), (253, 32)), fill="#9d7d91")
    x, y = SUN
    draw.rounded_rectangle((x - 7, y - 6, x + 7, y + 6), radius=5, fill="#f9d89a")
    draw.rectangle((x - 5, y + 3, x + 5, y + 4), fill="#f6cd91")
    for x, width, top in ((0, 36, 50), (38, 32, 52), (74, 23, 55), (99, 29, 54),
                          (130, 18, 58), (150, 14, 60), (165, 11, 61),
                          (217, 10, 61), (228, 18, 56), (248, 19, 57),
                          (268, 27, 52), (297, 23, 47)):
        draw.rectangle((x, top + 2, x + width, 75), fill="#92717d")
        draw.rectangle((x + 2, top, x + width - 2, top + 2), fill="#8b6c79")


@lru_cache(maxsize=2)
def skyline(warm_halo):
    image = sky(warm_halo=warm_halo)
    horizon(image)
    return image


def tilted_sky(image, camera):
    # 天空很远，机位升降只改近处的透视。天空随俯仰转动。
    width, height = SIZE
    y, x = np.mgrid[:height, :width]
    cosine, sine = camera.orientation
    up = (camera.center[1] - y) / LENS
    forward = cosine - up * sine
    source_x = VANISH[0] + (x - camera.center[0]) / forward
    source_y = VANISH[1] - LENS * (up * cosine + sine) / forward
    cols = np.clip(np.rint(source_x).astype(int), 0, width - 1)
    rows = np.clip(np.rint(source_y).astype(int), 0, height - 1)
    pixels = np.asarray(image)[rows, cols]
    upper = 1 - np.clip(-source_y * .0014, 0, .12)
    return Image.fromarray(np.rint(pixels * upper[..., None]).astype(np.uint8))


def paving(image, camera=None):
    draw = ImageDraw.Draw(image)
    pave = partial(ground, draw, camera=camera)
    point = project if camera is None else camera.project
    visible_depth = 0 if camera is None else camera.near
    pave(-29, 29, NEAR, FAR, "#58564b")
    pave(-12.9, 12.9, NEAR, FAR, "#584852")
    pave(-11.3, 11.3, NEAR, FAR, "#786569")
    pave(-11.3, 11.3, 77, FAR, "#91777a")
    rng = Random(0x9A1856)
    depths = range(10, 78, 3)
    for z in reversed(depths):
        for col in range(7):
            left = -11.24 + col * 3.2
            warm = 1 - abs(col - 3) / 3
            fade = min(1, (z - 10) / 67)
            lift = rng.choice((-3, -1, 0, 2, 3))
            color = (round(121 + 9 * warm + 13 * fade + lift),
                     round(104 + 4 * warm + 8 * fade + lift),
                     round(108 + 4 * fade + lift))
            pave(left, left + 3.11, z + .045, z + 2.93, color)
            if visible_depth <= z < 61:
                start = point(left, z)
                stop = point(left + 3.2, z)
                seam_color = (round(97 + 25 * fade), round(81 + 23 * fade), round(89 + 18 * fade))
                draw.line((*start, *stop), fill=seam_color)
                if col:
                    far_edge = point(left, z + 2.94)
                    draw.line((*start, *far_edge), fill=seam_color)
            if z < 36 and (col + z // 3) % 3 == 0:
                pave(left + .6, left + 1.22, z + 1.44, z + 1.55, "#938080")
    for inner, outer, light, dark in ((-11.25, -12.9, "#ac8984", "#755c62"),
                                       (11.25, 12.9, "#a17f81", "#725961")):
        left, right = sorted((inner, outer))
        pave(left, right, NEAR, FAR, dark)
        pave(inner - .08, inner + .08, NEAR, FAR, light)
        for z in depths:
            pave(left, right, z, z + .10, "#604956")


def tree(draw, x, z, height, camera=None):
    point = project if camera is None else camera.project
    base_x, base_y = point(x, z)
    scale = height * LENS / z if camera is None else base_y - point(x, z, height)[1]
    points = ((-.48, -.45), (-.48, -.62), (-.36, -.62), (-.36, -.74), (-.25, -.74),
              (-.25, -.88), (-.12, -.88), (-.12, -.97), (.22, -.97), (.22, -.90),
              (.36, -.90), (.36, -.79), (.48, -.79), (.48, -.49), (.31, -.49),
              (.31, -.37), (-.32, -.37), (-.32, -.45))
    draw.rectangle((round(base_x - .065 * scale), round(base_y - .55 * scale),
                    round(base_x + .067 * scale), round(base_y)), fill="#493a40")
    draw.rectangle((round(base_x + .013 * scale), round(base_y - .49 * scale),
                    round(base_x + .066 * scale), round(base_y - .01 * scale)), fill="#6a514b")
    polygon(draw, ((base_x + dx * scale, base_y + dy * scale) for dx, dy in points), "#38413d")
    for blob, color in (
        (((-.35,-.52),(-.35,-.65),(-.20,-.65),(-.20,-.76),(.06,-.76),(.06,-.67),
          (.16,-.67),(.16,-.50),(.01,-.50),(.01,-.45),(-.25,-.45),(-.25,-.52)), "#4b5244"),
        (((-.21,-.68),(-.21,-.82),(-.06,-.82),(-.06,-.91),(.18,-.91),(.18,-.84),
          (.36,-.84),(.36,-.70),(.27,-.70),(.27,-.65),(.02,-.65),(.02,-.59),
          (-.14,-.59),(-.14,-.68)), "#626349"),
        (((.09,-.79),(.09,-.88),(.24,-.88),(.24,-.82),(.32,-.82),(.32,-.73),
          (.16,-.73),(.16,-.79)), "#737053"),
    ):
        polygon(draw, ((base_x + dx * scale, base_y + dy * scale) for dx, dy in blob), color)


def boundary(image, camera=None):
    draw = ImageDraw.Draw(image, "RGBA")
    pave = partial(ground, draw, camera=camera)
    face = partial(wall, draw, camera=camera)
    cap = partial(plane, draw, camera=camera)
    for x, depth, height in ((-20, 78, 12), (18, 70, 11), (-18, 43, 12),
                             (16, 42, 13), (18, 23, 14), (-21, 14, 14)):
        pave(x - .55, x + .53, depth - 4.2, depth, (44, 35, 46, 42))
        tree(draw, x, depth, height, camera)
    for x in (-13.1, 13.1):
        outer = x * 1.052
        face(x, NEAR, 92, 0, .36, "#4b3e49")
        face(x, NEAR, 92, .36, 2.34, "#614e59")
        for z in range(91, 9, -2):
            face(x, z, z + .12, .09, 1.92, "#473a48")
            face(x, z, z + 1.94, .67, .74, "#4b3e4b")
            face(x, z + .6, z + .72, .74, 1.94, "#4b3e4b")
        face(x, NEAR, 92, 1.99, 2.11, "#987c81")
        face(x, NEAR, 92, 2.26, 2.42, "#483b49")
        cap(((x, NEAR, 2.42), (outer, NEAR, 2.42),
                      (outer, 92, 2.42), (x, 92, 2.42)), "#827177")
        for z in range(90, 8, -7):
            piers(draw, x, outer, z, camera)


def piers(draw, x, outer, z, camera):
    face = partial(wall, draw, camera=camera)
    cap = partial(plane, draw, camera=camera)
    face(x, z, z + .82, 0, 2.89, "#493b48")
    cap(((x, z, 0), (outer, z, 0), (outer, z, 2.89), (x, z, 2.89)), "#58464f")
    face(x, z + .11, z + .72, .3, 2.57, "#806570")
    face(x, z + .2, z + .62, .65, 2.02, "#66525c")
    face(x, z - .11, z + .91, 2.63, 2.96, "#94777d")
    cap(((x, z - .11, 2.96), (outer, z - .11, 2.96),
                  (outer, z + .91, 2.96), (x, z + .91, 2.96)), "#ad8e8b")


@lru_cache(maxsize=1)
def cottage_textures():
    original, _, _ = read_street()
    facade = original.crop((227, 64, 309, 107)).convert("RGBA")
    tiles = original.crop((237, 35, 297, 56)).convert("RGBA")
    return facade, tiles


def projected_facade(facade, quad):
    matrix = []
    target = []
    width, height = facade.size
    for (x, y), (u, v) in zip(quad, ((0, 0), (width, 0), (width, height), (0, height)), strict=True):
        matrix.extend(((x, y, 1, 0, 0, 0, -u * x, -u * y),
                       (0, 0, 0, x, y, 1, -v * x, -v * y)))
        target.extend((u, v))
    coefficients = np.linalg.solve(matrix, target)
    return facade.transform(SIZE, Image.Transform.PERSPECTIVE, coefficients, Image.Resampling.NEAREST)


def place_cottage(image, camera=None):
    point = project if camera is None else camera.project
    road, rear, ridge = -13.2, -19.3, -16.3
    near, far, eave, top = 18.3, 31.0, 6.4, 9.5
    ground_draw = ImageDraw.Draw(image, "RGBA")
    floor = partial(ground, ground_draw, camera=camera)
    floor(rear - .2, road + 1.28, near - 4.2, far, (52, 34, 46, 73))
    floor(road, road + .78, near - .4, far + .25, "#6c5559")

    facade, tiles = cottage_textures()
    span = (point(road, near, eave), point(road, far, eave), point(road, far), point(road, near))
    face = projected_facade(facade, span)
    image.paste(face, (0, 0), face)

    draw = ImageDraw.Draw(image, "RGBA")
    surface = partial(plane, draw, camera=camera)
    wall_face = partial(wall, draw, camera=camera)
    surface(((rear, near, 0), (road, near, 0), (road, near, eave),
                  (ridge, near, top), (rear, near, eave)), "#634b51")
    for h in (1.05, 2.05, 3.05, 4.05, 5.05, 6.05):
        surface(((rear, near, h), (road, near, h), (road, near, h + .075),
                      (rear, near, h + .075)), "#785a5d")
    end = ((-17.9, near, 2.62), (-15.6, near, 2.62), (-15.6, near, 4.74), (-17.9, near, 4.74))
    surface(end, "#3d303e")
    end_glass = ((-17.65, near, 2.89), (-15.84, near, 2.89), (-15.84, near, 4.42), (-17.65, near, 4.42))
    surface(end_glass, "#594957")
    surface(((-16.84, near, 2.89), (-16.72, near, 2.89), (-16.72, near, 4.42),
                  (-16.84, near, 4.42)), "#473848")
    surface(((-18.06, near, 2.58), (-15.44, near, 2.58), (-15.44, near, 2.73),
                  (-18.06, near, 2.73)), "#957071")
    surface(((road - .11, near, .28), (road, near, .28), (road, near, eave),
                  (road - .11, near, eave)), "#9b7466")

    roof_edge, overhang, roof_tip = road + .48, near - .55, far + .48
    roof = (point(ridge, overhang, top + .08), point(ridge, roof_tip, top + .08),
            point(roof_edge, roof_tip, eave + .14), point(roof_edge, overhang, eave + .14))
    tiling = projected_facade(tiles, roof)
    image.paste(tiling, (0, 0), tiling)
    surface(((rear - .3, overhang, eave), (ridge, overhang, top + .07),
                  (roof_edge, overhang, eave + .14), (roof_edge, overhang, eave - .18),
                  (ridge, overhang, top - .31), (rear - .3, overhang, eave - .27)), "#4c3442")
    wall_face(roof_edge, overhang, roof_tip, eave - .16, eave + .14, "#845752")
    wall_face(roof_edge, overhang, roof_tip, eave + .08, eave + .19, "#b77f70")
    surface(((-16.8, 23.7, 9.35), (-16.2,23.7,9.35), (-16.2,23.7,10.2),
                  (-16.8,23.7,10.2)), "#77515a")
    wall_face(-16.2, 23.7, 24.46, 9.35, 10.2, "#8b5c62")
    surface(((-16.87,23.61,10.2),(-16.11,23.61,10.2),(-16.11,24.56,10.2),
                  (-16.87,24.56,10.2)), "#aa7375")
    floor(-12.95, -10.7, 24.8, 28.9, "#876e72")
    floor(-12.95, -11.65, 25.2, 28.4, "#ad8d81")


@lru_cache(maxsize=2)
def background(*, warm_halo=False, camera=None):
    horizon_image = skyline(warm_halo)
    image = horizon_image.copy() if camera is None else tilted_sky(horizon_image, camera)
    paving(image, camera)
    boundary(image, camera)
    place_cottage(image, camera)
    return image
