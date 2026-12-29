"""python -B scripts/shot3/render_3b.py 生成 3B 正片与 3A→3B 原速接头。"""

from __future__ import annotations

import math
import os
from pathlib import Path
import tempfile

import numpy as np
from PIL import ImageChops

import scene_3b as shot
from scene_3b import action, a, slip
import render_3a as previous
import render_2b as encode  # noqa: E402
import render_2c as joins  # noqa: E402
import sound_2b as sound  # noqa: E402


SEGMENT = encode.previous.RENDER_ROOT / "分镜3" / "3B_监工的后果"
OUTPUT = SEGMENT / "视频预览" / "v01" / "分镜3B_监工的后果_v01.mp4"
SEAM = SEGMENT / "动作核对" / "v01" / "3A尾接3B_叉影与鞭影.mp4"
SR = sound.SR
SAMPLES = round(shot.DURATION * SR)
OLD_FRAMES, NEW_FRAMES = 38, 72
OLD_SPAN = round(a.DURATION - (a.FRAMES - OLD_FRAMES) / shot.FPS, 2)


def nib_scratch(start, stop, seed):
    duration = (stop - start + 1) / shot.FPS
    noise = sound.shared.grain(duration, 5800, seed)
    n = len(noise)
    return (
        noise * sound.shared.env(n, 0.018, 0.038) * (0.83 + 0.17 * np.sin(np.linspace(0, 14 * math.pi, n)))
    )


def brush():
    duration = 0.164
    n = round(SR * duration)
    pitch = np.linspace(390.0, 190.0, n)
    air = sound.shared.grain(duration, 4700, 401)
    return (0.93 * air + 0.14 * sound.shared.triangle(pitch, duration)) * sound.shared.env(n, 0.016, 0.037)


def audio_mix():
    voice = sound.narration(shot.START, SAMPLES)
    tone = sound.shared.tap
    events = [
        (action.CHECK_START, nib_scratch(action.CHECK_START, action.CHECK_END, 378), -20.0, -0.02),
        (action.X1_START, nib_scratch(action.X1_START, action.X1_END, 381), -20.0, -0.03),
        (action.X2_START, nib_scratch(action.X2_START, action.X2_END, 383), -20.0, -0.04),
        (shot.SNAP_TOUCH - 2, brush(), -17.0, -0.18),
        (action.PARK, tone(456), -20.0, -0.10),
        (action.FLIP, sound.shared.rustle(), -17.0, 0.02),
        (action.FLAT, tone(194), -23.0, 0.02),
        (shot.LAMP_AWAY + 5, tone(325), -24.0, 0.21),
        (shot.SWEEP_IN + 12, brush(), -25.0, -0.06),
    ]
    return sound.mix_events(voice, events)


def write_audio(path):
    sound.write_pcm(path, audio_mix()[0])


def subtitles():
    cues = [cue for cue in a.ancient.art.subtitle_cues(shot.END) if shot.START <= cue["start"] < shot.END]
    lines = (
        "一旦你把原则当成了监工",
        "它就变成了悬在头顶的鞭子，做得好你不敢松懈",
        "一旦失误，你第一反应不是调整，而是羞耻和逃避",
        "久而久之，你甚至会本能地讨厌那些原本很好的习惯",
        "因为每次想起它们都伴随着被审判的痛苦",
    )
    for cue, line in zip(cues, lines, strict=True):
        cue["lines"] = [line]
    return cues


def verify_motion():
    if shot.camera(0) != a.camera(shot.PREVIOUS_FRAME) or not np.array_equal(
        shot.stage(0), a.stage(shot.PREVIOUS_FRAME)
    ):
        raise ValueError("3B 首帧没有继承 3A 的机位和像素图层")
    base = a.original_sheet().getchannel("A")
    for f in range(action.CHECK_START, action.X2_END + 1):
        contact = action.nib_on_paper(f)
        if contact is not None:
            tip, grip, tail = action.pen_pose(f)
            if tip != contact or not base.getpixel(slip.xy(contact)):
                raise ValueError(f"墨迹落在笔尖或纸外 {f}")
            if (
                abs(math.dist(tip, grip) - action.GRIP_LENGTH) > 1e-6
                or abs(math.dist(tip, tail) - action.PEN_LENGTH) > 1e-6
            ):
                raise ValueError(f"笔身长度漂移 {f}")
    for f in range(action.GRAB, action.OPEN_FINGERS + 1):
        if action.fingertips(f) != action.pinched(f):
            raise ValueError(f"指腹未抓在纸边 {f}")
        _, skin = action.hands(f, shot.camera(f)[3])
        if not ImageChops.multiply(skin.getchannel("A"), action.paper_layer(f).getchannel("A")).getbbox():
            raise ValueError(f"指腹与抬起的纸面之间出现空隙 {f}")
    if action.GRAB >= action.FLIP or action.OPEN_FINGERS <= action.FLAT:
        raise ValueError("翻纸的接触顺序出错")
    if action.paper_layer(action.FLAT).tobytes() != action.paper_layer(shot.FRAMES - 1).tobytes():
        raise ValueError("松手后的清单仍在移动")
    limits = list(range(action.PEN_IN, action.OUT))
    reach = max(shot.camera(f)[3] - action.fingertips(f)[1] for f in limits)
    if reach > 20.0:
        raise ValueError(f"前臂露出过长 {reach:.3f} 个场景像素")
    if any(shot.cross_alpha(f) > 0 and shot.hang_amount(f) > 0 for f in range(shot.HANG_READY + 1)):
        raise ValueError("叉影与鞭影在接头处同时出现")
    for f in range(action.PEN_IN, action.X2_END + 1):
        if ImageChops.multiply(shot.shadow_layer(f), base).getbbox():
            raise ValueError(f"写字时的悬垂影子遮住清单 {f}")
    snap_hits = 0
    for f in range(shot.SNAP_OUT, shot.SNAP_BACK + 1):
        shadow = shot.shadow_layer(f)
        _, skin = action.hands(f, shot.camera(f)[3])
        if ImageChops.multiply(shadow, skin.getchannel("A")).getbbox():
            raise ValueError(f"扫过纸面的影子碰到手 {f}")
        snap_hits += bool(ImageChops.multiply(shadow, base).getbbox())
    if not snap_hits:
        raise ValueError("影子没有扫过清单")
    return {
        "成片帧数": shot.FRAMES,
        "入画前臂最大长度": round(reach, 2),
        "打勾起帧": action.CHECK_START,
        "按住纸边": action.GRAB,
        "翻面落稳": action.FLAT,
        "松手": action.OPEN_FINGERS,
        "扫纸面帧数": snap_hits,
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
            preceding_frame=shot.PREVIOUS_FRAME,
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
            before_duration=a.DURATION,
            start_frame=a.FRAMES - OLD_FRAMES,
            end_frame=a.FRAMES,
            after_frames=NEW_FRAMES,
        )
        encode.verify(seam, OLD_FRAMES + NEW_FRAMES, OLD_SPAN + NEW_FRAMES / shot.FPS)
        os.replace(movie, OUTPUT)
        os.replace(seam, SEAM)
    return OUTPUT, SEAM


if __name__ == "__main__":
    for path in build():
        print(path)
