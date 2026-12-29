# -*- coding: utf-8 -*-
"""第二组关键帧拼图。用法：python keyframes2.py [时刻 ...]"""
from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np

import film

OUT = Path(__file__).resolve().parents[2] / "视频" / "过程文件" / "第二组_关键帧.png"
DEFAULT = [14.867, 14.90, 15.52, 17.30, 18.40, 18.64, 20.16, 20.80, 21.30, 22.30, 23.60, 25.30,
           26.30, 26.40, 26.98, 27.40, 28.00, 28.30, 28.70, 29.30, 29.84, 30.367, 30.40, 32.10, 32.50]


def main(argv: list[str]) -> int:
    times = [float(a) for a in argv] or DEFAULT
    cells = []
    for t in times:
        f = cv2.resize(film.render(t), (640, 360), interpolation=cv2.INTER_AREA)
        cv2.putText(f, f"{t:.3f}", (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 40, 40), 2)
        cells.append(f)
    while len(cells) % 5:
        cells.append(np.zeros_like(cells[0]))
    sheet = np.concatenate([np.concatenate(cells[i:i + 5], 1) for i in range(0, len(cells), 5)], 0)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(OUT), cv2.cvtColor(sheet, cv2.COLOR_RGB2BGR))
    print(OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
