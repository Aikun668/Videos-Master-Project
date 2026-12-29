"""python -B scripts/shot2/render_2a.py 默认制作 v03。--version 可以重现较早版本。"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

import preview_2a as art
import sound_2a as sound
import timeline_2a as time
import writing_2a as writing
import short_hand_2a as short_hand

RENDER_ROOT = art.PROJECT / "分镜" / "代码渲染"
SEGMENT = RENDER_ROOT / "分镜2" / "2A_皇帝登场"
OUTPUT = SEGMENT / "视频预览" / "v03" / "分镜2A_皇帝登场_v03.mp4"
V02_OUTPUT = SEGMENT / "视频预览" / "v02" / "分镜2A_皇帝登场_v02.mp4"
V01_OUTPUT = RENDER_ROOT / "分镜2_2A_动态样片" / "分镜2A_皇帝登场_v01.mp4"
V04_OUTPUT = SEGMENT / "视频预览" / "v04" / "分镜2A_皇帝登场_v04.mp4"
OUTPUTS = {"v01": V01_OUTPUT, "v02": V02_OUTPUT, "v03": OUTPUT, "v04": V04_OUTPUT}
DURATION = time.FRAMES/time.FPS
Y, X = np.ogrid[:180, :320]
LAMP_DISTANCE = np.hypot((X-237)*.86, Y-73).astype(np.float32)


@lru_cache
def set_background(version):
    picture = art.room()
    art.furniture(ImageDraw.Draw(picture), desk_extension=0 if version == "v01" else 16)
    return picture


def pixel(point):
    return tuple(round(v) for v in point)


def flame(frame):
    if frame < time.IGNITE:
        return 0., 0
    if frame < 12:
        return (.24, .56, .83)[min(2,(frame-time.IGNITE)//3)], 0
    # 三张不等高火苗，火根始终钉在烛芯。间隔稍有变化。
    return ((1,0),(.92,0),(1.04,-1),(1,0),(.94,1),(1,0))[(frame//5)%6]


def illuminate(picture, frame):
    arr = np.asarray(picture, dtype=np.float32)
    if frame < 44:
        front = 270*time.eased(frame, time.IGNITE, 43)
        exposure = np.clip((front-LAMP_DISTANCE)/30, 0, 1)
        exposure = .25*exposure + .75*np.rint(exposure*4)/4
        if frame >= time.IGNITE:
            exposure[65:84,232:244] = np.maximum(exposure[65:84,232:244], .95)
        dark = 1-exposure
        arr = arr*(1-.84*dark[:,:,None]) + dark[:,:,None]*np.array((5,4,10), np.float32)
    else:
        flicker = .006*np.sin(frame*.29) + .004*np.sin(frame*.47)
        arr *= (1 + flicker*np.clip(1-LAMP_DISTANCE/120,0,1))[:,:,None]
    return Image.fromarray(np.clip(arr,0,255).astype("uint8"))


def v01_actor(picture, frame):
    pose = time.pose(frame)
    d = ImageDraw.Draw(picture)
    art.book(d)
    if pose.curl > 0:
        flat = picture.copy() if pose.curl < .20 else None
        art.curled_page(d, pose.curl)
        if flat is not None:
            picture = Image.blend(flat, picture, pose.curl/.20)
            d = ImageDraw.Draw(picture)
    for row, end_x in enumerate(time.ink_ends(frame)):
        if end_x is not None:
            art.ink_row(d, row, end_x)
    art.actor_body(picture, pixel(pose.origin), pose.view, pixel(pose.head_shift),
                   round(pose.head_angle), pose.blink, rest_hand=False)
    art.sleeve(d, [pixel(p) for p in pose.far], False)
    art.palm(d, pixel(pose.far[-1]), False)
    art.sleeve(d, [pixel(p) for p in pose.near], True)
    grip = pixel(pose.near[-1])
    art.quill(d, pixel(pose.nib), grip, pixel(pose.feather))
    art.palm(d, grip)
    return picture


def stage(frame, version="v03"):
    picture = set_background(version).copy()
    art.lamp_and_ink(picture, *flame(frame))
    if version == "v01":
        picture = v01_actor(picture,frame)
    else:
        hands = short_hand.draw if version in ("v03","v04") else writing.v02_hands
        writing.draw_actor_and_book(picture, frame, hands, face_in_front=version == "v04")
    return illuminate(picture, frame)


class Compositor:
    def __init__(self, version="v03"):
        self.version = version
        self.camera = time.camera if version == "v01" else writing.camera
        cues = [s for s in art.subtitle_cues(time.START+DURATION) if s["start"] >= time.START]
        drawn = art.SubtitleLayer(cues)
        self.captions = []
        for i, (cue, layer) in enumerate(zip(cues, drawn.layers)):
            next_start = cues[i+1]["start"] if i+1 < len(cues) else time.START+DURATION
            stop = min(next_start, cue["end"]+.12)
            ys, xs = np.nonzero(layer[:,:,3])
            box = np.s_[ys.min():ys.max()+1, xs.min():xs.max()+1]
            strip = layer[box].copy()
            self.captions.append((cue["start"], stop, box, strip[:,:,:3], strip[:,:,3:]/255.))
        self.shade = art.vignette()

    def render(self, frame):
        picture = stage(frame,self.version).resize((art.OUT_W,art.OUT_H), Image.Resampling.NEAREST,
                                                   box=self.camera(frame))
        rgb = (np.asarray(picture)*self.shade).astype(np.uint8)
        t = time.START+frame/time.FPS
        for start, stop, box, color, opacity in self.captions:
            if start <= t < stop:
                # 第一个「但」落在开片。下一句等前句退完才显示，两组字不会叠在一起。
                fade_in = 1.0 if start == time.START else (t-start+1/time.FPS)/.075
                alpha = opacity*min(1.0, fade_in, (stop-t)/.085)
                rgb[box] = color*alpha + rgb[box]*(1-alpha)
                break
        return rgb


def encode(output, audio, version):
    compositor = Compositor(version)
    cmd = ["ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{art.OUT_W}x{art.OUT_H}",
           "-framerate", str(time.FPS), "-i", "pipe:0", "-i", str(audio),
           "-map", "0:v", "-map", "1:a", "-t", str(DURATION),
           "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
           "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-tune", "animation",
           "-threads", "4", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
           "-movflags", "+faststart", str(output)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        try:
            for frame in range(time.FRAMES):
                encoder.stdin.write(compositor.render(frame).tobytes())
        finally:
            encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("FFmpeg 编码失败")


def build(version="v03"):
    output = OUTPUTS[version]
    output.parent.mkdir(parents=True, exist_ok=True)
    cache = SEGMENT / "过程文件" / "临时渲染"
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=version+"_", dir=cache) as temp_dir:
        temp = Path(temp_dir)
        audio, movie = temp/"mix.wav", temp/"candidate.mp4"
        sound.write_mix(audio)
        encode(movie, audio, version)
        info = json.loads(subprocess.check_output([
            "ffprobe", "-v", "error", "-show_entries", "stream=codec_type,nb_frames,duration",
            "-of", "json", str(movie)]))
        streams = {s["codec_type"]: s for s in info["streams"]}
        if (set(streams) != {"video","audio"} or int(streams["video"]["nb_frames"]) != time.FRAMES
                or any(abs(float(s["duration"])-DURATION) > .001 for s in streams.values())):
            raise ValueError(f"成片轨道或时长异常 {streams}")
        os.replace(movie, output)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", choices=tuple(OUTPUTS), default="v03")
    print(build(parser.parse_args().version))
