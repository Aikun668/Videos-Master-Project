"""《沉思录》2A 三张审图帧。运行 python -B scripts/shot2/preview_2a.py。

沿用第一镜的横向舞台、IP 像素比例和字幕。B 版斜侧脸和侧脸从共享库原地读。
23.60 秒看坐姿，25.60 秒看手压纸角，28.80 秒看笔尖与新墨。景别只裁同一座书房。
"""
from __future__ import annotations

import json
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

PROJECT = Path(__file__).resolve().parents[2]
SHARED = PROJECT.parent / "素材库" / "IP" / "通用动作" / "pixel_ip_actions" / "四向动作"
OUTPUT = PROJECT / "分镜" / "代码渲染" / "分镜2_2A_三帧预览_v01"
sys.path.insert(0, str(PROJECT / "scripts" / "shot1"))
from build import SubtitleLayer, subtitle_cues  # noqa: E402
from scene import OUT_H, OUT_W, vignette  # noqa: E402

KEYS = (
    (23.60, "01_23.60s_烛前停笔.png", "pause", (0, 0, 320, 180)),
    (25.60, "02_25.60s_伸手压页.png", "press", (43, 28, 283, 163)),
    (28.80, "03_28.80s_俯身书写.png", "write", (92, 43, 252, 133)),
)
EDGE = "#29222b"
WOOD = "#755047"
GOLD = "#c09354"
SKIN = "#ffe078"


def arched_window(im):
    """落日已经退到屋外。窗洞、窗框与远景共用一个拱形蒙版。"""
    d = ImageDraw.Draw(im)
    d.pieslice((22, 18, 89, 85), 180, 360, fill="#685455")
    d.rectangle((22, 52, 89, 103), fill="#685455")
    d.pieslice((25, 21, 86, 82), 180, 360, fill="#332d37")
    d.rectangle((25, 52, 86, 101), fill="#332d37")
    sky = Image.new("RGB", im.size, "#53516c")
    s = ImageDraw.Draw(sky)
    for y, color in [(42, "#62627e"), (56, "#79758b"), (69, "#928295"),
                     (77, "#ab8c96"), (85, "#c69c96"), (92, "#d7a895")]:
        s.rectangle((25, y, 86, 100), fill=color)
    s.polygon([(25, 87), (31, 85), (38, 85), (43, 83), (54, 86), (61, 83),
               (68, 83), (75, 87), (90, 87), (90, 102), (24, 102)], fill="#817382")
    s.polygon([(28, 90), (41, 85), (54, 90)], fill="#645f70")
    s.rectangle((28, 90, 55, 91), fill="#696474")
    for x in (30, 35, 40, 46, 51):
        s.rectangle((x, 92, x + 1, 98), fill="#666373")
    for x, y in ((68, 78), (76, 84)):
        s.polygon([(x, y), (x+1, y+3), (x+2, y+12), (x+1, y+16),
                   (x+1, 101), (x-1, 101), (x-1, y+16), (x-2, y+12)], fill="#555665")
    mask = Image.new("L", im.size)
    m = ImageDraw.Draw(mask)
    m.pieslice((29, 25, 82, 78), 180, 360, fill=255)
    m.rectangle((29, 52, 82, 99), fill=255)
    im.paste(sky, mask=mask)
    for degree in (202, 225, 249, 270, 291, 315, 337):
        a = math.radians(degree)
        d.line([(round(55.5 + r*math.cos(a)), round(52 + r*math.sin(a))) for r in (28, 32)], fill="#4d4046")
    d.rectangle((20, 100, 91, 103), fill="#8a6960")
    d.rectangle((18, 104, 93, 106), fill="#54454b")


