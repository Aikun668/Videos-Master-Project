"""执行 python -B scripts/shot2/render_2b.py，生成 2B v02 和 A 尾接 B 头的核对短片。"""

from __future__ import annotations

import json
import argparse
from functools import partial
import os
from pathlib import Path
import subprocess
import tempfile

import numpy as np

import scene_2b as scene
from scene_2b import art, previous, slip
import sound_2b as sound


SEGMENT = previous.RENDER_ROOT / "分镜2" / "2B_失败了翻页重来"
OUTPUT = SEGMENT / "视频预览" / "v02" / "分镜2B_失败了翻页重来_v02.mp4"
SEAM = SEGMENT / "动作核对" / "v02" / "2A尾接2B_接头核对.mp4"
MATCHED = SEGMENT / "视频预览" / "v03" / "分镜2B_失败了翻页重来_v03.mp4"
MATCHED_SEAM = SEGMENT / "动作核对" / "v03" / "2A修正版尾接2B_接头核对.mp4"
DURATION = round(scene.END - scene.START, 2)
FFMPEG = ["ffmpeg", "-nostdin", "-v", "error", "-y"]
SIZE = f"{art.OUT_W}x{art.OUT_H}"
VIDEO = [
    "-c:v",
    "libx264",
    "-preset",
    "medium",
    "-crf",
    "13",
    "-tune",
    "animation",
    "-threads",
    "4",
    "-bf",
    "0",
    "-pix_fmt",
    "yuv420p",
    "-color_primaries",
    "bt709",
    "-color_trc",
    "bt709",
    "-colorspace",
    "bt709",
    "-video_track_timescale",
    "90000",
]
AUDIO = ["-c:a", "aac", "-b:a", "192k", "-ar", str(sound.SR), "-ac", "2"]


class Compositor:
    def __init__(self, stage=scene.stage, camera_at=None, start=scene.START, end=scene.END, cues=None):
        self.stage = stage
        self.camera_at = camera_at
        self.start = start
        self.shade = art.vignette()
        if cues is None:
            cues = [c for c in art.subtitle_cues(end) if start <= c["start"] < end]
        self.captions = []
        for i, (cue, layer) in enumerate(zip(cues, art.SubtitleLayer(cues).layers)):
            next_start = cues[i + 1]["start"] if i + 1 < len(cues) else end
            stop = min(next_start, cue["end"] + 0.12)
            ys, xs = np.nonzero(layer[:, :, 3])
            box = np.s_[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
            strip = layer[box].copy()
            self.captions.append((cue["start"], stop, box, strip[:, :, :3], strip[:, :, 3:] / 255.0))

    def render(self, frame):
        camera = self.camera_at(frame) if self.camera_at else scene.CAMERA
        picture = self.stage(frame).resize(
            (art.OUT_W, art.OUT_H), scene.NEAREST, box=tuple(v * slip.S for v in camera)
        )
        rgb = (np.asarray(picture) * self.shade).astype(np.uint8)
        now = self.start + frame / scene.FPS
        for start, stop, box, color, opacity in self.captions:
            if start <= now < stop:
                alpha = opacity * min(1.0, (now - start) / 0.075, (stop - now) / 0.085)
                rgb[box] = color * alpha + rgb[box] * (1 - alpha)
                break
        return rgb


def extract_frame(source, frame, target):
    subprocess.run(
        FFMPEG
        + [
            "-i",
            str(source),
            "-vf",
            f"select=eq(n\\,{frame})",
            "-an",
            "-frames:v",
            "1",
            "-pix_fmt",
            "yuv420p",
            "-f",
            "rawvideo",
            str(target),
        ],
        check=True,
    )
    if target.stat().st_size != art.OUT_W * art.OUT_H * 3 // 2:
        raise ValueError(f"无法从 {source.name} 取出第 {frame + 1} 帧")


def render_movie(
    temp,
    *,
    preceding=previous.OUTPUT,
    preceding_frame=scene.LAST,
    frames=scene.FRAMES,
    duration=DURATION,
    compositor=None,
    audio_writer=sound.write_mix,
    original_audio=None,
    end_source=None,
    anchor_frames=1,
):
    if not 1 <= anchor_frames < frames - int(end_source is not None):
        raise ValueError("接头停留帧数超出片段长度")
    anchor, encoded = temp / "anchor.yuv", temp / "encoded.mp4"
    audio = original_audio or temp / "mix.wav"
    if original_audio is None:
        audio_writer(audio)
    extract_frame(preceding, preceding_frame, anchor)
    input_opts = ["-f", "rawvideo", "-video_size", SIZE, "-framerate", str(scene.FPS)]
    # 裸 YUV 没有颜色标签。两路都显式使用 A 的 BT.709，接头的墙色和肤色才一致。
    color = "setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709"
    graph = (
        f"[0:v]setsar=1,{color}[a];[1:v]scale=out_color_matrix=bt709:out_range=tv,"
        f"format=yuv420p,setsar=1,{color}[b];"
    )
    end_input = []
    zones = f"zones=0,{anchor_frames - 1},q=1"
    if end_source is not None:
        last = temp / "last.yuv"
        extract_frame(end_source, frames - 1, last)
        end_input = input_opts + ["-pixel_format", "yuv420p", "-i", str(last)]
        graph += f"[3:v]setsar=1,{color}[c];[a][b][c]concat=n=3:v=1:a=0"
        zones += f"/{frames - 1},{frames - 1},q=1"
    else:
        graph += "[a][b]concat=n=2:v=1:a=0"
    graph += ",settb=1/30,setpts=N[v]"
    command = (
        FFMPEG
        + input_opts
        + ["-stream_loop", str(anchor_frames - 1), "-pixel_format", "yuv420p", "-i", str(anchor)]
        + input_opts
        + [
            "-pixel_format",
            "rgb24",
            "-i",
            "pipe:0",
            "-i",
            str(audio),
        ]
        + end_input
        + [
            "-filter_complex_threads",
            "2",
            "-filter_complex",
            graph,
            "-map",
            "[v]",
            "-map",
            "2:a",
            "-r",
            str(scene.FPS),
            "-fps_mode",
            "cfr",
        ]
        + VIDEO
        + ["-x264-params", zones]
        + (["-c:a", "copy"] if original_audio is not None else AUDIO)
        + [str(encoded)]
    )
    compositor = compositor or Compositor()
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        try:
            for frame in range(anchor_frames, frames - int(end_source is not None)):
                encoder.stdin.write(compositor.render(frame).tobytes())
        finally:
            encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("视频编码失败")

    # 旁白分段可能不落在整帧上；让末帧只占到实际切点。
    movie = temp / "candidate.mp4"
    ticks = round((duration - (frames - 1) / scene.FPS) * 90000)
    timing = f"setts=duration=if(eq(N\\,{frames - 1})\\,{ticks}\\,DURATION)"
    subprocess.run(
        FFMPEG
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
            timing,
            "-video_track_timescale",
            "90000",
            "-movflags",
            "+faststart",
            str(movie),
        ],
        check=True,
    )
    decoded = subprocess.check_output(
        FFMPEG + ["-i", str(movie), "-an", "-frames:v", "1", "-pix_fmt", "yuv420p", "-f", "rawvideo", "-"]
    )
    original = np.fromfile(anchor, dtype=np.uint8)
    delta = np.abs(np.frombuffer(decoded, np.uint8).astype(np.int16) - original)
    if delta.max() > 2 or delta.mean() > 0.02:
        raise ValueError(f"接头色值偏差过大 {delta.max()} / {delta.mean():.4f}")
    return movie


