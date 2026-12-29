"""python -B scripts/shot4/render_4c.py 出 4C 原速预览和接头。"""

import os
from pathlib import Path
import tempfile

import render_4b as base
import render_4b_v03 as previous
import scene_4c as shot


SEGMENT = base.SEGMENT.parent / "4C_像回家一样"
OUTPUT = SEGMENT / "视频预览" / "v01" / "分镜4C_像回家一样_v01.mp4"
SEAM = SEGMENT / "动作核对" / "v01" / "4B尾接4C_走近停稳.mp4"
OLD_FRAMES = 36
NEW_FRAMES = shot.FRAMES - 6
OLD_SPAN = previous.shot.DURATION - (previous.shot.FRAMES - OLD_FRAMES) / shot.FPS


def subtitles():
    cues = [cue for cue in base.render.art.subtitle_cues(shot.END) if shot.START <= cue["start"] < shot.END]
    lines = (
        ["重要的是，当你准备重新开始的时候"],
        ["别带着“完了，又得逼自己了”的怨气"],
        ["而是像散步走远了想回家一样", "发自内心地喜欢那个真实的自己"],
    )
    for cue, text in zip(cues, lines, strict=True):
        cue["lines"] = text
    return cues


def write_audio(path):
    sound = base.sound
    voice = sound.narration(shot.START, round(shot.DURATION * sound.SR))
    tap = sound.shared.tap
    left, right = tap(154), tap(173)
    steps = [
        (frame, (left, right)[index % 2], -34.0 if index else -38.0, 0.16)
        for index, frame in enumerate(shot.LANDINGS)
    ]
    sound.write_pcm(path, sound.mix_events(voice, steps)[0])


def compositor():
    return base.render.Compositor(shot.stage, shot.camera, shot.START, shot.END, subtitles())


def build():
    for dest in (OUTPUT, SEAM):
        dest.parent.mkdir(parents=True, exist_ok=True)
    cache = SEGMENT / "过程文件" / "临时渲染"
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="v01_", dir=cache) as folder:
        temp = Path(folder)
        print("渲染 4C v01，全片 02:22.40–02:33.68", flush=True)
        movie = base.render.render_movie(
            temp,
            preceding=previous.OUTPUT,
            preceding_frame=previous.shot.FRAMES - 1,
            frames=shot.FRAMES,
            duration=shot.DURATION,
            compositor=compositor(),
            audio_writer=write_audio,
        )
        base.render.verify(movie, shot.FRAMES, shot.DURATION)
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
        base.render.verify(seam, OLD_FRAMES + NEW_FRAMES, OLD_SPAN + NEW_FRAMES / shot.FPS)
        os.replace(movie, OUTPUT)
        os.replace(seam, SEAM)
    return OUTPUT, SEAM


if __name__ == "__main__":
    for path in build():
        print(path)
