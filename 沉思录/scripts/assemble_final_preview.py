"""从锁定版本恢复底部画面、重敷校正单行字幕并输出全片。"""
from __future__ import annotations

import argparse
from bisect import bisect_right
from dataclasses import dataclass
from functools import lru_cache, partial
from pathlib import Path
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from final_preview_subtitles import ROOT, cues, write_srt

for number in (4,3,2,1):
    sys.path.insert(0,str(ROOT / "scripts" / f"shot{number}"))

import build as opening  # noqa: E402
import assemble_shot2 as timeline  # noqa: E402
import assemble_shot3 as three  # noqa: E402
import render_4a_v02 as four_a  # noqa: E402
import render_4b_v03 as four_b  # noqa: E402
import render_4c_v02 as four_c  # noqa: E402
import render_4d_v05 as four_d  # noqa: E402
from render_xiaoke import next_version  # noqa: E402


BASE = ROOT / "分镜/代码渲染"
DEST = BASE / "完整预览/v01"
FINAL = DEST / "沉思录_完整预览_v01.mp4"
WIDTH, HEIGHT = 1920, 1080
FPS, TS, SR = 30, 90000, 48000
TOP, BOTTOM = 870, 1024
FF = ["ffmpeg","-hide_banner","-nostdin","-v","error","-y"]
ENCODE = ["-c:v","libx264","-preset","veryfast","-crf","14","-tune","animation","-threads","4","-bf","0",
          "-pix_fmt","yuv420p","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",
          "-video_track_timescale",str(TS)]


@dataclass(frozen=True)
class Part:
    name: str
    path: Path
    start: float
    end: float
    frames: int

    @property
    def duration(self):
        return round(self.end-self.start,2)

    @property
    def clip(self):
        return timeline.Clip(self.path,self.frames,self.duration)


def from_clip(name, clip, start, path=None):
    return Part(name,path or clip.path,start,round(start+clip.seconds,2),clip.frames)


def from_scene(name,path,scene):
    return Part(name,path,scene.START,scene.END,scene.FRAMES)


PARTS = (
    Part("1",BASE/"分镜1_动态样片/分镜1_样片.mp4",0,22,660),
    *(from_clip(name,clip,start) for name,clip,start in zip(("2A","2B","2C","2D"),timeline.CLIPS,(22,29.60,42.32,53.68),strict=True)),
    *(from_clip(name,clip,start,next_version(clip.path)) for name,clip,start in
      zip(("3A","3B","3C","3D"),three.CLIPS,(63.92,78.48,96,104.72),strict=True)),
    from_scene("4A",next_version(four_a.OUTPUT),four_a.shot),
    from_scene("4B",four_b.OUTPUT,four_b.shot),
    from_scene("4C",four_c.OUTPUT,four_c.shot),
    from_scene("4D",four_d.OUTPUT,four_d.shot),
)
CAPTIONS = cues()
CAPTION_STARTS = [row[0] for row in CAPTIONS]


@lru_cache(maxsize=1)
def first_scene_background():
    return opening.SC.build_background()


def first_scene(frame):
    return opening.D.render(opening.T.state_at(frame/FPS),first_scene_background())


@lru_cache(maxsize=None)
def clean_renderer(index):
    if index == 0:
        return first_scene
    if index == 1:
        comp = timeline.a.Compositor("v04")
        comp.captions = []
        return comp.render
    if index == 2:
        return timeline.b.Compositor(partial(timeline.b.scene.stage,face_in_front=True),cues=[]).render
    scene = (
        timeline.c.scene,timeline.d.scene,three.a.scene,three.b.shot,three.c.shot,
        three.d.shot,four_a.shot,four_b.shot,four_c.shot,four_d.shot,
    )[index-3]
    return timeline.b.Compositor(scene.stage,scene.camera,scene.START,scene.END,[]).render


@lru_cache(maxsize=18)
def clean_anchor(index,frame):
    return clean_frame(index,frame)


def clean_frame(index, frame):
    if index == 2 and frame == PARTS[index].frames-1:
        # B v03 配套版最后一帧用 B v02 的同一站位。
        return timeline.b.Compositor(cues=[]).render(frame)
    if index == 9 and frame < four_a.shot.WALK_START:
        return clean_anchor(8,PARTS[8].frames-1)
    if index in (2,3,4,6,7,8,11,12) and frame == 0:
        return clean_anchor(index-1,PARTS[index-1].frames-1)
    return clean_renderer(index)(frame)


@lru_cache(maxsize=128)
def caption_stamp(text):
    font = ImageFont.truetype(opening.FONT,50)
    try:
        font.set_variation_by_name("Medium")
    except OSError:
        pass
    canvas = Image.new("RGBA",(WIDTH,84))
    draw = ImageDraw.Draw(canvas)
    x = round((WIDTH-draw.textlength(text,font=font))/2)
    draw.text((x+3,8),text,font=font,fill=(10,8,12,150))
    draw.text((x,4),text,font=font,fill=(242,238,230,255),stroke_width=3,stroke_fill=(24,20,28,255))
    bounds = canvas.getbbox()
    pixels = np.asarray(canvas.crop(bounds)).astype(np.float32)
    return bounds[0],bounds[1]+950,pixels[:,:,:3],pixels[:,:,3:]/255


def caption_at(second):
    position = bisect_right(CAPTION_STARTS,second+1e-7)-1
    if position >= 0 and second < CAPTIONS[position][1]:
        return CAPTIONS[position][2]
    return None