def render_seam(movie, out, before=previous.OUTPUT):
    graph = (
        "[0:v]trim=start_frame=192:end_frame=228,setpts=PTS-STARTPTS[v0];"
        "[0:a]atrim=start=6.4:end=7.6,asetpts=PTS-STARTPTS[a0];"
        "[1:v]trim=end_frame=72,setpts=PTS-STARTPTS[v1];"
        "[1:a]atrim=end=2.4,asetpts=PTS-STARTPTS[a1];"
        "[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]"
    )
    subprocess.run(
        FFMPEG
        + [
            "-i",
            str(before),
            "-i",
            str(movie),
            "-filter_complex",
            graph,
            "-map",
            "[v]",
            "-map",
            "[a]",
            "-r",
            str(scene.FPS),
        ]
        + VIDEO
        + AUDIO
        + ["-movflags", "+faststart", str(out)],
        check=True,
    )


def verify(path, frames, seconds, size=(art.OUT_W, art.OUT_H)):
    info = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "stream=codec_type,width,height,channels,sample_rate,nb_frames,duration",
                "-of",
                "json",
                str(path),
            ]
        )
    )
    tracks = {s["codec_type"]: s for s in info["streams"]}
    video, audio = tracks["video"], tracks["audio"]
    if (
        (video["width"], video["height"], int(video["nb_frames"])) != (*size, frames)
        or audio["channels"] != 2
        or int(audio["sample_rate"]) != sound.SR
        or any(abs(float(s["duration"]) - seconds) > 0.0005 for s in tracks.values())
    ):
        raise ValueError(f"{path.name} 音画规格错误 {tracks}")


def build(version="v02"):
    matched = version == "v03"
    output, seam = (MATCHED, MATCHED_SEAM) if matched else (OUTPUT, SEAM)
    for dest in (output, seam):
        dest.parent.mkdir(parents=True, exist_ok=True)
    cache = SEGMENT / "过程文件" / "临时渲染"
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=version + "_", dir=cache) as folder:
        temp = Path(folder)
        before = previous.V04_OUTPUT if matched else previous.OUTPUT
        opts = (
            dict(
                compositor=Compositor(partial(scene.stage, face_in_front=True)),
                original_audio=OUTPUT,
                end_source=OUTPUT,
            )
            if matched
            else {}
        )
        movie = render_movie(temp, preceding=before, **opts)
        verify(movie, scene.FRAMES, DURATION)
        joined = temp / "seam.mp4"
        render_seam(movie, joined, before)
        verify(joined, 108, 3.6)
        os.replace(movie, output)
        os.replace(joined, seam)
    return output, seam


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--version", choices=("v02", "v03"), default="v02")
    for path in build(args.parse_args().version):
        print(path)