def room():
    im = Image.new("RGB", (320, 180), "#513f46")
    d = ImageDraw.Draw(im)
    # 暖光落在墙面和横楣上。有限的色阶保留第一镜的整格像素。
    for radius, color in ((185, "#554148"), (145, "#5b4549"), (105, "#63494a"), (67, "#694d4b")):
        d.ellipse((230-radius, 77-radius, 230+radius, 77+radius), fill=color)
    d.rectangle((0, 0, 319, 6), fill="#433640")
    d.rectangle((0, 7, 319, 8), fill="#695052")
    for x in (5, 98, 289):
        d.rectangle((x, 0, x+6, 116), fill="#493b43")
        d.rectangle((x+1, 0, x+2, 115), fill="#695254")
        d.rectangle((x-2, 12, x+9, 15), fill="#715758")
        d.rectangle((x-1, 16, x+8, 17), fill="#453840")
    d.rectangle((0, 106, 319, 110), fill="#392f39")
    d.rectangle((0, 106, 319, 107), fill="#816159")
    d.rectangle((0, 111, 319, 138), fill="#514149")
    for x in range(-17, 320, 44):
        d.rectangle((x, 116, x+38, 135), outline="#665054")
        d.line((x+1, 135, x+38, 135), fill="#433740")
    d.rectangle((0, 138, 319, 142), fill="#3e333b")
    d.rectangle((0, 143, 319, 179), fill="#675153")
    for y in (146, 158, 174):
        d.line((0, y, 319, y), fill="#59464b")
    for x in (16, 72, 128, 184, 240, 296):
        d.line((x, 143, x-4, 146), fill="#59464b")
        d.line((x-23, 147, x-31, 157), fill="#59464b")
        d.line((x+5, 159, x-6, 173), fill="#59464b")
    arched_window(im)
    # 墙边垂带和暗纹留在画面边缘，中部给演员留净轮廓。
    d.polygon([(269, 0), (282, 0), (282, 54), (275, 60), (269, 54)], fill="#493640")
    d.line((271, 0, 271, 53), fill="#70514e")
    d.line((280, 0, 280, 53), fill="#63484a")
    d.line([(271, 53), (275, 56), (280, 52)], fill="#806154")
    return im


def furniture(d, desk_extension=0):
    d.ellipse((116, 135, 174, 145), fill="#504047")
    d.ellipse((150, 139, 274, 148), fill="#514147")
    # 凳面、脚踏和桌腿都画在人物后面。
    for x in (126, 157):
        d.polygon([(x, 111), (x+5, 111), (x+4, 141), (x, 141)], fill=EDGE)
        d.line((x+1, 115, x+1, 138), fill="#986b52")
    d.rectangle((124, 109, 165, 114), fill=EDGE)
    d.rectangle((124, 109, 165, 110), fill="#b47e56")
    d.rectangle((129, 120, 166, 122), fill="#654538")
    d.line((130, 120, 166, 120), fill="#ae7853")
    for x, top, end in ((181, 98, 137), (257, 98, 137), (167, 115, 145), (245, 115, 145)):
        d.polygon([(x, top), (x+7, top), (x+5, end), (x+1, end)], fill=EDGE)
        d.polygon([(x+1, top+1), (x+5, top+1), (x+4, end-2), (x+2, end-2)], fill=WOOD)
        d.line((x+2, 122, x+2, end-4), fill="#91634c")
    e = desk_extension
    d.polygon([(156-e,108), (176-e,92), (268,92), (252,115), (156-e,115)], fill=EDGE)
    d.polygon([(157-e,107), (176-e,93), (266,93), (250,110), (157-e,110)], fill="#9f7054")
    d.line([(159-e,108), (248,108), (264,94)], fill="#c18a62")
    d.polygon([(157-e,112), (251,112), (249,119), (160-e,119)], fill="#714b40")
    d.line((161-e,118,247,118), fill="#573c38")
    d.line((163-e,114,246,114), fill="#95664d")
    for x in (165, 245):
        d.rectangle((x, 115, x+1, 116), fill="#c39662")


