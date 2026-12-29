"""python -B scripts/shot4/render_4d.py 出镜头 4D 和 4C 接头。"""

import os
from pathlib import Path
import tempfile

from scipy.signal import butter, sosfilt

import render_4c_v02 as previous
import scene_4d as shot


base = previous.v01.base
SEGMENT = base.SEGMENT.parent / "4D_接回来"
OUTPUT = SEGMENT / "视频预览" / "v01" / "分镜4D_接回来_v01.mp4"
SEAM = SEGMENT / "动作核对" / "v01" / "4C尾接4D_接手与站稳.mp4"
OLD_FRAMES, NEW_FRAMES = 36, shot.FRAMES - 1
OLD_SPAN = previous.shot.DURATION - (previous.shot.FRAMES - OLD_FRAMES) / shot.FPS


def subtitles():
    cues = [cue for cue in base.render.art.subtitle_cues(shot.END) if shot.START <= cue["start"] < shot.END]
    lines = (
        ["允许自己偶尔搞砸", "然后心平气和地把自己接回来"],
        ["这大概才是成年人最温柔", "也最持久的自律"],
    )
    for cue, text in zip(cues, lines, strict=True):
        cue["lines"] = text
    return cues


def write_audio(path):
    sound = base.sound
    samples = round(shot.DURATION * sound.SR)
    voice = sound.narration(shot.START, samples)
    duration = (samples - round(shot.PULL * sound.SR / shot.FPS)) / sound.SR
    noise = sound.shared.grain(duration, 2600, 73)
    low_band = butter(2, 790, fs=sound.SR, output="sos")
    breeze = sosfilt(low_band, noise) * sound.shared.env(len(noise), 0.88, 0.52)
    atmosphere = [(shot.PULL, breeze, -33.0, 0.12)]
    sound.write_pcm(path, sound.mix_events(voice, atmosphere)[0])


def compositor():
    return base.render.Compositor(shot.stage, shot.camera, shot.START, shot.END, subtitles())


def build():
    render = base.render
    for dest in (OUTPUT, SEAM):
        dest.parent.mkdir(parents=True, exist_ok=True)
    cache = SEGMENT / "过程文件" / "临时渲染"
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="v01_", dir=cache) as folder:
        temp = Path(folder)
        print("渲染 4D v01，全片 02:33.68–02:41.40", flush=True)
        movie = render.render_movie(
            temp,
            preceding=previous.OUTPUT,
            preceding_frame=previous.shot.FRAMES - 1,
            frames=shot.FRAMES,
            duration=shot.DURATION,
            compositor=compositor(),
            audio_writer=write_audio,
        )
        render.verify(movie, shot.FRAMES, shot.DURATION)
        seam = temp / "seam.mp4"
        base.joins.join(
            movie,
            seam,
            before=previous.OUTPUT,
            before_duration=previous.shot.DURATION,
            start_frame=previous.shot.FRAMES - OLD_FRAMES,
            end_frame=previous.shot.FRAMES,
            after_frames=NEW_FRAMES,
        )
        render.verify(seam, OLD_FRAMES + NEW_FRAMES, OLD_SPAN + NEW_FRAMES / shot.FPS)
        os.replace(movie, OUTPUT)
        os.replace(seam, SEAM)
    return OUTPUT, SEAM


if __name__ == "__main__":
    for path in build():
        print(path)
