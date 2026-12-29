"""合成已验收的 3A、3B、3C、3D 四段 v01。"""

import render_3a as a
import render_3b as b
import render_3c as c
import render_3d as d
from assemble_shot2 import Clip, assemble, concatenate_audio


CLIPS = (
    Clip(a.OUTPUT, a.scene.FRAMES, a.scene.DURATION),
    Clip(b.OUTPUT, b.shot.FRAMES, b.shot.DURATION),
    Clip(c.OUTPUT, c.shot.FRAMES, c.shot.DURATION),
    Clip(d.OUTPUT, d.shot.FRAMES, d.shot.DURATION),
)
OUTPUT = a.SEGMENT.parent / "视频预览" / "v01" / "分镜3_完整样片_v01.mp4"


def write_audio(path):
    tracks = tuple(part.audio_mix()[0] for part in (a, b, c, d))
    concatenate_audio(path, CLIPS, tracks, a.scene.START)


def build():
    return assemble(OUTPUT, CLIPS, write_audio)


if __name__ == "__main__":
    print(build())
