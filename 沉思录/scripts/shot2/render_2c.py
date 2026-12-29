"""python -B scripts/shot2/render_2c.py 生成 2C v01 及从 2B 接入的实片。"""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import tempfile

import render_2b as render
import scene_2c as scene
import sound_2c as sound
from verify_2c import check_motion

SEGMENT = render.previous.RENDER_ROOT / "分镜2" / "2C_原则是药"
OUTPUT = SEGMENT / "视频预览" / "v01" / "分镜2C_原则是药_v01.mp4"
SEAM = SEGMENT / "动作核对" / "v01" / "2B尾接2C_接头核对.mp4"
DETAIL = SEGMENT / "动作核对" / "v01" / "拉抽屉与蘸海绵_原速局部.mp4"
DURATION = round(scene.END - scene.START, 2)


def subtitles():
    cues = [c for c in scene.art.subtitle_cues(scene.END) if scene.START <= c["start"] < scene.END]
    for cue in cues:
        if "".join(cue["lines"]) == "而要像眼痛的人用海绵和蛋清敷眼睛那样":
            cue["lines"] = ["而要像眼痛的人", "用海绵和蛋清敷眼睛那样"]
    return cues


def join(
    movie,
    dest,
    *,
    before=render.OUTPUT,
    before_duration=12.72,
    start_frame=342,
    end_frame=382,
    after_frames=72,
):
    # 原声分句可能落在两个完整视频帧之间，保留上一段末帧的实际时长。
    samples = sound.SR // scene.FPS
    ticks = 90000 // scene.FPS
    shorten = end_frame * ticks - round(before_duration * 90000)
    graph = (
        f"[0:v]trim=start_frame={start_frame}:end_frame={end_frame},setpts=PTS-STARTPTS[v0];"
        f"[1:v]trim=end_frame={after_frames},setpts=PTS-STARTPTS[v1];"
        f"[v0][v1]concat=n=2:v=1:a=0,settb=1/90000,setpts=N*{ticks}-{shorten}*gte(N\\,{end_frame - start_frame})[v];"
        f"[0:a]atrim=start_sample={start_frame * samples}:end_sample={round(before_duration * sound.SR)},asetpts=PTS-STARTPTS[a0];"
        f"[1:a]atrim=end_sample={after_frames * samples},asetpts=PTS-STARTPTS[a1];"
        "[a0][a1]concat=n=2:v=0:a=1[a]"
    )
    subprocess.run(
        render.FFMPEG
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
            "-fps_mode",
            "vfr",
            "-enc_time_base:v",
            "1:90000",
        ]
        + render.VIDEO
        + render.AUDIO
        + ["-movflags", "+faststart", str(dest)],
        check=True,
    )


def detail(movie, dest):
    # 从成片按原速裁出桌沿局部。起点在搁笔前，终点在液滴回到碗中之后。
    subprocess.run(
        render.FFMPEG
        + [
            "-i",
            str(movie),
            "-vf",
            "trim=start_frame=207:end_frame=336,setpts=PTS-STARTPTS,crop=896:504:400:376",
            "-af",
            "atrim=start_sample=331200:end_sample=537600,asetpts=PTS-STARTPTS",
            "-r",
            "30",
        ]
        + render.VIDEO
        + render.AUDIO
        + ["-movflags", "+faststart", str(dest)],
        check=True,
    )
    render.verify(dest, 129, 4.30, (896, 504))


def build():
    print(check_motion(), flush=True)
    for dest in (OUTPUT, SEAM):
        dest.parent.mkdir(parents=True, exist_ok=True)
    cache = SEGMENT / "过程文件" / "临时渲染"
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache, prefix="v01_") as folder:
        temp = Path(folder)
        compositor = render.Compositor(scene.stage, scene.camera, scene.START, scene.END, subtitles())
        movie = render.render_movie(
            temp,
            preceding=render.OUTPUT,
            preceding_frame=scene.LAST,
            frames=scene.FRAMES,
            duration=DURATION,
            compositor=compositor,
            audio_writer=sound.write_mix,
        )
        render.verify(movie, scene.FRAMES, DURATION)
        joined = temp / "join.mp4"
        join(movie, joined)
        render.verify(joined, 112, 3.72)
        close = temp / "detail.mp4"
        detail(movie, close)
        os.replace(movie, OUTPUT)
        os.replace(joined, SEAM)
        os.replace(close, DETAIL)
    return OUTPUT, SEAM, DETAIL


if __name__ == "__main__":
    for filename in build():
        print(filename)