def lamp_and_ink(im, flame_height=1.0, flame_lean=0):
    lamp = Image.new("RGBA", im.size)
    d = ImageDraw.Draw(lamp)
    d.ellipse((217, 99, 242, 102), fill="#79553f")
    d.ellipse((219, 96, 239, 100), fill="#493b36")
    d.ellipse((220, 95, 238, 98), fill="#b68b54")
    d.line((223, 96, 235, 96), fill="#e0af6a")
    d.polygon([(224, 93), (227, 92), (227, 89), (232, 89), (232, 92),
               (235, 94), (235, 95), (224, 95)], fill="#806044")
    d.rectangle((226, 88, 233, 90), fill=GOLD)
    d.rectangle((227, 77, 232, 88), fill="#e1ba85")
    d.rectangle((228, 77, 229, 84), fill="#f6d79f")
    d.line((232, 79, 232, 82), fill="#b78960")
    d.point((229, 76), fill="#4c3933")
    if flame_height:
        def flame(points):
            return [(x + round(flame_lean * (76-y) / 11), 76-round((76-y)*flame_height))
                    for x, y in points]
        d.polygon(flame([(230, 65), (231, 68), (231, 70), (233, 72), (232, 75),
                         (230, 76), (227, 75), (227, 72)]), fill="#e99650")
        d.polygon(flame([(230, 69), (231, 72), (231, 74), (229, 75), (228, 74)]), fill="#ffe6a1")
        d.point(flame([(230, 73)])[0], fill="#fff1c7")
    im.paste(lamp, (7, 0), lamp)
    d = ImageDraw.Draw(im)
    d.ellipse((213, 99, 225, 102), fill="#795945")
    d.polygon([(215, 97), (217, 95), (217, 93), (222, 93), (222, 95),
               (224, 97), (223, 100), (215, 100)], fill=EDGE)
    d.rectangle((216, 97, 222, 99), fill="#534650")
    d.line((216, 97, 217, 97), fill="#ae9790")
    d.line((217, 93, 222, 93), fill="#bf9971")
    d.line((218, 93, 221, 93), fill="#392e37")


def curled_page(d, height):
    def fold(points):
        result = []
        for x, y in points:
            flat_y = 104 - (x-157)*.22
            result.append((x, round(flat_y + (y-flat_y)*height)))
        return result

    d.polygon(fold([(157,104),(167,97),(177,87),(182,88),(186,95),(190,98),
                    (182,101),(174,99)]), fill="#a78059")
    d.polygon(fold([(157,104),(166,93),(174,86),(178,86),(181,88),
                    (180,92),(177,96),(171,98)]), fill="#f7dda5")
    d.line(fold([(157,104),(166,93),(174,86),(178,86),(181,88)]), fill="#8e6c55")
    d.line(fold([(180,89),(178,93),(175,96)]), fill="#d2ad7a")
    d.line(fold([(166,96),(170,92),(173,91)]), fill="#a88a6a")


INK_ROWS = ((193, 97, 8), (191, 99, 10), (189, 101, 8), (186, 104, 5))


def ink_row(d, row, end_x):
    x, y, width = INK_ROWS[row]
    end_x = min(x + width, end_x)
    if end_x >= x:
        d.line((x, y, min(x+2, end_x), y), fill="#59443d")
    if end_x >= x+4:
        d.line((x+4, y, end_x, y), fill="#59443d")


def book(d, action=None):
    """右页墨迹末端就是笔尖接触点。两只手分别由页角和这个末端定位。"""
    d.polygon([(153, 105), (165, 94), (186, 94), (190, 96), (211, 94),
               (213, 96), (203, 111), (178, 114), (153, 110)], fill=EDGE)
    d.polygon([(154, 106), (178, 109), (182, 108), (205, 106), (203, 110),
               (179, 112), (154, 109)], fill="#ac805c")
    d.polygon([(154, 105), (166, 94), (184, 95), (188, 97), (178, 109)], fill="#dfba87")
    d.polygon([(178, 109), (188, 97), (193, 95), (211, 94), (202, 106),
               (184, 108)], fill="#f2d59b")
    d.line([(155, 106), (176, 109), (178, 109)], fill="#efd2a0")
    d.line((179, 109, 188, 97), fill="#9f795e")
    d.line((181, 108, 189, 98), fill="#e3bd89")
    for row in range(4):
        x, y = 166-row*2, 97+row*2
        d.line((x, y, x+3, y), fill="#a28268")
        d.line((x+6, y+1, x+10, y+1), fill="#a28268")
    # 只在压页动作中翘起纸角。折线和手掌在同一位置相接。
    if action == "press":
        curled_page(d, 1.0)
    if action == "write":
        for row, (x, _, width) in enumerate(INK_ROWS):
            ink_row(d, row, x+width)
        return (191, 104)
    return None


@lru_cache
def original_sprites():
    def js_value(path, name):
        source = path.read_text(encoding="utf-8")
        return json.JSONDecoder().raw_decode(source.split("const "+name+"=", 1)[1])[0]

    poses = js_value(SHARED / "B版转到背面" / "preview.html", "frames")
    palette = js_value(SHARED / "B版坐地与递手" / "preview.html", "palette")
    return poses, palette


