"""全片渲染入口：把 shots/ 里的镜头模块按时间拼起来，叠字幕，混音，出 mp4。

镜头模块约定（shots/sNN_MM.py，例如 s17_19.py 负责镜头 17–19）：
- SPAN: tuple[float, float]   负责的全局时间 [t0, t1)，和相邻模块首尾相接
- def frame(t: float) -> Image.Image   返回 1920×1080 RGB 成片帧，不画字幕
- CUES: list[audio.Cue]   本段音效（全局时刻）
模块之间不互相 import；共用的东西只放 core / gallery / props。

用法（在 scripts/render 下）：
  python render.py                            # 全片
  python render.py --shots s17_19             # 只渲一个模块的时间段
  python render.py --from 57.24 --to 61.22    # 任意一段
  python render.py --shots s17_19 --stills 63.70,63.82   # 额外导出这些时刻的单帧
没有模块覆盖的时间画深灰占位帧，方便先拼后补。
"""

from __future__ import annotations

import argparse
import importlib
import math
import subprocess
import sys
from pathlib import Path
from types import ModuleType

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from PIL import Image  # noqa: E402

import audio  # noqa: E402
import subtitles  # noqa: E402
from core import FPS, OUT_H, OUT_W, ROOT  # noqa: E402

TOTAL = 132.94
OUT_DIR = ROOT / "视频" / "输出" / "渲染"
STILL_DIR = OUT_DIR / "帧"
PLACEHOLDER = "#202024"


def load_shots(names: set[str] | None = None) -> list[ModuleType]:
    mods = []
    for p in sorted((HERE / "shots").glob("s*.py")):
        if names and p.stem not in names:
            continue
        m = importlib.import_module(f"shots.{p.stem}")
        missing = [a for a in ("SPAN", "frame", "CUES") if not hasattr(m, a)]
        if missing:
            raise AttributeError(f"{p.name} 缺少 {missing}")
        mods.append(m)
    found = {m.__name__.split(".")[-1] for m in mods}
    if names and found != names:
        raise FileNotFoundError(f"找不到模块：{sorted(names - found)}")
    mods.sort(key=lambda m: m.SPAN[0])
    for a, b in zip(mods, mods[1:]):
        if b.SPAN[0] < a.SPAN[1] - 1e-6:
            raise ValueError(f"{a.__name__} {a.SPAN} 和 {b.__name__} {b.SPAN} 时间重叠")
    return mods


def pick(mods: list[ModuleType], t: float) -> ModuleType | None:
    for m in mods:
        if m.SPAN[0] - 1e-6 <= t < m.SPAN[1] - 1e-6:
            return m
    return None


def render_frame(mods: list[ModuleType], t: float, subs: bool = True) -> Image.Image:
    m = pick(mods, t)
    frame = m.frame(t) if m else Image.new("RGB", (OUT_W, OUT_H), PLACEHOLDER)
    if frame.size != (OUT_W, OUT_H) or frame.mode != "RGB":
        who = m.__name__ if m else "占位"
        raise ValueError(f"{who} 在 {t:.3f}s 返回 {frame.mode} {frame.size}，应为 RGB {OUT_W}×{OUT_H}")
    if subs:
        frame = frame.copy()
        subtitles.draw(frame, t)
    return frame


def encode(mods: list[ModuleType], t0: float, t1: float, out: Path, stills: list[float], subs: bool) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    STILL_DIR.mkdir(parents=True, exist_ok=True)
    i0, i1 = math.ceil(t0 * FPS - 1e-6), math.ceil(t1 * FPS - 1e-6)  # 只取落在 [t0, t1) 里的帧
    wav = out.with_suffix(".wav")
    cues = [c for m in mods for c in m.CUES]
    audio.mix(i0 / FPS, i1 / FPS, cues, wav)
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS), "-i", "-",
        "-i", str(wav), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16",
        "-c:a", "aac", "-b:a", "192k", "-shortest", str(out),
    ]
    want: dict[int, float] = {}
    for s in stills:  # 取时刻 >= s 的第一帧（和 SPAN 的取帧规则一致），夹到渲染范围内
        i = max(i0, min(i1 - 1, math.ceil(s * FPS - 1e-6)))
        if i in want:
            print(f"注意：--stills {want[i]} 和 {s} 落在同一帧（第 {i} 帧，{i / FPS:.4f}s），只导出一张")
        else:
            want[i] = s
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        for i in range(i0, i1):
            t = i / FPS
            frame = render_frame(mods, t, subs)
            proc.stdin.write(frame.tobytes())
            if i in want:
                frame.save(STILL_DIR / f"{out.stem}_{want[i]:.2f}.png")
    finally:
        proc.stdin.close()
        code = proc.wait()
        wav.unlink(missing_ok=True)
    if code != 0:
        raise RuntimeError("ffmpeg 合成失败")
    print(out)


def make_label(mods: list[ModuleType], t0: float, t1: float) -> str:
    """输出文件名统一按镜头模块命名：用到的模块按时间顺序用 + 连起来；
    只渲染了其中一段（没有从第一个模块开头到最后一个模块结尾）就加 _片段。"""
    if abs(t0) < 1e-6 and abs(t1 - TOTAL) < 1e-6:
        return "全片"
    used = [m for m in mods if m.SPAN[0] < t1 - 1e-6 and m.SPAN[1] > t0 + 1e-6]
    if not used:
        return "空白_片段"
    label = "+".join(m.__name__.split(".")[-1] for m in used)
    whole = abs(used[0].SPAN[0] - t0) < 1e-6 and abs(used[-1].SPAN[1] - t1) < 1e-6
    return label if whole else f"{label}_片段"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="", help="逗号分隔的模块名，如 s17_19,s20_22")
    ap.add_argument("--from", dest="t0", type=float)
    ap.add_argument("--to", dest="t1", type=float)
    ap.add_argument("--stills", default="", help="逗号分隔的时刻（秒）")
    ap.add_argument("--out", default="")
    ap.add_argument("--no-subs", action="store_true")
    a = ap.parse_args()
    names = {s.strip() for s in a.shots.split(",") if s.strip()} or None
    mods = load_shots(names)
    t0 = a.t0 if a.t0 is not None else (min(m.SPAN[0] for m in mods) if names else 0.0)
    t1 = a.t1 if a.t1 is not None else (max(m.SPAN[1] for m in mods) if names else TOTAL)
    if not 0 <= t0 < t1 <= TOTAL + 1e-6:
        raise ValueError(f"时间范围不对：{t0}–{t1}")
    out = Path(a.out) if a.out else OUT_DIR / f"{make_label(mods, t0, t1)}.mp4"
    stills = [float(s) for s in a.stills.split(",") if s.strip()]
    encode(mods, t0, t1, out, stills, not a.no_subs)


if __name__ == "__main__":
    main()
