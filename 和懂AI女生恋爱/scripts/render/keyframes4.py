# -*- coding: utf-8 -*-
"""第四组关键帧拼图。用法：python keyframes4.py [时刻 ...]"""
from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np

import film

OUT = Path(__file__).resolve().parents[2] / "视频" / "过程文件" / "第四组_关键帧.png"
DEFAULT = [48.700, 48.733, 48.767, 48.833, 49.70, 50.10, 50.70, 50.90, 50.967, 51.067,
           51.20, 51.50, 51.90, 52.267, 52.40, 52.90, 53.40, 53.467, 53.50, 54.00,
           54.80, 54.90, 55.00, 55.067, 55.333, 55.367, 55.40, 55.90, 56.20, 56.40,
           56.433, 57.00, 57.70, 58.50, 59.50, 59.95, 60.067, 60.10, 60.70, 61.60,
           62.267, 62.30, 63.55, 64.10, 64.65, 64.733, 65.30]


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
