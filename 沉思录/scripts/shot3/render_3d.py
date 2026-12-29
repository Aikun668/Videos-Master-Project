"""python -B scripts/shot3/render_3d.py 生成 3D 成片与 3C 接头短片。"""

from __future__ import annotations

import math
import os
from pathlib import Path
import tempfile

import numpy as np
from PIL import Image, ImageChops

import scene_3d as shot
from scene_3d import c, grip, slip
import render_3c as previous
import render_2b as encode  # noqa: E402
import render_2c as joins  # noqa: E402
import sound_2b as sound  # noqa: E402
from sound_2c import drop_sound  # noqa: E402


SEGMENT = encode.previous.RENDER_ROOT / "分镜3" / "3D_疗愈"
OUTPUT = SEGMENT / "视频预览" / "v01" / "分镜3D_疗愈_v01.mp4"
SEAM = SEGMENT / "动作核对" / "v01" / "3C尾接3D_台灯转暖.mp4"
SR = sound.SR
SAMPLES = round(shot.DURATION * SR)
OLD_FRAMES, NEW_FRAMES = 37, 72
OLD_SPAN = round(c.DURATION - (c.FRAMES - OLD_FRAMES) / shot.FPS, 2)


def damp(duration, pitch, seed):
    n = round(duration * SR)
    frequencies = np.linspace(pitch, pitch * 0.64, n)
    wet = 0.67 * sound.shared.grain(duration, 3550, seed) + 0.33 * sound.shared.triangle(
        frequencies, duration
    )
    return wet * sound.shared.env(n, 0.014, 0.039)


def audio_mix():
    voice = sound.narration(shot.START, SAMPLES)
    tone = sound.shared.tap
    events = (
        (shot.LAMP_CENTER, tone(215), -27.0, 0.25),
        (grip.GRASP, damp(0.18, 220.0, 509), -24.0, -0.13),
        (grip.LIFT, damp(0.21, 310.0, 518), -25.0, -0.11),
        (grip.SPLASH, drop_sound(), -18.0, -0.13),
        (grip.COVER, damp(0.24, 148.0, 526), -22.0, 0.0),
        (grip.WITHDRAW + 3, damp(0.20, 192.0, 533), -24.0, 0.0),
        (grip.PUT_DOWN, damp(0.17, 265.0, 534), -23.0, -0.14),
    )
    return sound.mix_events(voice, events)


def write_audio(path):
    sound.write_pcm(path, audio_mix()[0])


def subtitles():
    cues = [
        cue for cue in c.b.a.ancient.art.subtitle_cues(shot.END) if shot.START <= cue["start"] < shot.END
    ]
    lines = (
        "智慧和原则从来不是用来惩罚你的，而是用来疗愈你的",
        "就像眼睛疼了，你会主动去找药敷上",
        "因为敷完之后眼睛会觉得清凉、舒服、能重新看清东西",
    )
    for cue, line in zip(cues, lines, strict=True):
        cue["lines"] = [line]
    return cues


def verify_motion():
    if shot.camera(0) != c.camera(shot.LAST) or not np.array_equal(shot.stage(0), c.stage(shot.LAST)):
        raise ValueError("3D 机位和开头没有继承 3C 结尾")
    short = math.hypot(*grip.FOREARM)
    if short > 19.25:
        raise ValueError("握海绵的前臂超过短袖长度")
    if not grip.GRASP < grip.LIFT < grip.RAISED <= grip.APPROACH < grip.COVER:
        raise ValueError("抓、抬、贴向镜头的顺序错误")
    hand, sponge, thumb = grip.originals()
    if (
        not ImageChops.multiply(hand.getchannel("A"), sponge.getchannel("A")).getbbox()
        or not ImageChops.multiply(thumb.getchannel("A"), sponge.getchannel("A")).getbbox()
    ):
        raise ValueError("拇指和手掌没有扣住海绵边")
    if any(grip.pose(f).center != grip.REST for f in range(grip.GRASP, grip.LIFT + 1)):
        raise ValueError("指腹刚接触时海绵已经离开陶沿")
    if any(grip.pose(f).center != grip.REST for f in range(grip.PUT_DOWN, grip.RELEASE + 1)):
        raise ValueError("海绵还在移动时手指已经松开")
    for frame in (grip.COVER, grip.WITHDRAW):
        lens = Image.new("RGBA", slip.SIZE)
        surface, box, density = grip.pores()
        grip.blit(lens, surface, box, grip.pose(frame), density)
        view = tuple(v * slip.S for v in shot.camera(frame))
        alpha = lens.getchannel("A").resize((640, 360), Image.Resampling.NEAREST, box=view)
        if alpha.getextrema() != (255, 255):
            raise ValueError(f"海绵敷上时镜头边缘露空 {frame}")
    if not grip.BACK < shot.RECOVER_START < shot.SHARP < shot.ORNAMENT_START:
        raise ValueError("退开海绵、清晰和照回小克的先后颠倒")
    if shot.blur_level(shot.SHARP) != 0.0 or shot.light_state(shot.SHARP)[-1] != 0.0:
        raise ValueError("画面清晰前光已落回小克")
    if shot.light_state(shot.FRAMES - 1)[-1] < 0.99:
        raise ValueError("结尾小克还在阴影中")
    return {
        "前臂长度": round(short, 2),
        "捏稳帧": grip.GRASP,
        "提起起帧": grip.LIFT + 1,
        "敷上帧": grip.COVER,
        "落回碗沿": grip.PUT_DOWN,
        "完全清晰帧": shot.SHARP,
        "暖光转向小克": shot.ORNAMENT_START,
    }


def build():
    print(verify_motion(), flush=True)
    for dest in (OUTPUT, SEAM):
        dest.parent.mkdir(parents=True, exist_ok=True)
    cache = SEGMENT / "过程文件" / "临时渲染"
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="v01_", dir=cache) as folder:
        temp = Path(folder)
        comp = encode.Compositor(shot.stage, shot.camera, shot.START, shot.END, subtitles())
        movie = encode.render_movie(
            temp,
            preceding=previous.OUTPUT,
            preceding_frame=shot.LAST,
            frames=shot.FRAMES,
            duration=shot.DURATION,
            compositor=comp,
            audio_writer=write_audio,
        )
        encode.verify(movie, shot.FRAMES, shot.DURATION)
        seam = temp / "seam.mp4"
        joins.join(
            movie,
            seam,
            before=previous.OUTPUT,
            before_duration=c.DURATION,
            start_frame=c.FRAMES - OLD_FRAMES,
            end_frame=c.FRAMES,
            after_frames=NEW_FRAMES,
        )
        encode.verify(seam, OLD_FRAMES + NEW_FRAMES, OLD_SPAN + NEW_FRAMES / shot.FPS)
        os.replace(movie, OUTPUT)
        os.replace(seam, SEAM)
    return OUTPUT, SEAM


if __name__ == "__main__":
    for path in build():
        print(path)
