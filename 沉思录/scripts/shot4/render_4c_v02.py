"""python -B scripts/shot4/render_4c_v02.py 出 4C v02 和原速接头。"""

import os
from pathlib import Path
import tempfile

import render_4c as v01
import scene_4c_v02 as shot


OUTPUT = v01.SEGMENT / "视频预览" / "v02" / "分镜4C_像回家一样_v02.mp4"
SEAM = v01.SEGMENT / "动作核对" / "v02" / "4B尾接4C_走近递手.mp4"
NEW_FRAMES = shot.FRAMES - 3


def write_audio(path):
    sound = v01.base.sound
    voice = sound.narration(shot.START, round(shot.DURATION * sound.SR))
    tap = sound.shared.tap
    left, right = tap(154), tap(173)
    steps = [(shot.WALK_IN, right, -28.0, 0.18)]
    steps.extend(
        (frame, (left, right)[index % 2], -34.0, 0.14)
        for index, frame in enumerate(shot.LANDINGS)
    )
    sound.write_pcm(path, sound.mix_events(voice, steps)[0])


def compositor():
    return v01.base.render.Compositor(shot.stage, shot.camera, shot.START, shot.END, v01.subtitles())


def build():
    render = v01.base.render
    for dest in (OUTPUT, SEAM):
        dest.parent.mkdir(parents=True, exist_ok=True)
    cache = v01.SEGMENT / "过程文件" / "临时渲染"
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="v02_", dir=cache) as folder:
        temp = Path(folder)
        print("渲染 4C v02，全片 02:22.40–02:33.68", flush=True)
        movie = render.render_movie(
            temp,
            preceding=v01.previous.OUTPUT,
            preceding_frame=v01.previous.shot.FRAMES - 1,
            frames=shot.FRAMES,
            duration=shot.DURATION,
            compositor=compositor(),
            audio_writer=write_audio,
        )
        render.verify(movie, shot.FRAMES, shot.DURATION)
        seam = temp / "seam.mp4"
        v01.base.joins.join(
            movie,
            seam,
            before=v01.previous.OUTPUT,
            before_duration=v01.previous.shot.DURATION,
            start_frame=v01.previous.shot.FRAMES - v01.OLD_FRAMES,
            end_frame=v01.previous.shot.FRAMES,
            after_frames=NEW_FRAMES,
        )
        render.verify(seam, v01.OLD_FRAMES + NEW_FRAMES, v01.OLD_SPAN + NEW_FRAMES / shot.FPS)
        os.replace(movie, OUTPUT)
        os.replace(seam, SEAM)
    return OUTPUT, SEAM


if __name__ == "__main__":
    for path in build():
        print(path)
