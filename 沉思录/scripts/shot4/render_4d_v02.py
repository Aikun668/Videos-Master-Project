"""python -B scripts/shot4/render_4d_v02.py 出 4D v02 和 4C 原速接头。"""

from functools import partial
import os
from pathlib import Path
import tempfile

from scipy.signal import butter, sosfilt

import render_4d as v01
import scene_4d_v02 as shot


base, previous = v01.base, v01.previous
OUTPUT = v01.SEGMENT / "视频预览" / "v02" / "分镜4D_接回来_v02.mp4"
SEAM = v01.SEGMENT / "动作核对" / "v02" / "4C尾接4D_扶起后走向夕阳.mp4"


def write_audio(path, *, scene=shot):
    sound = base.sound
    samples = round(scene.DURATION * sound.SR)
    voice = sound.narration(scene.START, samples)
    cut_sample = round(scene.CUT * sound.SR / scene.FPS)
    remaining = (samples - cut_sample) / sound.SR
    air = sound.shared.grain(remaining, 2600, 73)
    low_pass = butter(2, 790, fs=sound.SR, output="sos")
    breeze = sosfilt(low_pass, air) * sound.shared.env(len(air), .48, .4)
    stereo, _, _ = sound.mix_events(voice, [(scene.CUT, breeze, -34.0, .13)])
    sound.write_pcm(path, stereo)


def build(scene=shot, *, output=OUTPUT, seam_output=SEAM):
    renderer = base.render
    for destination in (output, seam_output):
        destination.parent.mkdir(parents=True, exist_ok=True)
    cache = v01.SEGMENT / "过程文件" / "临时渲染"
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f"{output.parent.name}_", dir=cache) as folder:
        temp = Path(folder)
        print(f"渲染 {output.stem}，扶起后切右后方的夕阳大道", flush=True)
        movie = renderer.render_movie(
            temp,
            preceding=previous.OUTPUT,
            preceding_frame=previous.shot.FRAMES - 1,
            frames=scene.FRAMES,
            duration=scene.DURATION,
            compositor=renderer.Compositor(scene.stage, scene.camera, scene.START, scene.END, v01.subtitles()),
            audio_writer=partial(write_audio, scene=scene),
        )
        renderer.verify(movie, scene.FRAMES, scene.DURATION)
        seam = temp / "seam.mp4"
        old_frames, new_frames = v01.OLD_FRAMES, scene.FRAMES - 1
        base.joins.join(
            movie,
            seam,
            before=previous.OUTPUT,
            before_duration=previous.shot.DURATION,
            start_frame=previous.shot.FRAMES - old_frames,
            end_frame=previous.shot.FRAMES,
            after_frames=new_frames,
        )
        renderer.verify(seam, old_frames + new_frames, v01.OLD_SPAN + new_frames / scene.FPS)
        os.replace(movie, output)
        os.replace(seam, seam_output)
    return output, seam_output


if __name__ == "__main__":
    for path in build():
        print(path)
