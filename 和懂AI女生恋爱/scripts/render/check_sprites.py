# -*- coding: utf-8 -*-
"""姿态核对图：把 hero 和 she 的常用姿态排成一行，输出 PNG 给人看。"""
from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np

import sprites as S
from canvas import pal_key, tile

OUT = Path(__file__).resolve().parents[2] / "视频" / "过程文件" / "姿态核对.png"


def main() -> int:
    h, s = S.hero(), S.she_poses()
    items = [(p, S.HERO_PAL) for p in (h.front, h.right, *h.walk_r[:2], h.crouch_r, *h.offer_r)]
    items += [(p, S.SHE_PAL) for p in (s.front, s.left, *s.walk_l[:2], *s.turn_l, *s.offer_l)]
    scale = 0.25
    cells = []
    for p, pal in items:
        t = tile(p.rows, pal_key(pal), scale)
        bg = np.full((t.shape[0], t.shape[1], 3), 236, np.uint8)
        a = t[..., 3:4] / 255.0
        img = (bg * (1 - a) + t[..., :3] * a).astype(np.uint8)
        ax = round(p.anchor * t.shape[1] / S.W)
        img[-2:, ax - 1:ax + 1] = (255, 0, 0)
        cells.append(img)
    sheet = np.concatenate(cells, axis=1)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(OUT), cv2.cvtColor(sheet, cv2.COLOR_RGB2BGR))
    print(OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
