"""python -B scripts/shot4/render_4b.py 出 4B 和 4A 接头短片。"""

import os
from pathlib import Path
import tempfile

import scene_4b as shot
import render_4a as previous
import render_2b as render
import render_2c as joins
import sound_2b as sound


SEGMENT = previous.SEGMENT.parent / "4B_本源"
OUTPUT = SEGMENT / "视频预览" / "v01" / "分镜4B_本源_v01.mp4"
SEAM = SEGMENT / "动作核对" / "v01" / "4A尾接4B_拉开见暖窗.mp4"
SAMPLES = round(shot.DURATION * sound.SR)
OLD_FRAMES, NEW_FRAMES = 36, 108
OLD_SPAN = previous.shot.DURATION - (previous.shot.FRAMES - OLD_FRAMES) / shot.FPS


def audio_mix():
    voice = sound.narration(shot.START, SAMPLES)
    tap = sound.shared.tap
    events = tuple(
        (frame, tap(pitch), -27.0, 0.20)
        for frame, pitch in zip(shot.PANE_ON, (440, 523, 587, 659), strict=True)
    )
    return sound.mix_events(voice, events)


def write_audio(path):
    sound.write_pcm(path, audio_mix()[0])


def subtitles():
    cues = [cue for cue in render.art.subtitle_cues(shot.END) if shot.START <= cue["start"] < shot.END]
    lines = (
        "这也是为什么它前面会说，要热爱你的本源",
        "这里的本源，指的是你原本想成为的那种理性、清醒、良善的状态",
        "失败了、走偏了，一点都不丢人",
    )
    for cue, line in zip(cues, lines, strict=True):
        cue["lines"] = [line]
    return cues


def build():
    for destination in (OUTPUT, SEAM):
        destination.parent.mkdir(parents=True, exist_ok=True)
    cache = SEGMENT / "过程文件" / "临时渲染"
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="v01_", dir=cache) as folder:
        temp = Path(folder)
        compositor = render.Compositor(shot.stage, shot.camera, shot.START, shot.END, subtitles())
        print("渲染 4B，全片 02:11.04–02:22.40", flush=True)
        movie = render.render_movie(
            temp,
            preceding=previous.OUTPUT,
            preceding_frame=shot.LAST,
            frames=shot.FRAMES,
            duration=shot.DURATION,
            compositor=compositor,
            audio_writer=write_audio,
        )
        render.verify(movie, shot.FRAMES, shot.DURATION)
        seam = temp / "seam.mp4"
        joins.join(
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
