"""合成已验收的 A v04、B v03、C v01、D v01。"""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import subprocess
import tempfile

import numpy as np

import render_2a as a
import render_2b as b
import render_2c as c
import render_2d as d


TIMESCALE = 90000
FRAME_TICKS = TIMESCALE // b.scene.FPS
SR = b.sound.SR
SEGMENT = a.RENDER_ROOT / "分镜2"
OUTPUT = SEGMENT / "视频预览" / "v01" / "分镜2_完整样片_v01.mp4"


@dataclass(frozen=True)
class Clip:
    path: Path
    frames: int
    seconds: float

    @property
    def tail_ticks(self):
        return round(self.seconds * TIMESCALE) - (self.frames - 1) * FRAME_TICKS

    @property
    def samples(self):
        return round(self.seconds * SR)


CLIPS = (
    Clip(a.V04_OUTPUT, a.time.FRAMES, a.DURATION),
    Clip(b.MATCHED, b.scene.FRAMES, b.DURATION),
    Clip(c.OUTPUT, c.scene.FRAMES, c.DURATION),
    Clip(d.OUTPUT, d.scene.FRAMES, d.DURATION),
)
FRAMES = sum(clip.frames for clip in CLIPS)
SECONDS = round(sum(clip.seconds for clip in CLIPS), 2)


def concatenate_audio(path, clips, tracks, start_time):
    # 复用每段已通过的拟音和电平。原旁白在这些时间点直接连续截样，整段只编码一次 AAC。
    for clip, track in zip(clips, tracks, strict=True):
        if track.shape != (clip.samples, 2):
            raise ValueError(f"{clip.path.name} 的音轨长度与画面不符")
    mix = np.concatenate(tracks)
    voice = b.sound.narration(start_time, len(mix))
    cut = 0
    for clip in clips[:-1]:
        cut += clip.samples
        window = slice(cut - SR * 3 // 100, cut + SR * 3 // 100)
        if np.max(np.abs(mix[window] - voice[window, None])) > 1e-6:
            raise ValueError(f"{clip.path.name} 末尾的旁白接头需要核对")
    b.sound.write_pcm(path, mix)


def write_audio(path):
    tracks = (a.sound.mix()[0], b.sound.mix()[0], c.sound.mix()[0], d.mix())
    concatenate_audio(path, CLIPS, tracks, a.time.START)


def encode(audio, encoded, clips=CLIPS):
    inputs, filters, labels = [], [], []
    frame_offset = 0
    pts = f"N*{FRAME_TICKS}"
    frame_count = sum(clip.frames for clip in clips)
    for index, clip in enumerate(clips):
        b.verify(clip.path, clip.frames, clip.seconds)
        inputs.extend(("-i", str(clip.path)))
        label = f"[clip{index}]"
        filters.append(f"[{index}:v]setpts=PTS-STARTPTS,setsar=1{label}")
        labels.append(label)
        frame_offset += clip.frames
        short = FRAME_TICKS - clip.tail_ticks
        if short and frame_offset < frame_count:
            pts += f"-{short}*gte(N\\,{frame_offset})"
    # 沿用每段最后一帧的实际时长，避免后续旁白和动作错位。
    filters.append(f"{''.join(labels)}concat=n={len(clips)}:v=1:a=0,settb=1/{TIMESCALE},setpts={pts}[v]")
    subprocess.run(
        b.FFMPEG
        + inputs
        + [
            "-i",
            str(audio),
            "-filter_complex_threads",
            "2",
            "-filter_complex",
            ";".join(filters),
            "-map",
            "[v]",
            "-map",
            f"{len(clips)}:a",
            "-fps_mode",
            "vfr",
            "-enc_time_base:v",
            f"1:{TIMESCALE}",
        ]
        + b.VIDEO
        + b.AUDIO
        + [str(encoded)],
        check=True,
    )


def verify_timing(path, clips=CLIPS):
    b.verify(path, sum(clip.frames for clip in clips), round(sum(clip.seconds for clip in clips), 2))
    raw = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "packet=pts,duration",
            "-of",
            "json",
            str(path),
        ]
    )
    packets = json.loads(raw)["packets"]
    pts = 0
    for number, ticks in enumerate(
        ticks for clip in clips for ticks in ([FRAME_TICKS] * (clip.frames - 1) + [clip.tail_ticks])
    ):
        packet = packets[number]
        if (int(packet["pts"]), int(packet["duration"])) != (pts, ticks):
            raise ValueError(f"合成视频第 {number + 1} 帧时序异常 {packet}")
        pts += ticks


def assemble(output, clips, audio_writer):
    output.parent.mkdir(parents=True, exist_ok=True)
    cache = output.parents[2] / "过程文件" / "临时渲染"
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache, prefix="merge_") as work:
        work = Path(work)
        audio, encoded, candidate = work / "mix.wav", work / "encoded.mp4", work / "candidate.mp4"
        audio_writer(audio)
        encode(audio, encoded, clips)
        last_frame = sum(clip.frames for clip in clips) - 1
        last_duration = f"setts=duration=if(eq(N\\,{last_frame})\\,{clips[-1].tail_ticks}\\,DURATION)"
        subprocess.run(
            b.FFMPEG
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
                last_duration,
                "-video_track_timescale",
                str(TIMESCALE),
                "-movflags",
                "+faststart",
                str(candidate),
            ],
            check=True,
        )
        verify_timing(candidate, clips)
        os.replace(candidate, output)
    return output


def build():
    return assemble(OUTPUT, CLIPS, write_audio)


if __name__ == "__main__":
    print(build())