@lru_cache
def actor_layers(pose, blink=0, rest_hand=True):
    poses, palette = original_sprites()
    base = Image.new("RGBA", (36, 32))
    head = Image.new("RGBA", base.size)
    body_draw, head_draw = ImageDraw.Draw(base), ImageDraw.Draw(head)
    for y, row in enumerate(poses[pose][:25]):
        for x, key in enumerate(row):
            if key == ".":
                continue
            # 球、身子和头相邻，单独抠出脸，俯身时球仍留在背后。
            is_head = y < 16 or (16 <= y <= 19 and x >= (13, 14, 15, 15)[y-16])
            target = head_draw if is_head else body_draw
            if not rest_hand and not is_head and y >= 20 and key == "y":
                key = "b"
            if blink and 12 <= y <= 15 and (key == "w" or (key == "#" and x and row[x-1] == "w")):
                if blink == 2:
                    key = "#" if y == 14 else "y"
                elif y <= 13:
                    key = "y"
            target.point((x, y), fill=palette[key])
    base = base.resize((72, 64), Image.Resampling.NEAREST)
    head = head.resize((72, 64), Image.Resampling.NEAREST)
    wreath = ImageDraw.Draw(head)
    wreath.line([(22, 23), (24, 18), (29, 14), (34, 12), (41, 11)], fill="#725a37", width=2)
    for x, y in [(23, 19), (27, 15), (32, 12), (38, 10)]:
        wreath.polygon([(x, y+2), (x-2, y), (x-2, y-4), (x, y-4), (x+2, y)], fill="#85834a")
        wreath.line((x-1, y-3, x, y), fill="#c4af67")
        wreath.polygon([(x+1, y+2), (x+3, y-1), (x+6, y-2), (x+5, y+1), (x+2, y+3)], fill="#a89a53")
    return base, head


def sleeve(d, points, near):
    d.line(points, fill=EDGE, width=7, joint="curve")
    d.line(points, fill="#69506c" if near else "#57455c", width=5, joint="curve")
    d.line(points[-2:], fill="#856279" if near else "#685569", width=3)


def palm(d, xy, near=True):
    x, y = xy
    d.polygon([(x-2,y-2),(x+1,y-2),(x+3,y),(x+2,y+2),(x-1,y+2),(x-3,y)], fill=EDGE)
    d.rectangle((x-1, y-1, x+1, y+1), fill=SKIN if near else "#e6bd65")


def quill(d, nib, grip, end):
    nx, ny = nib
    gx, gy = grip
    ex, ey = end
    d.line([nib, grip, end], fill="#4b3b40", width=2)
    # 下半截留作握柄，羽片只长在手上方。
    dx, dy = ex-gx, ey-gy
    def feather_point(t, spread):
        length = math.hypot(dx, dy)
        return (round(gx+t*dx-spread*dy/length), round(gy+t*dy+spread*dx/length))
    d.polygon([feather_point(t,s) for t,s in
               ((.18,0),(.34,-2),(.54,-3),(.66,-3),(.82,-2),(1,0),
                (.78,2),(.58,3),(.50,2),(.42,3),(.25,1))], fill="#4f4648")
    d.polygon([feather_point(t,s) for t,s in
               ((.25,0),(.53,-2),(.69,-2),(.94,0),(.69,1),(.48,2))], fill="#e4d4b8")
    d.line([feather_point(.3,0),feather_point(.86,0)], fill="#b49b84")
    d.line((nx,ny,gx,gy), fill="#6b5140")
    d.point(nib, fill="#392f34")


def actor_body(im, origin, pose, head_offset, head_angle=0, blink=0, rest_hand=True):
    seated_legs(im)
    actor_upper(im, origin, pose, head_offset, head_angle, blink, rest_hand)


