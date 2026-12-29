"""python -B scripts/shot2/render_2d.py：2D 和 C 尾接 D 头的原速核对片。"""

from __future__ import annotations

import os
from pathlib import Path
import tempfile
import numpy as np
from PIL import Image

import render_2b as render
import render_2c as preceding
import scene_2d as scene
from scene_2d import c, med, slip
import sound_2b as sound

SEGMENT = render.previous.RENDER_ROOT / "分镜2" / "2D_提出疑问"
OUTPUT = SEGMENT / "视频预览" / "v01" / "分镜2D_提出疑问_v01.mp4"
SEAM = SEGMENT / "动作核对" / "v01" / "2C尾接2D_放回海绵.mp4"
DURATION = round(scene.END - scene.START, 2)


def mix():
    sr = sound.SR
    grain = sound.shared.grain(0.095, 3100, 288)
    press = grain * sound.shared.env(len(grain), 0.009, 0.02) + 0.14 * sound.shared.triangle(
        192, 0.095
    ) * sound.shared.env(len(grain), 0.005, 0.025)
    events = [
        (scene.TOUCH, press, -22.0, -0.14),
        (scene.ASK1, sound.shared.tap(567), -23.0, -0.28),
        (scene.ASK2, sound.shared.tap(720), -23.0, -0.12),
        (scene.FLIP, sound.shared.rustle(), -17.0, 0.16),
        (scene.LAND, sound.shared.tap(275), -23.0, 0.16),
    ]
    return sound.mix_events(sound.narration(scene.START, round(DURATION * sr)), events)[0]


def write_mix(path):
    sound.write_pcm(path, mix())


def check_motion():
    if not np.array_equal(scene.stage(0), c.stage(scene.LAST)):
        raise ValueError("C 末帧的场景没有完整传入 D")
    peak = 0.0
    for f in range(scene.FRAMES):
        a = scene.actor(f)
        for near, target in ((True, scene.wrist(f)), (False, scene.far(f))):
            _, origin, grip = c.hands.sleeve(a, target, near=near)
            palm = tuple((v - o) // 2 - 1 for v, o in zip(grip, origin))
            length = c.hands.ip.arm_length(
                (c.hands.ip.W - 1 - (20 if near else 22), 20), (c.hands.ip.W - 2 - palm[0], palm[1])
            )
            peak = max(peak, length)
        sx, sy = scene.sponge(f)
        bottom = sy + scene.BASE_THICKNESS * (1 - 0.11 * scene.pressure(f))
        if (f < scene.TOUCH and bottom >= scene.RIM_Y) or (
            f >= scene.TOUCH and abs(bottom - scene.RIM_Y) > 1e-6
        ):
            raise ValueError(f"海绵底面没有正确接触陶沿 {f}")
        if f >= scene.SETTLE and scene.sponge(f) != scene.sponge(scene.SETTLE):
            raise ValueError(f"松手后海绵滑动 {f}")
        if f <= scene.CLEAR:
            prop = med.sponge_and_liquid(
                scene.LAST, center=(sx, sy), pressure=scene.pressure(f)
            ).getchannel("A")
            _, _, (gx, gy) = c.hands.sleeve(a, scene.wrist(f), near=True)
            contact = prop.crop(
                ((gx - 2) * slip.S, (gy - 2) * slip.S, (gx + 2) * slip.S, (gy + 2) * slip.S)
            ).getbbox()
            if (f <= scene.RELEASE and not contact) or (f >= 32 and contact):
                raise ValueError(f"手掌与海绵的遮挡错误 {f}")
            face = Image.new("L", (320, 180))
            head = c.art.actor_layers(a.view, a.blink, False)[1].rotate(
                round(a.head_angle), c.b.NEAREST, center=(41, 39)
            )
            face.paste(
                head.getchannel("A"),
                tuple(v + u for v, u in zip(c.book.px(a.origin), c.book.px(a.head_shift))),
            )
            if np.any((np.asarray(face.resize(slip.SIZE, c.b.NEAREST)) > 0) & (np.asarray(prop) > 0)):
                raise ValueError(f"海绵遮住人物的脸 {f}")
        bounds = scene.camera(f)
        if f >= scene.FLIP:
            for u, v in ((0, 0), (slip.W, 0), (slip.W, slip.H), (0, slip.H)):
                x, y = scene.card(f).point(u, v)
                if not (bounds[0] <= x <= bounds[2] and bounds[1] <= y <= bounds[3]):
                    raise ValueError(f"清单翻页出画 {f}")
    return {
        "帧数": scene.FRAMES,
        "最大臂长": round(peak, 3),
        "标准": round(c.hands.HOLD_REACH, 3),
        "落稳": scene.SETTLE,
        "松手": scene.RELEASE,
    }


def build():
    print(check_motion(), flush=True)
    cues = [cue for cue in c.art.subtitle_cues(scene.END) if scene.START <= cue["start"] < scene.END]
    for cue in cues:
        if "".join(cue["lines"]) == "其实这恰恰戳中了我们自律焦虑的病根":
            cue["lines"] = ["其实这恰恰戳中了", "我们自律焦虑的病根"]
    compositor = render.Compositor(scene.stage, scene.camera, scene.START, scene.END, cues)
    for dest in (SEAM, OUTPUT):
        dest.parent.mkdir(parents=True, exist_ok=True)
    cache = SEGMENT / "过程文件" / "临时渲染"
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache, prefix="v01_") as folder:
        temp = Path(folder)
        movie = render.render_movie(
            temp,
            preceding=preceding.OUTPUT,
            preceding_frame=scene.LAST,
            frames=scene.FRAMES,
            duration=DURATION,
            compositor=compositor,
            audio_writer=write_mix,
        )
        render.verify(movie, scene.FRAMES, DURATION)
        seam = temp / "join.mp4"
        preceding.join(
            movie,
            seam,
            before=preceding.OUTPUT,
            before_duration=preceding.DURATION,
            start_frame=300,
            end_frame=c.FRAMES,
            after_frames=60,
        )
        render.verify(seam, 101, 3.36)
        os.replace(movie, OUTPUT)
        os.replace(seam, SEAM)
    return OUTPUT, SEAM


if __name__ == "__main__":
    for file in build():
        print(file)