def frame_with_captions(source, clean, time):
    # 保留已通过片的解码画面。只用重渲的干净底片恢复旧字幕占据的下沿。
    frame = np.frombuffer(source,np.uint8).reshape(HEIGHT,WIDTH,3)
    frame = frame.copy()
    frame[TOP:BOTTOM] = clean[TOP:BOTTOM]
    for stripe, ramp in ((slice(TOP,TOP+7),np.arange(1,8)/8),
                         (slice(BOTTOM-7,BOTTOM),np.arange(7,0,-1)/8)):
        weight = ramp[:,None,None]
        baseline = np.frombuffer(source,np.uint8).reshape(HEIGHT,WIDTH,3)[stripe]
        frame[stripe] = np.rint(weight*clean[stripe]+(1-weight)*baseline).astype(np.uint8)
    text = caption_at(time)
    if text:
        x,y,color,alpha = caption_stamp(text)
        h,w = alpha.shape[:2]
        area = frame[y:y+h,x:x+w]
        area[:] = np.rint(color*alpha+area*(1-alpha)).astype(np.uint8)
    return frame


def raw_frames(path):
    return FF + ["-filter_threads","2","-threads","2","-i",str(path),"-an",
                 "-fps_mode","passthrough","-pix_fmt","rgb24","-f","rawvideo","-"]


def export_part(index,work):
    piece = PARTS[index]
    result = work / f"{index:02d}.mp4"
    if result.is_file():
        return result
    image = work / f"{index:02d}.encoding.mp4"
    reader = raw_frames(piece.path)
    writer = FF + ["-f","rawvideo","-pix_fmt","rgb24","-video_size",f"{WIDTH}x{HEIGHT}",
                   "-framerate",str(FPS),"-i","pipe:0","-an","-filter_threads","2",
                   "-vf","scale=out_color_matrix=bt709:out_range=tv,format=yuv420p"] + ENCODE + [str(image)]
    with subprocess.Popen(reader,stdout=subprocess.PIPE) as decoder, subprocess.Popen(writer,stdin=subprocess.PIPE) as encoder:
        for n in range(piece.frames):
            pixels = decoder.stdout.read(WIDTH*HEIGHT*3)
            if len(pixels)!=WIDTH*HEIGHT*3:
                raise ValueError(f"{piece.name} 源片第 {n} 帧读取失败")
            encoder.stdin.write(frame_with_captions(pixels,clean_frame(index,n),piece.start+n/FPS).tobytes())
        if decoder.stdout.read(1):
            raise ValueError(f"{piece.name} 源片帧数多于版本记录")
        encoder.stdin.close()
        if decoder.wait() or encoder.wait():
            raise RuntimeError(f"{piece.name} 编解码失败")
    tail = f"setts=duration=if(eq(N\\,{piece.frames-1})\\,{piece.clip.tail_ticks}\\,DURATION)"
    subprocess.run(FF+["-i",str(image),"-c","copy","-bsf:v",tail,"-video_track_timescale",str(TS),str(result)],check=True)
    image.unlink()
    print(f"{piece.name} clean captions ready, {piece.frames} frames: {piece.path.name}",flush=True)
    return result


def audio(path):
    masters = (
        (PARTS[0].path,22),
        (timeline.OUTPUT,41.92),
        (next_version(three.OUTPUT),53.04),
        *((part.path,part.duration) for part in PARTS[9:]),
    )
    with wave.open(str(path),"wb") as wav:
        wav.setparams((2,2,SR,0,"NONE","not compressed"))
        for movie, seconds in masters:
            samples = round(seconds*SR)
            raw = subprocess.check_output(FF + ["-i",str(movie),"-map","0:a:0","-af",f"atrim=end_sample={samples}",
                                               "-ar",str(SR),"-ac","2","-f","s16le","-"])
            if len(raw) != samples*4:
                raise ValueError(f"{movie.name} 的音轨不足 {seconds} 秒")
            wav.writeframes(raw)


def assemble(work):
    DEST.mkdir(parents=True,exist_ok=True)
    wave_file = work/"mix.wav"
    audio(wave_file)
    manifest = work/"visual.ffconcat"
    lines = ["ffconcat version 1.0"]
    for i,part in enumerate(PARTS):
        path = work / f"{i:02d}.mp4"
        if not path.is_file():
            raise FileNotFoundError(path)
        lines.extend((f"file '{path.name}'",f"duration {part.duration:.2f}"))
    manifest.write_text("\n".join(lines)+"\n",encoding="utf-8")
    candidate = work/"complete.mp4"
    subprocess.run(FF+["-f","concat","-safe","0","-i",str(manifest),"-i",str(wave_file),
                       "-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","256k",
                       "-video_track_timescale",str(TS),"-movflags","+faststart",str(candidate)],check=True)
    timeline.verify_timing(candidate,tuple(p.clip for p in PARTS))
    candidate.replace(FINAL)
    write_srt(DEST/"沉思录_单行字幕.srt",CAPTIONS)
    print(FINAL,flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("work",type=Path)
    cli.add_argument("--parts",nargs="*",type=int)
    cli.add_argument("--assemble",action="store_true")
    args=cli.parse_args()
    args.work.mkdir(parents=True,exist_ok=True)
    if args.assemble:
        assemble(args.work)
    else:
        for i in args.parts if args.parts is not None else range(len(PARTS)):
            export_part(i,args.work)
