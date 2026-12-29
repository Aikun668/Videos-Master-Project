"""python -B scripts/shot4/render_4a_v02.py 出 4A v02 和摔坐原速短片。"""

import os
from pathlib import Path
import tempfile

import render_4a as v01
import scene_4a_v02 as shot


OUTPUT = v01.SEGMENT / "视频预览" / "v02" / "分镜4A_心重新安静_v02.mp4"
SEAM = v01.SEGMENT / "动作核对" / "v02" / "3D尾接4A_走路与摔坐.mp4"
NEW_FRAMES = shot.POP + 15


def write_audio(path):
    sound = v01.sound
    voice = sound.narration(shot.START, v01.SAMPLES)
    shared = sound.shared
    step = shared.tap(176)
    scrape = shared.grain(0.17, 3100, 24) * shared.env(round(0.17 * sound.SR), 0.022, 0.11)
    warmth = (
        0.69 * shared.triangle(330, 0.37) + 0.31 * shared.triangle(495, 0.37)
    ) * shared.env(round(0.37 * sound.SR), 0.065, 0.18)
    events = [(frame, step, -33.0, -0.07) for frame in shot.FOOTSTEPS]
    events.extend(
        (
            (shot.STEP_ON, shared.tap(240), -25.0, 0.04),
            (shot.SLIP, scrape, -28.0, 0.05),
            (shot.LAND, shared.tap(125), -24.0, 0.02),
            (shot.POP, shared.tap(680), -29.0, 0.02),
            (shot.TANGLES[-1], shared.tap(350), -30.0, 0.06),
            (shot.original.LIGHT_TOUCH, warmth, -27.0, 0.0),
            (shot.original.DOWN[-1], shared.tap(495), -31.0, 0.0),
        )
    )
    sound.write_pcm(path, sound.mix_events(voice, events)[0])


def compositor():
    return v01.render.Compositor(shot.stage, shot.camera, shot.START, shot.END, v01.subtitles())


def build():
    for destination in (OUTPUT, SEAM):
        destination.parent.mkdir(parents=True, exist_ok=True)
    cache = v01.SEGMENT / "过程文件" / "临时渲染"
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="v02_", dir=cache) as folder:
        temp = Path(folder)
        print("渲染 4A v02，全片 01:56.96–02:11.04", flush=True)
        movie = v01.render.render_movie(
            temp,
            preceding=v01.approved.OUTPUT,
            preceding_frame=sum(clip.frames for clip in v01.approved.CLIPS) - 1,
            anchor_frames=shot.WALK_START,
            frames=shot.FRAMES,
            duration=shot.DURATION,
            compositor=compositor(),
            audio_writer=write_audio,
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
            after_frames=NEW_FRAMES,
        )
        v01.render.verify(seam, v01.OLD_FRAMES + NEW_FRAMES, v01.OLD_SPAN + NEW_FRAMES / shot.FPS)
        os.replace(movie, OUTPUT)
        os.replace(seam, SEAM)
    return OUTPUT, SEAM


if __name__ == "__main__":
    for path in build():
        print(path)
