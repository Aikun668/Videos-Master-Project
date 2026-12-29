"""python -B scripts/shot3/render_3c.py 生成 3C 和接头短片。"""

from __future__ import annotations

import os
from pathlib import Path
import tempfile

import numpy as np

import scene_3c as shot
from scene_3c import b, medicine
import render_3b as previous
import render_2b as encode  # noqa: E402
import render_2c as joins  # noqa: E402
import sound_2b as sound  # noqa: E402
from sound_2c import drop_sound  # noqa: E402


SEGMENT = encode.previous.RENDER_ROOT / "分镜3" / "3C_药来了"
OUTPUT = SEGMENT / "视频预览" / "v01" / "分镜3C_药来了_v01.mp4"
SEAM = SEGMENT / "动作核对" / "v01" / "3B尾接3C_烛光进场.mp4"
SR = sound.SR
SAMPLES = round(shot.DURATION * SR)
OLD_FRAMES, NEW_FRAMES = 37, 72
OLD_SPAN = round(b.DURATION - (b.FRAMES - OLD_FRAMES) / shot.FPS, 2)


def slide_sound(duration, rate, seed):
    signal = sound.shared.grain(duration, rate, seed)
    return signal * sound.shared.env(len(signal), 0.025, 0.06)


def ripple_sound():
    dur = 0.19
    n = round(dur * SR)
    x = np.arange(n) / SR
    pitch = 410.0 + 128.0 * (1 - np.exp(-x / 0.035))
    signal = sound.shared.triangle(pitch, dur)
    return signal * sound.shared.env(n, 0.008, 0.043)


def audio_mix():
    voice = sound.narration(shot.START, SAMPLES)
    tone = sound.shared.tap
    ring = ripple_sound()
    events = [
        (shot.GLOW_IN + 3, slide_sound(0.32, 3500, 446), -27.0, -0.34),
        (medicine.SLIDE_IN + 4, slide_sound(0.55, 3550, 448), -23.0, -0.27),
        (medicine.TOUCH, tone(336), -17.0, -0.19),
        (medicine.TOUCH + 1, slide_sound(0.29, 5100, 451), -22.0, -0.13),
        (medicine.BOWL_STOP, tone(212), -24.0, -0.10),
        (medicine.DROPLET_END, drop_sound(), -19.0, -0.10),
        (medicine.RIPPLE_FIRST, ring, -23.0, -0.10),
        (medicine.RIPPLE_SECOND, ring, -23.0, -0.10),
    ]
    return sound.mix_events(voice, events)


def write_audio(path):
    sound.write_pcm(path, audio_mix()[0])


def subtitles():
    cues = [cue for cue in b.a.ancient.art.subtitle_cues(shot.END) if shot.START <= cue["start"] < shot.END]
    for cue in cues:
        cue["lines"] = ["".join(cue["lines"])]
    return cues


def verify_motion():
    if shot.camera(0) != b.camera(shot.LAST) or not np.array_equal(shot.stage(0), b.stage(shot.LAST)):
        raise ValueError("3C 首帧未接上 3B 的状态")
    if shot.GLOW_IN >= shot.RETREAT or shot.CLEAR >= medicine.SLIDE_IN:
        raise ValueError("烛光、退影和陶碗入场的顺序错误")
    shadow = np.asarray(b.shadow_layer(b.SWEEP_OUT)) > 0
    lit = np.asarray(shot.light_front(shot.RETREAT)) > 0.01
    if not np.any(shadow & lit):
        raise ValueError("影子开始退时烛光尚未扫到它")
    if shot.GLOW_BACK <= medicine.BOWL_STOP:
        raise ValueError("陶碗未停稳时烛光已经开始收回")
    impact = medicine.splash_point(medicine.center_at(medicine.REST_X))
    if (
        medicine.falling(medicine.DROPLET_END) != impact
        or medicine.falling(medicine.DROPLET_END - 1)[1] >= impact[1]
    ):
        raise ValueError("液滴没有正常落进碗中")
    return medicine.check_collision() | {"烛光起帧": shot.GLOW_IN + 1, "影子起退帧": shot.RETREAT + 1}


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
            before_duration=b.DURATION,
            start_frame=b.FRAMES - OLD_FRAMES,
            end_frame=b.FRAMES,
            after_frames=NEW_FRAMES,
        )
        encode.verify(seam, OLD_FRAMES + NEW_FRAMES, OLD_SPAN + NEW_FRAMES / shot.FPS)
        os.replace(movie, OUTPUT)
        os.replace(seam, SEAM)
    return OUTPUT, SEAM


if __name__ == "__main__":
    for path in build():
        print(path)
