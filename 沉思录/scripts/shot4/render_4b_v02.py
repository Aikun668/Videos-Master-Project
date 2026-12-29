"""python -B scripts/shot4/render_4b_v02.py 出 4B v02 和原速接头短片。"""

import os
from pathlib import Path
import tempfile

import numpy as np

import render_4b as v01
import scene_4b_v02 as shot


OUTPUT = v01.SEGMENT / "视频预览" / "v02" / "分镜4B_本源_v02.mp4"
SEAM = v01.SEGMENT / "动作核对" / "v02" / "4A尾接4B_积木回忆.mp4"


def write_voice(path):
    voice = v01.sound.narration(shot.START, v01.SAMPLES)
    v01.sound.write_pcm(path, np.repeat(voice[:, None], 2, axis=1))


def compositor():
    return v01.render.Compositor(shot.stage, shot.camera, shot.START, shot.END, v01.subtitles())


def build():
    for destination in (OUTPUT, SEAM):
        destination.parent.mkdir(parents=True, exist_ok=True)
    cache = v01.SEGMENT / "过程文件" / "临时渲染"
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="v02_", dir=cache) as folder:
        temp = Path(folder)
        print("渲染 4B v02，全片 02:11.04–02:22.40", flush=True)
        movie = v01.render.render_movie(
            temp,
            preceding=v01.previous.OUTPUT,
            preceding_frame=shot.LAST,
            frames=shot.FRAMES,
            duration=shot.DURATION,
            compositor=compositor(),
            audio_writer=write_voice,
        )
        v01.render.verify(movie, shot.FRAMES, shot.DURATION)
        seam = temp / "seam.mp4"
        v01.joins.join(
            movie,
            seam,
            before=v01.previous.OUTPUT,
            before_duration=v01.previous.shot.DURATION,
            start_frame=v01.previous.shot.FRAMES - v01.OLD_FRAMES,
            end_frame=v01.previous.shot.FRAMES,
            after_frames=v01.NEW_FRAMES,
        )
        v01.render.verify(seam, v01.OLD_FRAMES + v01.NEW_FRAMES, v01.OLD_SPAN + v01.NEW_FRAMES / shot.FPS)
        os.replace(movie, OUTPUT)
        os.replace(seam, SEAM)
    return OUTPUT, SEAM


if __name__ == "__main__":
    for path in build():
        print(path)
