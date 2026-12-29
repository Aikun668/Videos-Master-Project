"""python -B scripts/shot4/render_4b_v03.py 出 4B v03 和原速取放核对短片。"""

import os
from pathlib import Path
import subprocess
import tempfile

import render_4a_v02 as previous
import render_4b as base
import scene_4b_v03 as shot


OUTPUT = base.SEGMENT / "视频预览" / "v03" / "分镜4B_本源_v03.mp4"
SEAM = base.SEGMENT / "动作核对" / "v03" / "4A尾接4B_积木取放.mp4"
NEW_FRAMES = shot.STREET - 3


def write_audio(path):
    sound = base.sound
    voice = sound.narration(shot.START, base.SAMPLES)
    tap = sound.shared.tap
    events = ((shot.TUMBLE_HIT, tap(230), -24.0, -0.07), (shot.PLACE, tap(194), -31.0, -0.07))
    sound.write_pcm(path, sound.mix_events(voice, events)[0])


def compositor():
    return base.render.Compositor(shot.stage, shot.camera, shot.START, shot.END, base.subtitles())


def first_memory_frame(comp, path):
    # 4B 首帧直接切到回忆。用同样的色彩转换留一帧作编码锚点。
    subprocess.run(
        base.render.FFMPEG
        + [
            "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", base.render.SIZE, "-i", "pipe:0",
            "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
            "-frames:v", "1", "-c:v", "ffv1", str(path),
        ],
        input=comp.render(0).tobytes(),
        check=True,
    )


def build():
    for destination in (OUTPUT, SEAM):
        destination.parent.mkdir(parents=True, exist_ok=True)
    cache = base.SEGMENT / "过程文件" / "临时渲染"
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="v03_", dir=cache) as folder:
        temp = Path(folder)
        comp = compositor()
        seed = temp / "memory-first.mkv"
        first_memory_frame(comp, seed)
        print("渲染 4B v03，全片 02:11.04–02:22.40", flush=True)
        movie = base.render.render_movie(
            temp,
            preceding=seed,
            preceding_frame=0,
            frames=shot.FRAMES,
            duration=shot.DURATION,
            compositor=comp,
            audio_writer=write_audio,
        )
        base.render.verify(movie, shot.FRAMES, shot.DURATION)
        seam = temp / "seam.mp4"
        base.joins.join(
            movie,
            seam,
            before=previous.OUTPUT,
            before_duration=previous.shot.DURATION,
            start_frame=previous.shot.FRAMES - base.OLD_FRAMES,
            end_frame=previous.shot.FRAMES,
            after_frames=NEW_FRAMES,
        )
        base.render.verify(seam, base.OLD_FRAMES + NEW_FRAMES, base.OLD_SPAN + NEW_FRAMES / shot.FPS)
        os.replace(movie, OUTPUT)
        os.replace(seam, SEAM)
    return OUTPUT, SEAM


if __name__ == "__main__":
    for path in build():
        print(path)
