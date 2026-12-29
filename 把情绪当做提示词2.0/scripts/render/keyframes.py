# -*- coding: utf-8 -*-
"""镜头 1–3 关键帧：每帧存一张 1920×1080 原图，再按镜头拼成带标注的总览图，给用户先看。

用法：python keyframes.py
输出：视频/检查/关键帧/镜头1-3_短手修正版/
"""
from __future__ import annotations

import os
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import shots123 as SH
import subtitles as T

OUT = SH.ROOT / "视频" / "检查" / "关键帧" / "镜头1-3_短手修正版"
LABEL_FONT = os.environ.get("VIDEO_FONT_SANS", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
THUMB_W = 640

KEYS = {
    1: ((0.44, "近手抬起"), (0.47, "同一只短手落键"), (1.20, "念头泡与灯泡"),
        (1.76, "落键发送灯泡"), (3.00, "两条 AI 回复"), (4.10, "压眉与青筋")),
    2: ((4.60, "切到半身，短手贴身"), (5.20, "发力前，握拳"), (5.24, "第一击，收拳与气泡"),
        (6.50, "AI 正在输入"), (7.16, "第二击，收拳与气泡"), (8.12, "第三击，收住短手"),
        (8.80, "收住表情，手不外伸")),
    3: ((9.30, "切到全景，还是 21:30"), (10.53, "「这些话」第三条亮红"), (11.73, "「很多人」对面三扇窗冒火"),
        (13.14, "「了」快进第二格"), (13.54, "「晚」02:47，窗全灭"), (14.47, "「解」灯泡闪一下"),
        (14.58, "「决」灯泡熄灭"), (16.00, "「够」头顶冒烟"), (16.30, "「呛」被烟呛到")),
}


def frame_at(t: float, subs: T.SubtitleLayer) -> np.ndarray:
    t = SH.F(t)
    return subs.apply(SH.render(t), t)


def save_png(img: np.ndarray, path: Path) -> None:
    ok, buf = cv2.imencode(".png", cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
    if not ok:
        raise RuntimeError(f"PNG 编码失败：{path}")
    buf.tofile(str(path))           # 路径里有中文，cv2.imwrite 在 Windows 上写不进去


def sheet(shot: int, frames: list[tuple[float, str, np.ndarray]]) -> Image.Image:
    font = ImageFont.truetype(LABEL_FONT, 22)
    cols = 3
    th = THUMB_W * 9 // 16
    rows = (len(frames) + cols - 1) // cols
    img = Image.new("RGB", (cols * THUMB_W + (cols + 1) * 12, rows * (th + 40) + 12), (40, 42, 48))
    d = ImageDraw.Draw(img)
    for i, (t, label, f) in enumerate(frames):
        x, y = 12 + (i % cols) * (THUMB_W + 12), 12 + (i // cols) * (th + 40)
        thumb = cv2.resize(f, (THUMB_W, th), interpolation=cv2.INTER_AREA)
        img.paste(Image.fromarray(thumb), (x, y))
        d.text((x, y + th + 6), f"镜头{shot}  {t:.2f}s  {label}", font=font, fill=(235, 235, 235))
    return img


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    subs = T.SubtitleLayer(T.subtitle_cues(SH.END, (SH.CUT_2, SH.CUT_3)))
    for shot, keys in KEYS.items():
        frames = []
        for t, label in keys:
            f = frame_at(t, subs)
            save_png(f, OUT / f"镜头{shot}_{t:05.2f}s.png")
            frames.append((t, label, f))
        sheet(shot, frames).save(OUT / f"总览_镜头{shot}.png")
        print(f"镜头{shot}: {len(frames)} 帧")


if __name__ == "__main__":
    main()