def seated_legs(im):
    d = ImageDraw.Draw(im)
    # 折膝坐在凳沿。前后两只鞋都落在脚踏上。
    d.polygon([(140, 100),(154, 101),(158, 106),(162, 108),(162, 117),(157, 119),
               (153, 117),(153, 111),(142, 110)], fill=EDGE)
    d.rectangle((155, 110, 159, 115), fill="#47424a")
    d.polygon([(137, 102),(150, 104),(154, 109),(151, 113),(150, 117),
               (145, 119),(140, 116),(144, 110),(137, 109)], fill=EDGE)
    d.polygon([(140, 105),(148, 106),(150, 110),(147, 114),(143, 114),
               (146, 110),(139, 108)], fill="#49434c")
    for x in (141, 154):
        d.rectangle((x, 115, x+6, 119), fill=EDGE)
        d.rectangle((x+1, 116, x+8, 118), fill="#49424a")
        d.line((x, 119, x+8, 119), fill=EDGE)


def actor_upper(im, origin, pose, head_offset, head_angle=0, blink=0, rest_hand=True):
    d = ImageDraw.Draw(im)
    ox, oy = origin
    base, _ = actor_layers(pose, blink, rest_hand)
    im.paste(base, origin, base)
    # 短披肩压在原有深色衣服上，保留背后的篮球和完整脸部。
    cloak = [(ox+28,oy+38),(ox+36,oy+38),(ox+43,oy+43),(ox+40,oy+51),
             (ox+29,oy+55),(ox+22,oy+51),(ox+27,oy+46)]
    d.polygon(cloak, fill=EDGE)
    d.polygon([(ox+29,oy+40),(ox+36,oy+40),(ox+40,oy+44),(ox+37,oy+50),
               (ox+28,oy+53),(ox+24,oy+51)], fill="#704c65")
    d.line([(ox+25,oy+51),(ox+29,oy+53),(ox+37,oy+50)], fill="#bc945c")
    d.line((ox+30,oy+42,ox+27,oy+49), fill="#936781")
    d.rectangle((ox+36,oy+40,ox+38,oy+42), fill=GOLD)
    place_head(im, origin, pose, head_offset, head_angle, blink, rest_hand)


def place_head(im, origin, pose, head_offset, head_angle, blink, rest_hand=False):
    ox, oy = origin
    _, head = actor_layers(pose, blink, rest_hand)
    if head_angle:
        head = head.rotate(head_angle, resample=Image.Resampling.NEAREST, center=(41,39))
    hxy = (ox+head_offset[0], oy+head_offset[1])
    im.paste(head, hxy, head)


def actor(im, action, contact):
    d = ImageDraw.Draw(im)
    leaning = action == "write"
    pressing = action == "press"
    origin = (111, 54) if action == "pause" else (113, 55) if pressing else (116, 56)
    ox, oy = origin
    head_offset = (0,-2) if action == "pause" else (1,0) if pressing else (3,1)
    actor_body(im, origin, 1 if action == "pause" else 2, head_offset, -10 if leaning else 0)
    if action == "pause":
        far_hand, grip, nib, end = (153,103),(171,91),(168,98),(180,73)
        far_arm, near_elbow = [(160,97),(157,102),far_hand], (157,102)
    elif pressing:
        far_hand, grip, nib, end = (177,94),(155,104),(162,101),(137,112)
        far_arm, near_elbow = [(161,97),(168,102),far_hand], (150,102)
    else:
        assert contact is not None
        nib = contact
        grip = (nib[0]-5,nib[1]-7)
        end = (grip[0]-6,grip[1]-20)
        far_hand = (171,103)
        far_arm, near_elbow = [(167,99),(169,102),far_hand], (172,106)
    sleeve(d, far_arm, False)
    palm(d, far_hand, False)
    sleeve(d, [(ox+43,oy+42),near_elbow,grip], True)
    quill(d, nib, grip, end)
    palm(d, grip)


def review_frames():
    cues = [s for s in subtitle_cues(29.60) if 22 <= s["start"] < 29.60]
    subtitles = SubtitleLayer(cues)
    shade = vignette()
    for t, filename, action, view in KEYS:
        im = room()
        d = ImageDraw.Draw(im)
        furniture(d)
        lamp_and_ink(im)
        contact = book(d, action)
        actor(im, action, contact)
        picture = im.crop(view).resize((OUT_W, OUT_H), Image.Resampling.NEAREST)
        rgb = (np.asarray(picture) * shade).astype(np.uint8)
        yield filename, Image.fromarray(subtitles.apply(rgb, t))


if __name__ == "__main__":
    OUTPUT.mkdir(exist_ok=True, parents=True)
    for name, frame in review_frames():
        frame.save(OUTPUT / name)
        print(OUTPUT / name)
