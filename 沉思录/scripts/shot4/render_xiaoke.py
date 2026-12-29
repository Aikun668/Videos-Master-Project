"""从已确认的镜头 3 和 4A v02 重渲小克摆件版，沿用对应预览的 AAC 音轨。"""

import os
from pathlib import Path
import subprocess
import tempfile

import render_4a_v02 as street
import assemble_shot3 as shot3
import assemble_shot2 as timing
import render_2b as encode


def next_version(path):
    version = path.parent.name
    next_number = f"v{int(version[1:]) + 1:02d}"
    return path.parents[1] / next_number / path.name.replace(f"_{version}.mp4", f"_{next_number}.mp4")


def preserve_audio(video, original):
    # 画面重渲，旁白、拟音和原音轨的时间戳直接从已通过的版本复制。
    staging = video.with_suffix(".mux.mp4")
    try:
        subprocess.run(
            encode.FFMPEG + [
                "-i", str(video), "-i", str(original), "-map", "0:v:0", "-map", "1:a:0",
                "-c", "copy", "-video_track_timescale", "90000", "-movflags", "+faststart", str(staging),
            ],
            check=True,
        )
        os.replace(staging, video)
    finally:
        staging.unlink(missing_ok=True)


def revise_part(part):
    original, original_seam = part.OUTPUT, part.SEAM
    part.OUTPUT, part.SEAM = next_version(original), next_version(original_seam)
    if part is street:
        part.SEAM = part.SEAM.with_name("3D尾接4A_小克暖光与走路摔坐.mp4")
    for revised, reference in zip(part.build(), (original, original_seam), strict=True):
        preserve_audio(revised, reference)
        print(revised, flush=True)


def assemble_parts(clips, original, output):
    output.parent.mkdir(parents=True, exist_ok=True)
    cache = output.parents[2] / "过程文件" / "临时渲染"
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache, prefix="xiaoke_") as folder:
        work = Path(folder)
        manifest = work / "clips.ffconcat"
        lines = ["ffconcat version 1.0"]
        for clip in clips:
            path = clip.path.as_posix().replace("'", "'\\''")
            # 根据画面零点拼接。各段 AAC 的预卷有负时间戳，成片使用原合成音轨。
            lines.extend((f"file '{path}'", "inpoint 0", f"duration {clip.seconds:.2f}"))
        manifest.write_text("\n".join(lines) + "\n", encoding="utf-8")
        candidate = work / "candidate.mp4"
        subprocess.run(
            encode.FFMPEG + [
                "-f", "concat", "-safe", "0", "-i", str(manifest), "-i", str(original),
                "-map", "0:v:0", "-map", "1:a:0", "-c", "copy",
                "-video_track_timescale", "90000", "-movflags", "+faststart", str(candidate),
            ],
            check=True,
        )
        timing.verify_timing(candidate, clips)
        os.replace(candidate, output)


def assemble_and_render_4a():
    clips = tuple(
        timing.Clip(next_version(clip.path), clip.frames, clip.seconds) for clip in shot3.CLIPS
    )
    original = shot3.OUTPUT
    updated = next_version(original)
    assemble_parts(clips, original, updated)
    shot3.OUTPUT = updated
    print(shot3.OUTPUT, flush=True)
    street.v01.previous.OUTPUT = clips[-1].path
    revise_part(street)


def build():
    for part in (shot3.a, shot3.b, shot3.c, shot3.d):
        revise_part(part)
    assemble_and_render_4a()


if __name__ == "__main__":
    build()
