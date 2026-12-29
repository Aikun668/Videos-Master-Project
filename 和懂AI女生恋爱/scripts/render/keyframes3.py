# -*- coding: utf-8 -*-
"""第三组关键帧拼图。用法：python keyframes2.py [时刻 ...]"""
from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np

import film

OUT = Path(__file__).resolve().parents[2] / "视频" / "过程文件" / "第三组_关键帧.png"
DEFAULT = [33.633, 33.667, 33.90, 34.50, 34.95, 35.60, 36.14, 36.24, 36.40, 36.85,
           37.00, 37.16, 37.80, 38.30, 38.60, 39.40, 39.70, 40.30, 40.46, 40.56,
           40.70, 41.33, 41.40, 41.80, 42.17, 42.60, 43.62, 44.17, 44.70, 45.44,
           45.70, 45.95, 46.40, 46.80, 46.85, 47.00, 47.96, 48.40, 48.70, 48.733]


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
