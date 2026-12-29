"""python -B scripts/shot3/render_3a.py 生成 3A 样片与 2D→3A 原速接头。"""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageFilter

import scene_3a as scene
import assemble_shot2 as previous  # noqa: E402
import render_2b as render  # noqa: E402
import sound_2b as sound  # noqa: E402


SEGMENT = render.previous.RENDER_ROOT / "分镜3" / "3A_原则成了主人"
OUTPUT = SEGMENT / "视频预览" / "v01" / "分镜3A_原则成了主人_v01.mp4"
SEAM = SEGMENT / "动作核对" / "v01" / "2D尾接3A_清单接头.mp4"
WIDTH, HEIGHT = scene.ancient.art.OUT_W, scene.ancient.art.OUT_H
SR = sound.SR
NUM_SAMPLES = round(scene.DURATION * SR)
OLD_FRAMES, NEW_FRAMES = 38, 72
OLD_SPAN = 1.24


def buzzer():
    duration = (scene.RING_END - scene.RING) / scene.FPS
    count = round(duration * SR)
    ticks = np.arange(count) / SR
    pulse = np.maximum(0.0, np.sin(np.pi * (ticks % 0.119) / 0.119)) ** 3
    square = sound.shared.square(np.where(ticks % 0.119 < 0.068, 1212.0, 1485.0), duration, 0.45)
    bell = sound.shared.triangle(1740.0, duration)
    return (0.64 * square + 0.36 * bell) * pulse * sound.shared.env(count, 0.004, 0.024)


def audio_mix():
    voice = sound.narration(scene.START, NUM_SAMPLES)
    lift = sound.shared.grain(0.22, 4700, 309)
    shift = lift * sound.shared.env(len(lift), 0.048, 0.033)
    events = (
        (scene.STERN + 3, shift, -24.0, 0.20),
        (scene.SET_DOWN, sound.shared.tap(235), -22.0, 0.22),
        (scene.RING, buzzer(), -19.0, -0.27),
        (scene.SCREEN_ON, sound.shared.tap(750), -26.0, -0.05),
        (scene.PHONE_DOWN, sound.shared.tap(266), -19.0, -0.11),
    )
    return sound.mix_events(voice, events)


def write_audio(out):
    sound.write_pcm(out, audio_mix()[0])


def subtitles():
    cues = [
        cue for cue in scene.ancient.art.subtitle_cues(scene.END) if scene.START <= cue["start"] < scene.END
    ]
    cues[0]["lines"] = ["很多时候我们是把道理、原则、甚至自我提升"]
    # 末段清单位于画面下半部。原句一行能放下，保留纸面到字幕的间距。
    cues[-1]["lines"] = ["心里潜藏的逻辑其实是：我必须做到，否则我就是个失败者"]
    return cues


def encode(movie, audio, temp):
    composition = render.Compositor(scene.stage, scene.camera, scene.START, scene.END, subtitles())
    encoded = temp / "encoded.mp4"
    command = (
        render.FFMPEG
        + [
            "-f",
            "rawvideo",
            "-video_size",
            f"{WIDTH}x{HEIGHT}",
            "-pixel_format",
            "rgb24",
            "-framerate",
            str(scene.FPS),
            "-i",
            "pipe:0",
            "-i",
            str(audio),
            "-vf",
            "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
            "-map",
            "0:v",
            "-map",
            "1:a",
        ]
        + render.VIDEO
        + ["-x264-params", "zones=0,0,q=1"]
        + render.AUDIO
        + [str(encoded)]
    )
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        try:
            for frame in range(scene.FRAMES):
                encoder.stdin.write(composition.render(frame).tobytes())
        finally:
            encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("3A 编码失败")
    last = round((scene.DURATION - (scene.FRAMES - 1) / scene.FPS) * previous.TIMESCALE)
    remux = f"setts=duration=if(eq(N\\,{scene.FRAMES - 1})\\,{last}\\,DURATION)"
    subprocess.run(
        render.FFMPEG
        + [
            "-i",
            str(encoded),
            "-map",
            "0:v",
            "-map",
            "0:a",
            "-c",
            "copy",
            "-bsf:v",
            remux,
            "-video_track_timescale",
            str(previous.TIMESCALE),
            "-movflags",
            "+faststart",
            str(movie),
        ],
        check=True,
    )


