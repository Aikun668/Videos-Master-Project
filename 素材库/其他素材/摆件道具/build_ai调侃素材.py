# -*- coding: utf-8 -*-
"""从《和懂AI女生恋爱》的渲染代码里，把名牌包、H100 显卡（风扇转动）、襁褓娃、你家娃（小孩）
单独画到透明底，存成素材库的格式。

运行：python -I build_ai调侃素材.py
来源画法全部来自 和懂AI女生恋爱/scripts/render，不改动那边的任何文件。
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]            # Videos-Master-Project
RENDER = ROOT / "和懂AI女生恋爱" / "scripts" / "render"
sys.path.insert(0, str(RENDER))
import os                                             # noqa: E402
os.chdir(RENDER)                                      # 渲染代码里的动作库路径是相对路径

import numpy as np                                    # noqa: E402
from PIL import Image                                 # noqa: E402

import group3 as G3                                   # noqa: E402
import group4 as G4                                   # noqa: E402
import sprites as S                                   # noqa: E402
import world as Wd                                    # noqa: E402
from canvas import SS, Background, View               # noqa: E402

KEY = (255, 0, 255)
CHARS = "#bhsewgyokrpcdfmnqtuvxz"
HERE = Path(__file__).resolve().parent
INFO_DIR_OF_KID = ROOT / "素材库" / "IP" / "kid"


def render(draw, cx: int, cy: int, w: int, h: int) -> np.ndarray:
    """在 w×h 逻辑像素的窗口里画一次，返回 RGBA（1 逻辑像素 = 1 像素）。窗口左上角必须落在整数格上。"""
    bg = Background(np.full((cy + h + 8, cx + w + 8, 3), KEY, np.uint8), 0, 0)
    v = View(bg, cx, cy, 1.0, out_w=w * 12, out_h=h * 12)
    draw(v)
    sm = v.img[SS // 2::SS, SS // 2::SS][:h, :w]
    alpha = (~np.all(sm == np.array(KEY), axis=2)).astype(np.uint8) * 255
    return np.dstack([sm, alpha])


def bbox(frames: list[np.ndarray]) -> tuple[int, int, int, int]:
    ys, xs = [], []
    for f in frames:
        yy, xx = np.nonzero(f[:, :, 3])
        ys += [yy.min(), yy.max()]
        xs += [xx.min(), xx.max()]
    return min(xs), min(ys), max(xs) + 1, max(ys) + 1


def crop(frames, box):
    x0, y0, x1, y1 = box
    return [f[y0:y1, x0:x1] for f in frames]


def save_png(arr: np.ndarray, path: Path, scale: int = 1) -> None:
    im = Image.fromarray(arr, "RGBA")
    if scale > 1:
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)


def to_rows(arr: np.ndarray, outline_rgb=None) -> tuple[list[str], dict]:
    """把像素图还原成逐行字符 + 调色板（颜色按出现多少排序，描边固定用 '#'）。"""
    cols: dict[tuple, int] = {}
    for px in arr.reshape(-1, 4):
        if px[3]:
            cols[tuple(int(c) for c in px[:3])] = cols.get(tuple(int(c) for c in px[:3]), 0) + 1
    order = sorted(cols, key=lambda c: -cols[c])
    if outline_rgb is not None and tuple(outline_rgb) in cols:
        order.remove(tuple(outline_rgb))
        order.insert(0, tuple(outline_rgb))
    chars = {}
    pool = list(CHARS)
    for i, c in enumerate(order):
        chars[c] = "#" if (i == 0 and outline_rgb is not None and tuple(outline_rgb) == c) else pool.pop(1 if pool[0] == "#" and len(pool) > 1 and not (outline_rgb is not None) else 0) if False else None
    pool = [c for c in CHARS if c != "#"]
    for c in order:
        if outline_rgb is not None and c == tuple(outline_rgb):
            chars[c] = "#"
        else:
            chars[c] = pool.pop(0)
    rows = []
    for line in arr:
        rows.append("".join(chars[tuple(int(v) for v in px[:3])] if px[3] else "." for px in line))
    pal = {ch: {"hex": "#%02x%02x%02x" % c, "role": ""} for c, ch in chars.items()}
    return rows, pal


def write_info(folder: Path, sid: str, name: str, category: str, arr: np.ndarray, use: str, source: str,
               extra: dict | None = None) -> None:
    rows, pal = to_rows(arr, G3.OUT)
    info = {"id": sid, "name": name, "category": category, "grid": [arr.shape[1], arr.shape[0]],
            "palette": pal, "rows": rows, "用途": use, "来源": source}
    if extra:
        info.update(extra)
    (folder / "素材信息.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")


def export_still(folder: Path, frames: list[np.ndarray], names: list[str], scale: int = 16) -> list[np.ndarray]:
    box = bbox(frames)
    out = crop(frames, box)
    for arr, nm in zip(out, names):
        save_png(arr, folder / f"{nm}_{arr.shape[1]}x{arr.shape[0]}.png")
        save_png(arr, folder / f"{nm}_x{scale}.png", scale)
    return out


def main() -> None:
    base = HERE
    # ---------------------------------------------------------------- 名牌包
    bag = [render(lambda v, im=im: G3.R.draw_handbag(v, 24, 24, imprint=im), 24, 20, 48, 40) for im in (False, True)]
    out = export_still(base / "名牌包", bag, ["像素版", "像素版_智商税印"])
    write_info(base / "名牌包", "pixel-handbag", "名牌包（深棕包身、金扣）", "摆件道具", out[0],
               "AI 调侃里「送的包」。另有盖了红色「智商税」印的版本（像素版_智商税印）",
               "和懂AI女生恋爱 · props3.draw_handbag")

    # ---------------------------------------------------------------- H100 显卡（风扇转）
    n = 6
    gpu = [render(lambda v, k=k: G3.R.draw_gpu(v, 24, 20, k * (2 * math.pi / 3) / n, 0.0, 1.0), 24, 20, 48, 40)
           for k in range(n)]
    box = bbox(gpu)
    gpu = crop(gpu, box)
    folder = base / "H100显卡"
    for k, arr in enumerate(gpu):
        save_png(arr, folder / "风扇帧" / f"fan_{k}.png")
        save_png(arr, folder / "风扇帧" / f"fan_{k}_x16.png", 16)
    save_png(gpu[0], folder / f"像素版_{gpu[0].shape[1]}x{gpu[0].shape[0]}.png")
    save_png(gpu[0], folder / "像素版_x16.png", 16)
    ims = [Image.fromarray(a, "RGBA").resize((a.shape[1] * 8, a.shape[0] * 8), Image.NEAREST) for a in gpu]
    try:
        ims[0].save(folder / "风扇转动.gif", save_all=True, append_images=ims[1:], duration=60, loop=0, disposal=2)
    except Exception as e:                                  # noqa: BLE001
        print("gif 失败", e)
    write_info(folder, "pixel-gpu-h100", "H100 显卡（两个风扇，会转）", "摆件道具", gpu[0],
               "AI 调侃里的显卡。风扇帧 fan_0..fan_5 是 1/3 圈（风扇三叶对称），循环播放即匀速转动；每帧约 2 帧视频时间可得到原片速度",
               "和懂AI女生恋爱 · props3.draw_gpu", {"风扇帧数": n})

    # ---------------------------------------------------------------- 襁褓娃
    baby = [render(lambda v: G3.R.draw_baby(v, 24, 24, 1.0, G3.BABY_PAL), 24, 20, 48, 40)]
    out = export_still(base / "襁褓娃", baby, ["像素版"])
    write_info(base / "襁褓娃", "pixel-baby", "襁褓里的娃（棕发、粉脸蛋、白襁褓）", "摆件道具", out[0],
               "AI 调侃里「生了娃」时从床上弹出的娃。原片用 pop_scale 弹出，最大约 1.25 倍",
               "和懂AI女生恋爱 · props3.BABY + group3.BABY_PAL")

    # ---------------------------------------------------------------- 你家娃（小孩，棕发浅蓝衣）
    # 不用 group4.pz()：它里面写死了 sit 的第 3 帧，坐姿换成短腿版后帧数变了，会报错
    kp = G4.kid_pose
    walk = [kp(p) for p in S.lib_frames("walk-left", walk=True)]
    names = ["front", "left"] + [f"walk_left_{i}" for i in range(len(walk))]
    poses = [kp(S.hero().front), kp(S.lib_still("view-left"))] + walk
    G = int(Wd.GROUND)
    kid = [render(lambda v, p=p: Wd.draw_char(v, p, G4.KID_PAL, 40, scale=1.0, shadow=False), 40, G - 18, 48, 48)
           for p in poses]
    folder = INFO_DIR_OF_KID
    out = export_still(folder, kid, names)
    write_info(folder, "pixel-kid", "你家娃（棕发、浅蓝上衣）", "IP", out[0],
               "AI 调侃「你家娃」的小孩：front 正面、left 朝左、walk_left_* 向左走。所有帧同一裁切框，脚底对齐，可直接逐帧播放",
               "和懂AI女生恋爱 · group4.kid_pose + KID_PAL", {"帧": names})
    print("done")


if __name__ == "__main__":
    main()
