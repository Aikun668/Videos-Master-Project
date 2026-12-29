"""python -B scripts/shot4/render_4a.py 出 4A 和 3D 接头短片。"""

import os
from pathlib import Path
import tempfile

import scene_4a as shot
import assemble_shot3 as approved
import render_3d as previous
import render_2b as render
import render_2c as joins
import sound_2b as sound


SEGMENT = render.previous.RENDER_ROOT / "分镜4" / "4A_心重新安静"
OUTPUT = SEGMENT / "视频预览" / "v01" / "分镜4A_心重新安静_v01.mp4"
SEAM = SEGMENT / "动作核对" / "v01" / "3D尾接4A_跑鞋暖光.mp4"
SAMPLES = round(shot.DURATION * sound.SR)
OLD_FRAMES, NEW_FRAMES = 37, 84
OLD_SPAN = previous.shot.DURATION - (previous.shot.FRAMES - OLD_FRAMES) / shot.FPS


def audio_mix():
    voice = sound.narration(shot.START, SAMPLES)
    tap = sound.shared.tap
    length = 0.37
    count = round(length * sound.SR)
    warmth = (
        0.69 * sound.shared.triangle(330, length)
        + 0.31 * sound.shared.triangle(495, length)
    ) * sound.shared.env(count, 0.065, 0.18)
    events = (
        (shot.POP, tap(680), -29.0, 0.02),
        (shot.UP[-1], tap(350), -30.0, 0.06),
        (shot.LIGHT_TOUCH, warmth, -27.0, 0.0),
        (shot.DOWN[-1], tap(495), -31.0, 0.0),
    )
    return sound.mix_events(voice, events)


def write_audio(path):
    sound.write_pcm(path, audio_mix()[0])


def subtitles():
    cues = [cue for cue in render.art.subtitle_cues(shot.END) if shot.START <= cue["start"] < shot.END]
    lines = (
        "真正高级的认知也是这样",
        "当你情绪失控、迷茫内耗，或者把事情搞砸的时候",
        "重新回到正确的原则里，不是回去挨打",
        "而是给自己敷上一层舒缓的药，让乱掉的心重新安静下来",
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
        comp = render.Compositor(shot.stage, shot.camera, shot.START, shot.END, subtitles())
        print("渲染 4A，全片 01:56.96–02:11.04", flush=True)
        movie = render.render_movie(
            temp,
            preceding=approved.OUTPUT,
            preceding_frame=sum(clip.frames for clip in approved.CLIPS) - 1,
            anchor_frames=shot.STREET,
            frames=shot.FRAMES,
            duration=shot.DURATION,
            compositor=comp,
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