def make_seam(movie, target):
    first = previous.FRAMES - OLD_FRAMES
    old_end = round(previous.SECONDS * SR)
    old_start = old_end - round(OLD_SPAN * SR)
    new_end = NEW_FRAMES * (SR // scene.FPS)
    ticks = previous.FRAME_TICKS
    cut = OLD_FRAMES * ticks - round(OLD_SPAN * previous.TIMESCALE)
    graph = (
        f"[0:v]trim=start_frame={first},setpts=PTS-STARTPTS[v0];"
        f"[1:v]trim=end_frame={NEW_FRAMES},setpts=PTS-STARTPTS[v1];"
        f"[v0][v1]concat=n=2:v=1:a=0,settb=1/{previous.TIMESCALE},setpts=N*{ticks}-{cut}*gte(N\\,{OLD_FRAMES})[v];"
        f"[0:a]atrim=start_sample={old_start}:end_sample={old_end},asetpts=PTS-STARTPTS[a0];"
        f"[1:a]atrim=end_sample={new_end},asetpts=PTS-STARTPTS[a1];"
        "[a0][a1]concat=n=2:v=0:a=1[a]"
    )
    subprocess.run(
        render.FFMPEG
        + [
            "-i",
            str(previous.OUTPUT),
            "-i",
            str(movie),
            "-filter_complex",
            graph,
            "-map",
            "[v]",
            "-map",
            "[a]",
            "-fps_mode",
            "vfr",
            "-enc_time_base:v",
            "1:90000",
        ]
        + render.VIDEO
        + ["-x264-params", f"zones={OLD_FRAMES - 1},{OLD_FRAMES},q=1"]
        + render.AUDIO
        + ["-movflags", "+faststart", str(target)],
        check=True,
    )


def rgb_frame(path, frame):
    decoded = subprocess.check_output(
        render.FFMPEG
        + [
            "-i",
            str(path),
            "-vf",
            f"select=eq(n\\,{frame})",
            "-frames:v",
            "1",
            "-an",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    return np.frombuffer(decoded, dtype=np.uint8).reshape(HEIGHT, WIDTH, 3)


def check_sheet(before, after):
    crop = tuple(v * scene.slip.S for v in scene.MATCH)
    stencil = (
        scene.original_sheet().getchannel("A").resize((WIDTH, HEIGHT), Image.Resampling.NEAREST, box=crop)
    )
    # H.264 4:2:0 在轮廓外缘会与新背景混色，色值对照采用向内缩 2 像素的纸面。
    mask = np.asarray(stencil.filter(ImageFilter.MinFilter(5))) > 0
    pixels = before.astype(np.int16), after.astype(np.int16)
    bounds = []
    for image in pixels:
        red = mask & (image[:, :, 0] - image[:, :, 1] > 55) & (image[:, :, 0] - image[:, :, 2] > 60)
        y, x = np.nonzero(red)
        bounds.append((x.min(), y.min(), x.max() + 1, y.max() + 1))
    dx = int(np.max(np.abs(np.subtract(*bounds))))
    error = float(np.abs(pixels[1][mask] - pixels[0][mask]).mean())
    if dx > 2 or error > 1.6:
        raise ValueError(f"清单接头超差。红叉边界 {bounds}，纸面色值平均偏差 {error:.3f}")
    return {"纸面核对像素数": int(mask.sum()), "红叉边界像素差": dx, "纸面平均色差": round(error, 4)}


def build():
    for path in (OUTPUT, SEAM):
        path.parent.mkdir(parents=True, exist_ok=True)
    cache = SEGMENT / "过程文件" / "临时渲染"
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache, prefix="v01_") as folder:
        temp = Path(folder)
        movie, audio, join = temp / "movie.mp4", temp / "narration.wav", temp / "join.mp4"
        write_audio(audio)
        encode(movie, audio, temp)
        render.verify(movie, scene.FRAMES, scene.DURATION)
        old_frame = rgb_frame(previous.OUTPUT, previous.FRAMES - 1)
        print(check_sheet(old_frame, rgb_frame(movie, 0)), flush=True)
        make_seam(movie, join)
        render.verify(join, OLD_FRAMES + NEW_FRAMES, OLD_SPAN + NEW_FRAMES / scene.FPS)
        os.replace(movie, OUTPUT)
        os.replace(join, SEAM)
    return OUTPUT, SEAM


if __name__ == "__main__":
    for file in build():
        print(file)
